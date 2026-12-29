const $=s=>document.querySelector(s), modal=$('dialog'),q=$('#query'),matches=$('#matches')
const icons={
user:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21a8 6 0 0 1 16 0',
store:'M3 10v11h18V10M2 8l2-5h16l2 5a3.33 3.33 0 0 1-6.67 0 3.33 3.33 0 0 1-6.66 0A3.33 3.33 0 0 1 2 8ZM9 21v-6h6v6',
bag:'M4 7h16l1 14H3L4 7ZM8 9V6a4 4 0 0 1 8 0v3',
pin:'M20 10Q20 15 12 22Q4 15 4 10a8 8 0 1 1 16 0ZM15 10a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
down:'M6 9l6 6 6-6',search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5'}
document.querySelectorAll('i').forEach(i=>i.innerHTML=`<svg width="23" height="23" viewBox="0 0 24 24" fill="${i.dataset.icon==='pin'?'currentColor':'none'}" fill-rule="evenodd" stroke="currentColor" stroke-width="${i.dataset.icon==='pin'?1:2}" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[i.dataset.icon]}"/></svg>`)
const cats=['Mehndi','Bakery','Crafts','Crochet','Accessories','Dresses'], colors=['#ffe5db','#fff0c9','#ffdfeb','#eee5ff','#ffeed3','#deefff','#fff0dc','#ffe5ee']
const campuses=['Main Campus','North Campus','South Campus']
let campus=localStorage.campus||'',cart={},items=[],user,orders,category=-1,term=''
try{cart=JSON.parse(localStorage.cart||'{}')||{}}catch{localStorage.removeItem('cart')}
const escapeText=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const photo=c=>`<span class="photo" style="background:${colors[c]}"><img src="${c}.webp" alt=""></span>`
const cat=c=>[0,1,2,3,4,5,3,1][c]
const get=id=>items.find(p=>p.id==id)
async function api(path='state',data={}){
let response,result
try{
response=await fetch('/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
}catch{
show('<h2>Connection lost</h2><p>Check that the Stockout server is running, then reload.</p>')
return false
}
if(!response.headers.get('content-type')?.includes('application/json')){
show('<h2>Marketplace unavailable</h2><p>This preview cannot load the catalog. Open the Node server instead.</p><a href="http://127.0.0.1:3000/">Open Stockout on port 3000</a>')
return false
}
try{
result=await response.json()
if(result.error){$('#error').textContent=result.error;return false}
;({products:items,user,orders}=result)
cart=Object.fromEntries(Object.entries(cart).filter(([id,n])=>
  /^[1-9]\d*$/.test(id)&&get(id)&&Number.isInteger(n)&&n>0&&n<=99))
$('#account span').textContent=user?'Account':'Sign in'
render()
return true
}catch(error){
console.error(error)
show('<h2>Could not display the marketplace</h2><p>The server responded, but the page could not display the data.</p>')
return false
}
}
function render(){
renderMakers()
renderBudget()
renderDrops()
$('#place').textContent=campus||'Select campus'
const count=$('#count')
count.textContent=Object.values(cart).reduce((a,b)=>a+b,0)||''
$('#viewCart').hidden=!count.textContent
$('#categories').innerHTML=cats.map((name,i)=>`<button aria-pressed="${category===i}" onclick="openCategory(${i})"><span class="photo"><img src="${i}.webp" alt=""></span>${name}</button>`).join('')
$('#title span').textContent=cats[category]|| (term?'Search results':'Campus is obsessed')
$('#reset').hidden=category<0&&!term
const results=find(term).filter(p=>category<0||cat(p.category)===category)
if(setSlideshow(category<0&&!term?results:[]))return
$('#products').innerHTML=results.map(p=>`<button onclick="detail(${p.id})">${photo(p.category)}${escapeText(p.title)}<small>${escapeText(p.seller)}</small>₹${p.price}</button>`).join('')||'<p>No matches. Try another search or campus.</p>'
}
$('#year').textContent=new Date().getFullYear()
function renderDrops(){
  const newest=find('').slice(0,4)
  $('#drops').hidden=!newest.length
  $('#latest').innerHTML=newest.map(p=>`<button onclick="detail(${p.id})">
    ${photo(p.category)}
    <strong>${escapeText(p.title)}</strong><small>${escapeText(p.seller)}</small><b>₹${p.price}</b>
  </button>`).join('')
}
function renderBudget(){
  const offers=find('').filter(p=>p.price<200).sort((a,b)=>a.price-b.price).slice(0,4)
  $('#budget').hidden=$('#budgetLink').hidden=!offers.length
  $('#finds').innerHTML=offers.map(p=>`<button onclick="detail(${p.id})">
    <img src="${p.category}.webp" alt="">
    <b>₹${p.price}</b>
    <span>${escapeText(p.title)}</span>
  </button>`).join('')
}
let expandedMakers=false
function renderMakers(){
  const shops=new Map()
  for(const p of find('')){
    if(!shops.has(p.seller))shops.set(p.seller,{color:colors[p.category],categories:new Set()})
    shops.get(p.seller).categories.add(cats[cat(p.category)])
  }
  $('#makers').hidden=!shops.size
  $('#allMakers').hidden=shops.size<=6
  $('#allMakers').textContent=expandedMakers?'Show less':'View all'
  const buttons=Array.from(shops).slice(0,expandedMakers?shops.size:6).map(([name,shop])=>{
    const button=document.createElement('button')
    const initials=name.trim().split(/\s+/).slice(0,2).map(s=>Array.from(s)[0]).join('').toUpperCase()
    button.innerHTML=`<span class="initials" aria-hidden="true" style="background:${shop.color}">${escapeText(initials)}</span>
      <span>${escapeText(name)}<small>${[...shop.categories].join(' · ')}</small></span>`
    button.onclick=()=>openMaker(name)
    return button
  })
  $('#shops').replaceChildren(...buttons)
}
$('#allMakers').onclick=()=>{expandedMakers=!expandedMakers;renderMakers()}
$('#backTop').onclick=()=>window.scrollTo({top:0,behavior:motion.matches?'instant':'smooth'})
const showcase=$('#showcase'),track=$('#products'),playback=$('#playback')
const motion=matchMedia('(prefers-reduced-motion: reduce)')
$('#scrollCue').onclick=()=>$('#marketplace').scrollIntoView({behavior:motion.matches?'instant':'smooth'})
$('#sheetHandle').onclick=$('#scrollCue').onclick
// Animate inside the existing sections so scrolling and keyboard focus stay native.
const revealEase='cubic-bezier(.18,.78,.2,1)'
function revealBlock(element,delay){
  const heading=element.matches('h2,.line')
  const from=heading
    ? {translate:'0 95%',clipPath:'inset(0 0 100%)'}
    : {translate:'0 28px',opacity:0,scale:.97}
  const to=heading
    ? {translate:'0 0',clipPath:'inset(-15% -5% -15%)'}
    : {translate:'0 0',opacity:1,scale:1}
  element.animate([from,to],{duration:heading?1250:900,delay,easing:revealEase,fill:'backwards'})
  element.querySelectorAll('img,.initials').forEach(image=>{
    image.animate([{scale:1.06},{scale:1}],{duration:1050,delay,easing:revealEase,fill:'backwards'})
  })
}
const revealSections=new IntersectionObserver(entries=>{
  for(const {target,isIntersecting} of entries){
    if(motion.matches)continue
    if(!isIntersecting)continue
    if(!target.offsetHeight)continue
    revealSections.unobserve(target)
    const elements=target.matches('#categories,#shops,.pickup ol,.footerInner,#finds')?target.children:[target]
    Array.from(elements).forEach((element,index)=>revealBlock(element,Math.min(index,6)*65))
  }
},{rootMargin:'0px 0px -24px 0px',threshold:0.05})
document.querySelectorAll('main section>h2,main .line,#categories,#showcase,#shops,.budgetBand,#finds,#latest,.pickup h2,.pickup ol,.footerInner')
  .forEach(element=>revealSections.observe(element))
$('header').addEventListener('focusin',event=>{
  if(event.target.matches(':focus-visible')&&event.target.getBoundingClientRect().bottom>$('#marketplace').getBoundingClientRect().top){
    window.scrollTo({top:0,behavior:'instant'})
  }
})
const palettes=[
  ['#ffdab4','#893821'],['#ffe3a6','#85401c'],['#ffc9dd','#922956'],['#dcd0fc','#573984'],
  ['#ffe6af','#86531c'],['#c9e9ff','#204a77'],['#d9ecac','#39542a'],['#ffc6d1','#992948']
]
let slides=[],current=0,paused=motion.matches,timer,inView=false,touchStart=null
function positionSlide(card,slot){
  card.dataset.slot=slot
  card.style.setProperty('--slot',slot)
  card.tabIndex=slot===0?0:-1
  card.setAttribute('aria-hidden',String(slot!==0))
}
function makeSlide(slot){
  const p=slides[(current+slot+slides.length)%slides.length]
  const [paper,ink]=palettes[p.category]
  const card=document.createElement('button')
  card.className='poster'
  card.style.setProperty('--paper',paper)
  card.style.setProperty('--ink',ink)
  const title=p.title.trim().split(' • ')[0]
  const words=title.split(' ')
  const split=words.length===3&&words[0].length>7?1:Math.ceil(words.length/2)
  const first=words.slice(0,split).join(' ')
  const last=words.slice(split).join(' ')
  card.innerHTML=`<span class="posterTitle"><em>${escapeText(first)}</em>${escapeText(last)}</span>
    <img draggable="false" src="${p.category}.webp" alt="">
    <span class="posterInfo"><span>${escapeText(p.seller)}</span><b>₹${p.price}</b></span>`
  card.setAttribute('aria-label',p.title+', '+p.seller+', ₹'+p.price)
  card.onclick=()=>detail(p.id)
  positionSlide(card,slot)
  return card
}
function scheduleSlide(){
  clearTimeout(timer)
  if(!slides.length||paused||!inView||document.hidden||modal.open||touchStart||track.querySelector(':focus-visible'))return
  timer=setTimeout(()=>moveSlide(1),3600)
}
function moveSlide(direction){
  if(!slides.length)return
  const focused=track.contains(document.activeElement)
  current=(current+direction+slides.length)%slides.length
  for(const card of [...track.children]){
    const slot=Number(card.dataset.slot)-direction
    if(Math.abs(slot)>3)card.remove()
    else positionSlide(card,slot)
  }
  track.append(makeSlide(3*direction))
  if(focused)track.querySelector('[data-slot="0"]').focus({preventScroll:true})
  scheduleSlide()
}
function setSlideshow(products){
  const active=products.length>=7
  showcase.classList.toggle('carousel',active)
  playback.hidden=!active
  showcase.querySelectorAll('.slideNav').forEach(b=>b.hidden=!active)
  if(!active){
    slides=[]
    scheduleSlide()
    return false
  }
  if(products.length===slides.length&&products.every((p,i)=>slides[i].id===p.id))return true
  current=Math.max(0,products.findIndex(p=>p.id===slides[current]?.id))
  slides=products
  track.replaceChildren(...[0,-1,1,-2,2,-3,3].map(makeSlide))
  scheduleSlide()
  return true
}
function setPaused(value){
  paused=value
  playback.setAttribute('aria-label',paused?'Play slideshow':'Pause slideshow')
  playback.innerHTML=paused?'<svg width="16" height="16" viewBox="0 0 16 16"><path d="M4 2L14 8 4 14Z"/></svg>':'<svg width="16" height="16" viewBox="0 0 16 16"><path d="M4 2h3v12H4zm5 0h3v12H9z"/></svg>'
  scheduleSlide()
}
setPaused(paused)
playback.onclick=()=>setPaused(!paused)
motion.onchange=()=>setPaused(motion.matches)
$('.prev').onclick=()=>moveSlide(-1)
$('.next').onclick=()=>moveSlide(1)
showcase.onkeydown=e=>{
  if(!slides.length||!['ArrowLeft','ArrowRight'].includes(e.key))return
  e.preventDefault()
  moveSlide(e.key==='ArrowLeft'?-1:1)
}
track.addEventListener('touchstart',e=>{
  if(!slides.length)return
  touchStart=e.touches[0]
  clearTimeout(timer)
},{passive:true})
track.addEventListener('touchend',e=>{
  if(!touchStart)return
  const dx=e.changedTouches[0].clientX-touchStart.clientX
  const dy=e.changedTouches[0].clientY-touchStart.clientY
  touchStart=null
  if(Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)){
    if(e.cancelable)e.preventDefault()
    moveSlide(dx<0?1:-1)
  }else scheduleSlide()
},{passive:false})
track.ontouchcancel=()=>{touchStart=null;scheduleSlide()}
track.onfocusin=scheduleSlide
track.onfocusout=()=>queueMicrotask(scheduleSlide)
new MutationObserver(scheduleSlide).observe(modal,{attributes:true,attributeFilter:['open']})
document.addEventListener('visibilitychange',scheduleSlide)
new IntersectionObserver(([entry])=>{
  inView=entry.isIntersecting
  scheduleSlide()
},{threshold:.2}).observe(showcase)

function find(text){
const key=text.toLowerCase().replace('mehandi','mehndi').replace('bakeries','bakery')
return items.filter(p=>(!campus||!p.campus||p.campus===campus)&&[p.title,p.seller,cats[cat(p.category)]].join(' ').toLowerCase().includes(key))
}
function filterBy(i=-1,text=''){
category=i;term=q.value=text;matches.hidden=true;render();$('#shop').scrollIntoView({behavior:motion.matches?'instant':'smooth'})
}
$('#searchForm').onsubmit=e=>{e.preventDefault();filterBy(-1,q.value.trim())}
q.oninput=q.onfocus=()=>{
matches.hidden=!q.value.trim()
matches.innerHTML=find(q.value.trim()).slice(0,4).map(p=>`<button class="row" onclick="detail(${p.id})"><img src="${p.category}.webp" alt=""><span>${escapeText(p.title)}</span> ₹${p.price}</button>`).join('')||'No matches found'
if(!q.value&&term){term='';render()}
}
document.addEventListener('click',e=>{if(!e.target.closest('#searchForm'))matches.hidden=true})
q.onkeydown=e=>{if(e.key==='Escape')matches.hidden=true}
function show(html,submit){
matches.hidden=true
$('#error').textContent=''
$('#body').innerHTML=html
if(submit)$('#body form').onsubmit=async e=>{
e.preventDefault()
const btn=e.target.querySelector('button')
btn.disabled=true
try{await submit(Object.fromEntries(new FormData(e.target)))}finally{btn.disabled=false}
}
modal.showModal();modal.scrollTop=0
}
modal.onclick=e=>{if(e.target===modal){const r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modal.close()}}
const picker=$('.campusPicker'),trigger=$('#locationBtn'),options=$('#campusOptions')
const choices=[...campuses,''].map(value=>{
  const button=document.createElement('button')
  const label=document.createElement('span')
  label.textContent=value||'All campuses'
  button.append(label)
  button.value=value
  button.onclick=()=>{
    localStorage.campus=campus=value
    toggleCampus(false)
    render()
    trigger.focus()
  }
  options.append(button)
  return button
})
let campusCloseTimer,openedByHover=false
function toggleCampus(open,hover=false){
  clearTimeout(campusCloseTimer)
  openedByHover=open&&hover
  options.hidden=!open
  trigger.setAttribute('aria-expanded',String(open))
  if(open){
    matches.hidden=true
    choices.forEach(b=>b.setAttribute('aria-pressed',String(b.value===campus)))
  }
}
picker.onpointerenter=e=>{
  clearTimeout(campusCloseTimer)
  if(e.pointerType==='mouse'&&options.hidden)toggleCampus(true,true)
}
picker.onpointerleave=e=>{
  if(e.pointerType==='mouse'&&!options.hidden&&!options.contains(document.activeElement)){
    campusCloseTimer=setTimeout(()=>toggleCampus(false),160)
  }
}
trigger.onclick=()=>toggleCampus(options.hidden||openedByHover)
picker.onkeydown=e=>{
  if(e.key==='Escape'){
    toggleCampus(false)
    trigger.focus()
  }
  if(!['ArrowDown','ArrowUp'].includes(e.key))return
  e.preventDefault()
  toggleCampus(true)
  const index=choices.indexOf(e.target),step=e.key==='ArrowDown'?1:-1
  choices[index<0?(step===1?0:choices.length-1):(index+step+choices.length)%choices.length].focus()
}
for(const event of ['pointerdown','focusin']){
  document.addEventListener(event,e=>{
    if(!options.hidden&&!picker.contains(e.target))toggleCampus(false)
  })
}
function openCategory(index){
  if(!user)return signIn('category',index,cats[index])
  filterBy(index)
}
function openMaker(name){
  if(!user)return signIn('maker',name,name)
  filterBy(-1,name)
}
function detail(id){
if(!user)return signIn('product',id,get(id).title)
const p=get(id)
show(`<div class="detail">${photo(p.category)}<h2>${escapeText(p.title)}</h2><p>${escapeText(p.seller)} · ${p.campus||campus||'All campuses'}<br>${p.campus?'Category image shown':'Demo listing'} · Pay at pickup</p><button class="dark" onclick="adjust(${id},1)">Add to cart · ₹${p.price}</button></div>`)
}
function adjust(id,n){
cart[id]=Math.min(99,(cart[id]||0)+n)
if(!cart[id])delete cart[id]
localStorage.cart=JSON.stringify(cart);render();cartView()
}
const total=()=>Object.keys(cart).reduce((s,id)=>s+get(id).price*cart[id],0)
function cartView(){
show('<h2>Your cart</h2>'+(total()?Object.entries(cart).map(([id,n])=>`<div class="row"><img src="${get(id).category}.webp" alt=""><span>${escapeText(get(id).title)}<br>₹${get(id).price*n}</span><button aria-label="Decrease quantity" onclick="adjust(${id},-1)">−</button>${n}<button aria-label="Increase quantity" onclick="adjust(${id},1)">+</button></div>`).join('')+`<button class="dark" onclick="checkout()">Checkout · ₹${total()}</button>`:'<p>Your cart is empty.</p><button onclick="modal.close();filterBy()">Browse products</button>'))
}
const campusField=c=>`<label>Campus<select name="campus" required><option value="">Choose a campus</option>${campuses.map(x=>`<option ${x===c?'selected':''}>${x}</option>`).join('')}</select></label>`
function checkout(){
if(!user)return signIn('checkout')
const rows=Object.keys(cart).map(get),fixed=rows.find(p=>p.campus)?.campus
if(rows.some(p=>p.campus&&p.campus!==fixed))return show('<h2>Multiple campuses</h2><p>Please order from one campus at a time.</p><button onclick="cartView()">Edit cart</button>')
show(`<h2>Campus pickup</h2>${rows.some(p=>!p.campus)?'<p>Demo items are saved locally. No seller will fulfill them.</p>':''}<p>Student sellers will see your email to confirm pickup. Pay ₹${total()} at pickup.</p><form>${campusField(fixed||campus)}<label>Preferred pickup spot and time<input name="pickup" maxlength="120" placeholder="Library entrance, Friday at 3 pm" required></label><button>Place order</button></form>`,async data=>{
if(await api('order',{...data,cart})){cart={};localStorage.cart='{}';render();show('<h2>Order saved</h2><p>'+escapeText(data.campus+' · '+data.pickup)+'</p><button onclick="profile()">View orders</button>')}
})
}
function signIn(action,value,label){
  sessionStorage.setItem('stockoutNext',JSON.stringify({action,value,label,scroll:scrollY}))
  location.assign('/signin.html')
}
function profile(){
if(!user)return signIn('profile')
show(`<h2>My account</h2><p>${escapeText(user)}</p><b>Orders</b>`+(orders.map(o=>`<p>${o.incoming?'Incoming · '+escapeText(o.buyer):o.demo?'Demo order':'Purchase'}<br><b>${escapeText(get(o.product).title)} × ${o.qty} · ₹${get(o.product).price*o.qty}</b><br>${escapeText(o.campus+' · '+o.pickup)}</p>`).join('')||'<p>No orders yet.</p>')+'<button id="logout">Sign out</button>')
$('#logout').onclick=async()=>{if(await api('logout'))modal.close()}
}
function sell(){
if(!user)return signIn('sell')
show(`<h2>Sell on Stockout</h2><form><label>Shop name<input required name="seller" maxlength="40"></label><label>Product or service<input required name="title" maxlength="60"></label><label>Category image<select name="category">${cats.map((c,i)=>`<option value="${i}">${c}</option>`).join('')}</select></label><label>Price (₹)<input type="number" min="1" max="100000" required name="price"></label>${campusField(campus)}<button>Publish listing</button></form>`,async d=>{
if(await api('sell',{...d,price:+d.price,category:+d.category})){localStorage.campus=campus=d.campus;modal.close();filterBy()}
})
}
async function loadMarketplace(){
  const returning=document.documentElement.classList.contains('returning')
  const resume=location.search==='?resume'
  if(!await api()||!returning)return
  history.replaceState(null,'','/')
  const next=JSON.parse(sessionStorage.getItem('stockoutNext')||'null')
  sessionStorage.removeItem('stockoutNext')
  if(!next)return
  window.scrollTo({top:next.scroll||0,behavior:'instant'})
  if(!resume||!user)return
  switch(next.action){
    case 'category':if(cats[next.value])openCategory(next.value);break
    case 'maker':openMaker(next.value);break
    case 'product':if(get(next.value))detail(next.value);break
    case 'sell':sell();break
    case 'checkout':if(total())checkout();break
    case 'profile':profile();break
  }
}
loadMarketplace()
window.addEventListener('pageshow',event=>{if(event.persisted)api()})



// Play directly inside the homepage, retaining the navigation and hero artwork.
function campusCatch(){
  if($('#catchGame'))return
  const home=$('.center')
  const game=document.createElement('div')
  game.id='catchGame'
  game.innerHTML=`<div class="gamePrompt">
    <h1>Let’s Stockout!</h1>
    <p>Catch as many goodies as you can in 15 seconds.<br>Move the bag with your mouse, finger or arrow keys.</p>
    <button class="dark">Play</button>
  </div>
  <div class="scoreboard" hidden><span>Score <b id="points">0</b></span><span>Best <b id="record"></b></span><b id="seconds">15s</b></div>
  <div class="arena" tabindex="-1" aria-label="Move the bag with your mouse, touch or arrow keys">
    <svg class="catcher" viewBox="18 5 56 59" aria-hidden="true" fill="currentColor" stroke="currentColor" stroke-linecap="round">${$('.bagBody').outerHTML}</svg>
  </div>
  <button class="leaveGame">← Back to shopping</button>`
  home.hidden=true
  home.after(game)
  window.scrollTo({top:0,behavior:'instant'})
  const arena=game.querySelector('.arena'),bag=game.querySelector('.catcher')
  const prompt=game.querySelector('.gamePrompt'),start=prompt.querySelector('button')
  const record=game.querySelector('#record'),points=game.querySelector('#points'),clock=game.querySelector('#seconds')
  record.textContent=localStorage.getItem('catchBest')||'0'
  let score,elapsed,nextDrop,frame,last,playing=false,x=.5,goal=.5
  const drops=[],keys=new Set()
  function move(e){
    if(!playing)return
    const rect=arena.getBoundingClientRect()
    goal=(e.clientX-rect.left)/rect.width
  }
  arena.onpointerdown=e=>{
    if(!playing)return
    arena.setPointerCapture(e.pointerId)
    move(e)
  }
  arena.onpointermove=move
  game.onkeydown=e=>{
    if(!playing||!['ArrowLeft','ArrowRight'].includes(e.key))return
    e.preventDefault()
    keys.add(e.key)
  }
  game.onkeyup=e=>keys.delete(e.key)
  arena.onblur=()=>keys.clear()
  function spawn(){
    const img=new Image()
    img.src=[7,1,2,3,6][Math.floor(Math.random()*5)]+'.webp'
    img.alt=''
    img.draggable=false
    img.className='goodie'
    const pos=.1+Math.random()*.8
    img.style.left=pos*100+'%'
    arena.append(img)
    drops.push({img,pos,age:0,duration:2.05-elapsed*.046})
  }
  function collect(){
    points.textContent=++score
    if(motion.matches)return
    bag.animate([{scale:'1'},{scale:'1.14 .84'},{scale:'1'}],{duration:260})
    const pop=document.createElement('b')
    pop.className='bonus'
    pop.textContent='+1'
    pop.style.left=bag.style.left
    arena.append(pop)
    pop.animate([{translate:'-50% 0'},{translate:'-50% -42px',opacity:0}],{duration:550}).onfinish=()=>pop.remove()
  }
  function finish(){
    playing=false
    drops.splice(0).forEach(d=>d.img.remove())
    const best=score>Number(record.textContent)
    if(best){
      record.textContent=score
      localStorage.setItem('catchBest',score)
    }
    prompt.querySelector('h1').textContent=best?'New high score!':score?'Nice catch!':'One more try?'
    prompt.querySelector('p').textContent='You caught '+score+(score===1?' goodie':' goodies')+' in 15 seconds.'
    start.textContent='Play again'
    game.classList.remove('playing')
    game.querySelector('.scoreboard').hidden=true
    bag.style.left='50%'
    prompt.hidden=false
    start.focus({preventScroll:true})
  }
  function tick(now){
    if(!playing)return
    const dt=Math.min(.075,(now-last)/1000)
    last=now
    if(modal.open||document.hidden){frame=requestAnimationFrame(tick);return}
    elapsed+=dt
    clock.textContent=Math.max(0,Math.ceil(15-elapsed))+'s'
    if(elapsed>=15)return finish()
    const w=arena.clientWidth,h=arena.clientHeight,edge=bag.clientWidth/2
    const dir=Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft'))
    if(dir)goal=x+dir*dt*1.35
    goal=Math.max(edge/w,Math.min(1-edge/w,goal))
    x+=dir?goal-x:(goal-x)*(1-Math.exp(-dt*23))
    bag.style.left=x*100+'%'
    if(elapsed>=nextDrop&&elapsed<13.65){
      spawn()
      nextDrop=elapsed+1.12-elapsed*.035
    }
    for(let i=drops.length-1;i>=0;i--){
      const d=drops[i]
      d.age+=dt
      const t=d.age/d.duration
      const y=-30+(h-20)*(.45*t+.55*t*t)
      d.img.style.transform='translate(-50%,'+(y-d.img.clientHeight/2)+'px) rotate('+(motion.matches?0:20*Math.sin(t*5))+'deg)'
      const caught=y>=h-bag.clientHeight-5&&y<=h-20&&Math.abs(d.pos-x)*w<edge+10
      if(caught)collect()
      if(caught||y>h+24){
        d.img.remove()
        drops.splice(i,1)
      }
    }
    frame=requestAnimationFrame(tick)
  }
  start.onclick=()=>{
    prompt.hidden=true
    game.classList.add('playing')
    game.querySelector('.scoreboard').hidden=false
    arena.focus({preventScroll:true})
    keys.clear()
    score=elapsed=nextDrop=0
    points.textContent='0'
    x=goal=.5
    playing=true
    last=performance.now()
    frame=requestAnimationFrame(tick)
  }
  function leave(){
    playing=false
    cancelAnimationFrame(frame)
    game.remove()
    home.hidden=false
    window.removeEventListener('scroll',onScroll)
    document.removeEventListener('keydown',onEscape)
    if(!scrollY&&!modal.open)$('.marketBag').focus({preventScroll:true})
  }
  function onEscape(event){if(event.key==='Escape'&&!modal.open)leave()}
  function onScroll(){if(scrollY>Math.max(90,innerHeight*.22))leave()}
  game.querySelector('.leaveGame').onclick=leave
  document.addEventListener('keydown',onEscape)
  window.addEventListener('scroll',onScroll,{passive:true})
  start.focus({preventScroll:true})
}

