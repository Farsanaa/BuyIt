const $=s=>document.querySelector(s)
const fx=$('#fx'),nav=$('nav')
const names=['Shopping bag','Smiley wink','Unwrap','Lock & key','Letter shuffle','Shopping cart','Liquid wave','Greetings']
let selected=0,timer,running=[]
const ease='cubic-bezier(.22,.76,.24,1)'
function animate(el,frames,duration,delay=0,easing=ease){
  const a=el.animate(frames,{duration,delay,easing,fill:'both'})
  running.push(a)
}
function transform(el,values,duration,delay=0,curve=ease){
  animate(el,values.map(transform=>({transform})),duration,delay,curve)
}
function pop(el,delay=0){
  transform(el,['scale(0) translateY(50px)','scale(1.1) translateY(-6px)','scale(1)'],550,delay)
}
function exit(el,delay){
  animate(el,[{opacity:1,scale:1},{opacity:0,scale:.7}],300,delay)
}
function icon(body,cls=''){
  fx.innerHTML='<svg class="symbol '+cls+'" viewBox="0 0 120 120">'+body+'</svg>'
  return fx.firstElementChild
}
function smile(){
  const face=icon('<circle cx="60" cy="60" r="51"/><path d="M39 45v10M81 45v10" stroke-width="9"/><path d="M32 72Q60 106 88 72"/>','face')
  const eyes=face.children[1]
  transform(eyes,['scaleY(1)','scaleY(.05)','scaleY(1)'],170,440,'linear')
  const wink=eyes.cloneNode()
  eyes.setAttribute('d','M39 45v10')
  wink.setAttribute('d','M81 45v10')
  face.append(wink)
  transform(wink,['scaleY(1)','scaleY(.05)','scaleY(1)','scaleY(1)','rotate(90deg)','rotate(90deg)','rotate(0deg)'],720,440,'linear')
  return face
}
function play(i,all=false){
  clearTimeout(timer)
  running.forEach(a=>a.cancel())
  running=[]
  fx.replaceChildren()
  selected=i
  history.replaceState(null,'','#'+(i+1))
  Array.from(nav.children).forEach((b,j)=>b.setAttribute('aria-pressed',i===j))
  const button=nav.children[i]
  nav.scrollLeft=button.offsetLeft-nav.offsetLeft-(nav.clientWidth-button.offsetWidth)/2
  $('#all').textContent=all?'Ⅱ Stop':'▶ Play all'
  const stage=$('#stage'),width=stage.clientWidth,height=stage.clientHeight
  const panel=$('.panel'),head=$('header')
  let reveal=1300,from='translateY(20px)'
  if(i===0){
    const bag=icon('<path d="M39 47V30a21 21 0 0 1 42 0v17"/><path fill="#151711" d="M19 38H101L109 110H11Z"/><path stroke="#b2f639" d="M40 70Q60 96 80 70"/>')
    pop(bag)
    transform(bag.children[0],['none','translateY(-10px)','translateY(6px)'],500,510)
    transform(bag.children[1],['scaleX(1)','scaleX(1.16) scaleY(.85)'],340,830)
    animate(bag,[{translate:'0 0',opacity:1},{translate:'0 160px',opacity:0}],400,1070)
    reveal=1100
    from='translateY(90px) scale(.45)'
  }else if(i===1){
    const face=smile()
    pop(face)
    animate(face,[{rotate:'0deg'},{rotate:'-12deg'},{rotate:'0deg'}],530,710)
    exit(face,1300)
    reveal=1510
  }else if(i===2){
    fx.innerHTML='<div class="flap top"></div><div class="flap bottom"></div><div class="seal">Stockout!</div>'
    pop($('.seal'))
    animate($('.seal'),[{rotate:'-10deg',opacity:1},{rotate:'22deg',translate:'40px -80px',opacity:0}],430,580)
    transform($('.top'),['none','translateY(-101%)'],910,820)
    transform($('.bottom'),['none','translateY(101%)'],910,820)
    reveal=830
    from='scale(.95)'
  }else if(i===3){
    const lock=icon('<path d="M34 57V34a26 26 0 0 1 52 0v23" stroke-width="10"/><rect x="16" y="49" width="88" height="64" rx="13" fill="#151711"/><path stroke="#b2f639" stroke-width="10" d="M60 77v13"/><g stroke="#b2f639"><circle cx="60" cy="77" r="8"/><path d="M68 77H104V87M95 77V84"/></g>')
    pop(lock)
    transform(lock.lastElementChild,['translateX(90px) scale(0)','none','rotate(15deg)','rotate(-12deg)','none'],770,390)
    lock.lastElementChild.style.transformOrigin='8px 8px'
    transform(lock.firstElementChild,['none','translateY(-16px) rotate(-19deg)'],450,1010)
    exit(lock,1460)
    reveal=1600
    from='translateX(40px)'
  }else if(i===4){
    const word=$('.brand svg').cloneNode(true)
    word.querySelector('defs').remove()
    word.classList.add('word')
    fx.append(word)
    const letters=[...word.querySelector('g').children,word.lastElementChild]
    letters.forEach((letter,j)=>transform(letter,['translateY('+(j%2?90:-90)+'px) scale(0)','translateY(-7px) scale(1.09)','none'],520,j*87))
    animate(word.lastElementChild,[{rotate:'0deg'},{rotate:'15deg'},{rotate:'-11deg'},{rotate:'6deg'},{rotate:'0deg'}],440,1150,'ease-in-out')
    exit(word,1630)
    reveal=1820
  }else if(i===5){
    const cart=icon('<path d="M5 20H22L39 87H101M29 38H112L100 75H36"/><circle cx="47" cy="102" r="7" fill="#151711"/><circle cx="91" cy="102" r="7" fill="#151711"/>','cart')
    const d=width/2+110
    transform(cart,['translateX(-'+d+'px)','translateX('+d+'px)'],2350,0,'linear')
    ;[7,3,1].forEach((n,j)=>{
      const img=document.createElement('img')
      img.src=n+'.webp'
      fx.prepend(img)
      const x=(j-1)*width*.28
      const delay=1175+x/d*1175-490
      animate(img,[{transform:'translate('+x+'px,-'+height*.37+'px) rotate(-35deg) scale(0)'},{transform:'translate('+x+'px,-90px) scale(1)',offset:.45},{transform:'translate('+x+'px,0) scale(.4)',opacity:0}],530,delay,'ease-in')
    })
    reveal=2070
  }else if(i===6){
    fx.innerHTML='<svg class="wave" preserveAspectRatio="none" viewBox="0 0 100 120"><path fill="#79dc24" d="M0 10Q25 -8 50 10T100 10V120H0Z"/><path fill="#bcfa40" d="M0 16Q25 2 50 16T100 16V120H0Z"/></svg>'
    transform($('.wave'),['translateY(90%)','translateY(-18%)','translateY(-21%)','translateY(-120%)'],2040,0,'ease-in-out')
    transform($('.wave path:last-child'),['translateY(10px)','translateY(-5px)','translateY(18px)'],1900)
    reveal=1180
  }else{
    ;['Hey there!','Namaskaram!'].forEach((text,j)=>{
      const el=document.createElement('div')
      el.className='greeting'
      el.textContent=text
      fx.append(el)
      animate(el,[{opacity:0,translate:'0 22px'},{opacity:1,translate:'0 0',offset:.24},{opacity:1,translate:'0 0',offset:.78},{opacity:0,translate:'0 -20px'}],900,150+j*900,'ease-in-out')
    })
    const h=$('h1'),rect=h.getBoundingClientRect()
    const dy=stage.getBoundingClientRect().top+height/2-rect.top-rect.height/2
    animate(h,[{opacity:0,translate:'0 '+(dy+18)+'px'},{opacity:1,translate:'0 '+dy+'px',offset:.23},{opacity:1,translate:'0 '+dy+'px',offset:.53},{opacity:1,translate:'0 0'}],1070,1950,'ease-in-out')
    reveal=2600
  }
  const targets=i===7?[...panel.children].slice(1):[panel]
  targets.forEach(el=>animate(el,[{opacity:0,transform:from},{opacity:1,transform:'none'}],550,reveal))
  animate(head,[{opacity:0},{opacity:1}],450,reveal)
  if(all)timer=setTimeout(()=>i<7?play(i+1,true):$('#all').textContent='▶ Play all',reveal+1600)
}
async function init(){
  const source=await fetch('signin.html')
  const doc=new DOMParser().parseFromString(await source.text(),'text/html')
  $('#screen').append(doc.querySelector('header'),doc.querySelector('main'))
  $('#reason').textContent='Sign in to shop on your campus.'
  names.forEach((name,i)=>{
    const b=document.createElement('button')
    b.innerHTML='<span>0'+(i+1)+'</span>'+name
    b.onclick=()=>play(i)
    nav.append(b)
  })
  $('#replay').onclick=()=>play(selected)
  $('#all').onclick=()=>{
    if($('#all').textContent.includes('Stop')){
      clearTimeout(timer)
      $('#all').textContent='▶ Play all'
    }else play(0,true)
  }
  await document.fonts.ready
  const n=Number(location.hash.slice(1))-1
  selected=names[n]?n:0
  if(matchMedia('(prefers-reduced-motion:reduce)').matches)nav.children[selected].setAttribute('aria-pressed','true')
  else play(selected)
}
init()
