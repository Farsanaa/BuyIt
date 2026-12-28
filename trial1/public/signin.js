const $=s=>document.querySelector(s)
const next=JSON.parse(sessionStorage.getItem('stockoutNext')||'null')
const reason={
  category:'to browse '+next?.label,
  maker:'to shop with '+next?.label,
  product:'to view '+next?.label,
  profile:'to see your account and orders',
  checkout:'to complete your order',
  sell:'to sell on Stockout'
}[next?.action]||'to shop on your campus'
let creating=false
const password=$('#password')
function showPassword(visible){
  password.type=visible?'text':'password'
  $('#visibility').setAttribute('aria-label',visible?'Hide password':'Show password')
}
$('#visibility').onclick=()=>showPassword(password.type==='password')
function displayForm(){
  const title=creating?'Create account':'Sign in'
  document.title=title+' · Stockout!'
  $('h1').textContent=creating?'Join Stockout!':'Sign in'
  $('#submit').textContent=title
  $('#reason').textContent=(creating?'Create an account ':'Sign in ')+reason+'.'
  $('#loginMode').setAttribute('aria-pressed',!creating)
  $('#toggle').setAttribute('aria-pressed',creating)
  password.autocomplete=creating?'new-password':'current-password'
  password.placeholder=creating?'At least 8 characters':'Enter your password'
  showPassword(false)
  $('#error').textContent=''
}
$('#loginMode').onclick=$('#toggle').onclick=event=>{
  const signup=event.currentTarget.id==='toggle'
  if(creating===signup||$('#submit').disabled)return
  creating=signup
  password.value=''
  displayForm()
}
displayForm()
$('form').onsubmit=async event=>{
  event.preventDefault()
  if($('#submit').disabled)return
  const data=Object.fromEntries(new FormData(event.target))
  $('#submit').disabled=$('#toggle').disabled=true
  $('#error').textContent=''
  try{
    const response=await fetch(creating?'/register':'/login',{
      method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)
    })
    const result=await response.json()
    if(!response.ok||!result.user){
      $('#error').textContent=result.error||'Please check your details and try again.'
      return
    }
  }catch{
    $('#error').textContent='Cannot reach Stockout. Check your connection and try again.'
    return
  }finally{
    if($('#error').textContent)$('#submit').disabled=$('#toggle').disabled=false
  }
  if(creating)$('.hello span:last-child').textContent='Welcome to Stockout!'
  document.body.classList.add('signed-in')
  await Promise.allSettled($('.hello').getAnimations({subtree:true}).map(a=>a.finished))
  location.replace('/?resume')
}
