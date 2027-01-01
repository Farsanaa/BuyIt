for (const section of document.querySelectorAll('.scan-area')) {
  const dialog = section.querySelector('dialog')
  const form = dialog.querySelector('form')
  const status = form.querySelector('[role=status]')
  const video = form.querySelector('video')
  const camera = form.querySelector('.camera')
  const file = form.querySelector('[type=file]')
  const canvas = document.createElement('canvas')
  const context = canvas.getContext('2d',{willReadFrequently:true})
  let timer, session=0, sending=false
  const stop = ()=>{
    session++
    clearTimeout(timer)
    video.srcObject?.getTracks().forEach(track=>track.stop())
    video.srcObject = null
    video.hidden = true
  }
  function controls(){
    file.disabled = camera.disabled = sending || !form.elements.received.checked
    if (file.disabled) stop()
  }
  section.querySelector('.start-scan').onclick = ()=>dialog.showModal()
  dialog.querySelector('.close-scan').onclick = ()=>dialog.close()
  dialog.onclose = ()=>{stop();form.reset();controls();status.textContent=''}
  document.addEventListener('visibilitychange',()=>{if(document.hidden) stop()})
  window.addEventListener('pagehide',stop)
  form.elements.received.onchange = controls
  form.onsubmit = e=>e.preventDefault()
  function decode(source,w,h){
    if (!w || !h) return
    const side = Math.min(w,h)
    return readRegion(source,(w-side)/2,(h-side)/2,side,side,1000)
      || readRegion(source,0,0,w,h,source===video ? 1280 : 2048)
  }
  function readRegion(source,x,y,w,h,limit){
    const scale = Math.min(1,limit/Math.max(w,h))
    canvas.width = w*scale
    canvas.height = h*scale
    context.drawImage(source,x,y,w,h,0,0,canvas.width,canvas.height)
    const pixels = context.getImageData(0,0,canvas.width,canvas.height)
    return jsQR(pixels.data,pixels.width,pixels.height,{inversionAttempts:'dontInvert'})?.data
  }
  async function confirmCode(code){
    if(sending || !dialog.open || !form.elements.received.checked) return
    sending=true
    controls()
    status.textContent='Checking order…'
    const body=new FormData(form)
    body.set('code',code)
    try{
      const response=await fetch(form.action,{method:'POST',body})
      const result=await response.json().catch(()=>null)
      if(response.redirected || response.status===403){
        status.textContent='Sign in again and reopen the order.'
      }else if(response.status===404){
        status.textContent='Order or pending payment unavailable. Check the seller account and order number.'
      }else if(!result){
        status.textContent='Could not verify delivery. Check the order status before retrying.'
      }else{
        if(response.ok && result.ok){location.reload();return}
        status.textContent=result.error
      }
    }catch{ status.textContent='Delivery not verified. Check the order before trying again.' }
    sending=false
    controls()
  }
  camera.onclick=async()=>{
    stop()
    const id=session
    status.textContent='Allow camera access to scan.'
    try{
      const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:720}}})
      if(session!==id){stream.getTracks().forEach(t=>t.stop());return}
      video.srcObject=stream
      video.hidden=false
      await video.play()
      if(session!==id) return
      status.textContent='Center the buyer’s code in the frame.'
      function read(){
        if(session!==id) return
        let code
        try {
          if(video.readyState>=2) code=decode(video,video.videoWidth,video.videoHeight)
        } catch {
          stop()
          status.textContent='Camera frame unreadable. Reopen the camera or choose a QR image.'
          return
        }
        if(code) confirmCode(code)
        else timer=setTimeout(read,180)
      }
      read()
    } catch {if(session!==id) return;stop();status.textContent='Camera unavailable. Allow camera access or choose a QR image.'}
  }
  file.onchange=async()=>{
    const image=file.files[0]
    file.value=''
    if(!image) return
    stop()
    const id=session
    try{
      const bitmap=await createImageBitmap(image)
      if(session!==id){bitmap.close();return}
      const code=decode(bitmap,bitmap.width,bitmap.height)
      bitmap.close()
      if(code) await confirmCode(code)
      else status.textContent='No QR found. Choose a clearer image.'
    }catch{if(session===id) status.textContent='Unable to read that image.'}
  }
}
