(() => {
  const upload = document.querySelector('#work-photos')
  if (upload) {
    const thumbs = document.querySelector('#work-thumbs')
    upload.onchange = () => {
      const files = [...upload.files]
      const invalid = files.length>5 || files.some(f=>f.size>5242880)
      upload.setCustomValidity(invalid?'Choose up to five photos of 5 MB each.':'')
      for (const img of thumbs.children) URL.revokeObjectURL(img.src)
      thumbs.replaceChildren()
      if (invalid) return upload.reportValidity()
      files.forEach(file=>{
        const img = new Image()
        img.alt = 'Selected photo'
        img.src = URL.createObjectURL(file)
        thumbs.append(img)
      })
    }
    const submit = upload.form.querySelector('.sell-primary')
    upload.form.onsubmit = () => {submit.disabled=true}
    window.addEventListener('pageshow',()=>{submit.disabled=false})
  }
  for(const post of document.querySelectorAll('.work-post')) {
    const strip = post.querySelectorAll('.work-strip button')
    for (const button of strip) button.onclick=()=>{
      post.querySelector('.work-photo img').src=button.querySelector('img').src
      strip.forEach(el=>el.setAttribute('aria-pressed',String(el===button)))
    }
    const status = post.querySelector('[role=status]')
    post.addEventListener('submit',async event=>{
      event.preventDefault()
      const form = event.target
      const button = form.querySelector('button')
      if(button.disabled) return
      const body = new FormData(form)
      button.disabled=true
      status.textContent=''
      try {
        const response = await fetch(form.getAttribute('action'),{method:'POST',body,headers:{Accept:'application/json'}})
        if(response.redirected) return location.assign(response.url)
        if(!response.ok) throw Error()
        const data = await response.json()
        if(body.get('action')==='comment') {
          const comments=post.querySelector('.work-comments')
          const p=document.createElement('p'),author=document.createElement('b')
          author.textContent=data.author
          p.append(author,data.body)
          comments.append(p)
          comments.scrollTop=comments.scrollHeight
          post.querySelector('.work-buttons a span').textContent=comments.children.length
          if(form.elements.body.value===body.get('body')) form.reset()
        } else {
          form.elements.namedItem('action').value=data.liked?'unlike':'like'
          button.setAttribute('aria-pressed',String(data.liked))
          button.querySelector('span').textContent=data.likes
        }
      } catch {
        status.textContent='Could not save. Check your connection and try again.'
      } finally { button.disabled=false }
    })
  }
})()
