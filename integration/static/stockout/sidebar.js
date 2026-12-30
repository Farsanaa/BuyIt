(() => {
  const sidebar = document.getElementById('admin-sidebar')
  const toggle = document.querySelector('.nav-toggle')
  const mobile = matchMedia('(max-width:900px)')
  const sections = [...sidebar.querySelectorAll('.section-toggle')]
  const current = sections.find(b=>b.hasAttribute('aria-current'))
  let selected = current, timer, keyboard = false
  function showSection(section) {
    selected = section
    for(const b of sections){
      const open = b === section && sidebar.classList.contains('expanded')
      b.setAttribute('aria-expanded',open)
      document.getElementById(b.getAttribute('aria-controls')).inert = !open
    }
  }
  function expand() {
    clearTimeout(timer);timer=null
    if(sidebar.classList.contains('expanded'))return
    sidebar.classList.add('expanded')
    toggle.setAttribute('aria-expanded','true')
    showSection(selected)
  }
  function collapse() {
    clearTimeout(timer);timer=null
    sidebar.classList.remove('expanded')
    toggle.setAttribute('aria-expanded','false')
    showSection(selected)
    sidebar.scrollTo({top:0,behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth"})
  }
  function layout(){
    if(sidebar.matches(':modal'))sidebar.close()
    sidebar.open=!mobile.matches
    collapse()
  }
  layout()
  mobile.addEventListener('change',layout)
  toggle.onclick=()=>{expand();sidebar.showModal()}
  sidebar.addEventListener('close',collapse)
  sidebar.querySelector('.drawer-heading button').onclick=()=>sidebar.close()
  for(const b of sections)b.onclick=()=>{
    const open=b.getAttribute('aria-expanded')==='true'
    expand()
    showSection(open?null:b)
    if(!open)b.scrollIntoView({block:'nearest'})
  }
  function away(){
    if(!mobile.matches && !(keyboard && sidebar.contains(document.activeElement))){
      clearTimeout(timer);timer=null
      timer=setTimeout(collapse,250)
    }
  }
  document.addEventListener('pointermove',e=>{
    if(mobile.matches || e.pointerType!=='mouse')return
    const r=sidebar.getBoundingClientRect()
    if(e.clientY>=r.top-8 && e.clientY<=r.bottom+8 && e.clientX<=(sidebar.classList.contains("expanded") ? r.right+14 : 95)){
      expand()
    }else if(sidebar.classList.contains('expanded') && !timer){
      away()
    }
  },{passive:true})
  document.documentElement.addEventListener('pointerleave',away)
  document.addEventListener('pointerdown',e=>{
    keyboard=false
    if(!mobile.matches && !sidebar.contains(e.target))collapse()
  })
  document.addEventListener('keydown',e=>{
    keyboard=true
    if(e.key==='Escape' && !mobile.matches){
      if(sidebar.contains(document.activeElement))document.activeElement.blur()
      collapse()
    }
  })
  sidebar.addEventListener('focusin',()=>{if(keyboard)expand()})
  sidebar.addEventListener('focusout',e=>{if(!mobile.matches && !sidebar.contains(e.relatedTarget))setTimeout(()=>{
    if(!sidebar.contains(document.activeElement))collapse()
  },0)})
  sidebar.addEventListener('click',e=>{
    if(e.target===sidebar && e.clientX>sidebar.getBoundingClientRect().right)sidebar.close()
  })
  sidebar.querySelector('form').addEventListener('submit',()=>document.getElementById('dashboard-transition')?.remove())

  const search=document.querySelector('.page-search')
  const field=search.querySelector('input')
  const find=search.querySelector('button')
  const hits=document.getElementById('page-hits')
  const links=[...sidebar.querySelectorAll('.page-link,.new-item')]
  function hide(){
    hits.hidden=true
    search.classList.remove('finding')
    find.setAttribute('aria-expanded','false')
  }
  function filter(){
    const term=field.value.trim().toLowerCase()
    hits.replaceChildren()
    for(const link of links){
      const section=link.closest('.nav-section').querySelector('button').getAttribute('aria-label')
      const label=link.getAttribute('aria-label')||link.textContent
      if(!term && link.classList.contains('new-item'))continue
      if(!(section+' '+label).toLowerCase().includes(term))continue
      const a=document.createElement('a')
      a.href=link.href
      a.textContent=label
      const group=document.createElement('small')
      group.textContent=section
      a.append(group)
      hits.append(a)
    }
    if(!hits.childElementCount){
      const empty=document.createElement('p')
      empty.textContent='No matching pages'
      hits.append(empty)
    }
    hits.hidden=false
    find.setAttribute('aria-expanded','true')
  }
  function start(){search.classList.add('finding');field.focus();filter()}
  find.onclick=start
  field.onfocus=filter
  field.oninput=filter
  field.onkeydown=e=>{
    if(e.key==='Enter')hits.querySelector('a')?.click()
    if(e.key==='ArrowDown'){e.preventDefault();hits.querySelector('a')?.focus()}
  }
  document.addEventListener('keydown',e=>{
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&!sidebar.matches(':modal')){e.preventDefault();start()}
    if(e.key==='Escape' && !hits.hidden){hide();find.focus()}
  })
  document.addEventListener('click',e=>{if(!search.contains(e.target))hide()})
  search.addEventListener('focusout',e=>{if(!search.contains(e.relatedTarget))hide()})
})()

