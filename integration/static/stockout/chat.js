(() => {
  const {user,inbox} = document.body.dataset
  const form = document.querySelector('#composer')
  const log = document.querySelector('.notes[data-chat]')
  const list = document.querySelector('#thread-list')
  const search = document.querySelector('.contact-search input')
  function filterThreads() {
    const value = search.value.trim().toLowerCase()
    for (const link of list.querySelectorAll('a')) link.hidden = !link.textContent.toLowerCase().includes(value)
    document.querySelector('#no-contacts').hidden = !value || !!list.querySelector('a:not([hidden])')
  }
  if (list) {
    search.addEventListener('input',filterThreads)
    const layout = document.querySelector('.mail-layout')
    const divider = layout.querySelector('.divider')
    const key = 'stockout-inbox-width'
    let width = 34
    function resize(value) {
      width = Math.min(48, Math.max(26,value))
      layout.style.setProperty('--contacts',width+'%')
      divider.setAttribute('aria-valuenow',Math.round(width))
    }
    function saveWidth() { try {localStorage.setItem(key,width)} catch {} }
    try {resize(Number(localStorage.getItem(key)) || width)} catch {}
    divider.onpointerdown = event=>{
      divider.setPointerCapture(event.pointerId)
      layout.classList.add('dragging')
    }
    divider.onpointermove = event=>{
      if (!divider.hasPointerCapture(event.pointerId)) return
      const bounds = layout.getBoundingClientRect()
      resize((event.clientX-bounds.left-divider.offsetWidth/2)*100/bounds.width)
    }
    divider.onlostpointercapture = ()=>{layout.classList.remove('dragging');saveWidth()}
    divider.onkeydown = event=>{
      if (!['ArrowLeft','ArrowRight'].includes(event.key)) return
      event.preventDefault()
      resize(width+(event.key==='ArrowLeft'?-2:2))
      saveWidth()
    }
    divider.ondblclick = ()=>{resize(34);saveWidth()}
  }
  const alert = document.querySelector('#chat-alert')
  const status = document.querySelector('#chat-status')
  const menu = document.querySelector('#message-alerts')
  const discussion = document.querySelector('#discussion-alerts')
  const bell = document.querySelector('#bell')
  const handoffMenu = document.querySelector('#handoff-alerts')
  const orderKey = 'stockout-orders-'+user
  let displayedOrders = ''
  function markOrders(){
    if (document.querySelector('#updates').hidden) return
    try {localStorage.setItem(orderKey,displayedOrders)} catch {}
    bell.classList.remove('new-handoff')
  }
  new MutationObserver(markOrders).observe(document.querySelector('#updates'),{attributeFilter:['hidden']})
  function showOrders(orders){
    const signature = JSON.stringify(orders)
    if(displayedOrders===signature) return
    displayedOrders = signature
    const empty = document.querySelector('#no-order-updates')
    if(empty) empty.hidden = orders.length>0
    for(const update of document.querySelectorAll('#updates [data-update]')){
      update.hidden = orders.some(order=>order.url===update.getAttribute('href'))
    }
    let seen
    try {seen=localStorage.getItem(orderKey)} catch {}
    bell.classList.toggle('new-handoff',orders.length>0 && seen!==signature)
    handoffMenu.replaceChildren(...orders.map(order=>{
      const link=tag('a',order.delivered?'Delivery confirmed':'New order placed')
      link.append(tag('small',order.number+' ↗'))
      link.href=order.url
      if(order.delivered){
        for(const proof of document.querySelectorAll('[data-proof]')){
          if(proof.dataset.proof!==order.number) continue
          if(!proof.querySelector('img')) continue
          proof.querySelector('img').remove()
          proof.querySelector('strong').textContent='Delivery confirmed'
          proof.querySelector('p')?.remove()
          if(location.pathname===order.url) location.reload()
        }
      }
      return link
    }))
    markOrders()
  }
  const seenKey = 'stockout-discussion-'+user
  let seen = 0, lastDiscussion = ''
  try { seen = Number(localStorage.getItem(seenKey)) || 0 } catch {}
  function readPanel() {
    if (document.querySelector('#updates').hidden || !discussion.firstChild) return
    seen = Math.max(seen,Number(discussion.firstChild.dataset.event))
    try { localStorage.setItem(seenKey,seen) } catch {}
    bell.classList.remove('new-discussion')
  }
  new MutationObserver(readPanel).observe(document.querySelector('#updates'),{attributeFilter:['hidden']})
  function showDiscussion(events) {
    const key = JSON.stringify(events)
    if (lastDiscussion===key) return
    lastDiscussion = key
    discussion.replaceChildren(...events.map(event=>{
      const link = tag('a',event.sender+(event.reply?' replied on ':' commented on ')+event.item)
      link.dataset.event = event.id
      // A fragment alone cannot open a new reply on an already-open listing.
      const target = new URL(event.url,location.origin)
      target.searchParams.set('discussion',event.id)
      link.href = target.href
      link.append(tag('small',event.preview))
      return link
    }))
    bell.classList.toggle('new-discussion',events[0]?.id>seen)
    readPanel()
  }
  document.querySelectorAll('.comment-box textarea').forEach(field=>{
    field.oninput = ()=>field.setCustomValidity(field.value.trim()?'':'Please enter some text.')
  })
  const endpoint = inbox
  const mode = list ? 'inbox' : 'alerts'
  let last = Number(log?.lastElementChild?.dataset.id || 0)
  let timer, toastTimer, request, sending = false, previous, previousList, highest = 0
  const tag = (name,text) => {
    const node = document.createElement(name)
    node.textContent = text
    return node
  }
  const clock = new Intl.DateTimeFormat(undefined,{hour:'numeric',minute:'2-digit'})
  function stamp(node,utc) {
    const date = new Date(utc.replace(' ','T')+'Z')
    node.title = date.toLocaleString()
    node.textContent = (date.toDateString()===new Date().toDateString()?'':date.toLocaleDateString()+' · ')+clock.format(date)
  }
  log?.querySelectorAll('[data-id] small').forEach(node=>stamp(node,node.textContent.slice(0,19)))
  function notify(alerts) {
    const key = JSON.stringify(alerts)
    if (previous === key) return
    const total = alerts.reduce((n,a)=>n+a.count,0)
    document.querySelector('#bell').classList.toggle('new-chat',total>0)
    for (const link of document.querySelectorAll('a[href="'+inbox+'"]')) {
      if (link.matches('#account a,.shop-heading a')) {
        (link.querySelector('span') || link).textContent = total ? 'Messages ('+total+')' : 'Messages'
      }
    }
    menu.replaceChildren(...alerts.map(a=>{
      const link = tag('a',a.count===1 ? 'You’ve got a message ↗' : a.count+' new messages ↗')
      link.href = a.url
      link.append(tag('small',a.sender+' · '+a.item))
      return link
    }))
    const latest = alerts[0]
    if (!latest || latest.id<highest) alert.hidden = true
    else if (latest.id > highest && previous !== undefined) {
      const link = alert.querySelector('a')
      link.href = latest.url
      link.textContent = 'You’ve got a message from '+latest.sender+' ↗'
      alert.hidden = false
      clearTimeout(toastTimer)
      toastTimer = setTimeout(()=>alert.hidden=true,6500)
    }
    highest = Math.max(highest,latest?.id || 0)
    previous = key
  }
  alert.querySelector('button').onclick = ()=>alert.hidden=true
  const works = document.querySelector('#work-alerts')
  const workKey = 'stockout-work-'+user
  let lastWorks = '', workSeen = 0
  try {workSeen = Number(localStorage.getItem(workKey)) || 0} catch {}
  function markWorks() {
    if (!works.firstChild || document.querySelector('#updates').hidden) return
    workSeen = Math.max(workSeen,Number(works.firstChild.dataset.event))
    try {localStorage.setItem(workKey,workSeen)} catch {}
    bell.classList.remove('new-work')
  }
  new MutationObserver(markWorks).observe(document.querySelector('#updates'),{attributeFilter:['hidden']})
  function showWorks(events) {
    const key = JSON.stringify(events)
    if (lastWorks===key) return
    lastWorks=key
    works.replaceChildren(...events.map(e=>{
      const link = tag('a',e.sender+(e.kind==='like'?' liked ':' commented on ')+e.item)
      link.href=e.url+'?activity='+e.id
      link.dataset.event=e.id
      if(e.preview) link.append(tag('small',e.preview))
      return link
    }))
    bell.classList.toggle('new-work',events[0]?.id>workSeen)
    markWorks()
  }
  function display(data) {
    if (String(data.user)!==user) return location.reload()
    notify(data.alerts)
    showWorks(data.works || [])
    showDiscussion(data.discussion || [])
    showOrders(data.handoffs || [])
    if (list && data.threads) {
      previousList = data.version
      const focused = list.contains(document.activeElement) && document.activeElement.href
      if (data.threads.length) list.replaceChildren(...data.threads.map(t=>{
        const link = tag('a','')
        link.className = 'thread-link'
        link.href = t.url
        if (t.url===location.pathname) link.setAttribute('aria-current','page')
        const name = tag('strong',t.name)
        if (t.unread) {
          const dot = tag('small','')
          dot.setAttribute('aria-label','Unread')
          name.append(dot)
        }
        const avatar = tag('i',t.name.slice(0,1).toUpperCase())
        avatar.setAttribute('aria-hidden','true')
        link.append(avatar,name,tag('span',t.item),tag('p',t.body))
        return link
      }))
      filterThreads()
      if (focused) [...list.children].find(el=>el.href===focused)?.focus({preventScroll:true})
    }
  }
  let read = 0, watcher, retry
  function appendNotes(data) {
    if (String(data.user)!==user) return location.reload()
    read = Math.max(read,data.read)
    const nearEnd = log.scrollHeight-log.clientHeight-log.scrollTop < 80
    if (data.notes.length) log.querySelector('p')?.remove()

    for (const n of data.notes) {
      if (n.id<=last) continue
      const bubble = tag('div',n.body)
      bubble.dataset.id = last = n.id
      if (n.mine) bubble.className='mine'
      const time = tag('small','')
      stamp(time,n.sent)
      bubble.append(time)
      log.append(bubble)
    }
    const mine = log.querySelectorAll('.mine[data-id]')
    const latest = mine[mine.length-1]
    log.querySelector('[data-receipt]')?.remove()
    if (latest) {
      const label = tag('span', Number(latest.dataset.id)<=read?' · Seen':' · Sent')
      label.dataset.receipt=''
      latest.querySelector('small').append(label)
    }
    if (nearEnd || sending) log.scrollTop=log.scrollHeight
  }
  async function listen() {
    clearTimeout(retry)
    watcher?.abort()
    if (!form || document.hidden) return
    const current = watcher = new AbortController()
    const timeout = setTimeout(()=>current.abort(),18000)
    let delay = 0
    try {
      const response = await fetch(location.pathname+'?live=updates&after='+last+'&read='+read,
        {signal:current.signal,cache:'no-store'})
      if (!response.ok || response.redirected) throw Error()
      const data = await response.json()
      if (watcher!==current || document.hidden) return
      appendNotes(data)
      if(status.dataset.retry) {status.textContent=''; delete status.dataset.retry}
    } catch {
      delay = 1600
      if(watcher===current && !status.textContent) {
        status.dataset.retry='1'
        status.textContent='Reconnecting…'
      }
    } finally {
      clearTimeout(timeout)
      if(watcher===current && !document.hidden) retry=setTimeout(listen,delay)
    }
  }
  async function refresh(body) {
    if (!body) clearTimeout(timer)
    if (document.hidden && !body) return
    if (!body) request?.abort()
    const current = new AbortController()
    if (!body) request=current
    const timeout = setTimeout(()=>current.abort(),12000)
    if (body) sending = true
    try {
      const response = await fetch((body?location.pathname:endpoint)+'?live='+(body?'send':mode)+'&after='+last+'&version='+(previousList||''),{
        method:body?'POST':'GET',body,signal:current.signal,cache:'no-store'
      })
      // A transient redirect from a background poll must not navigate the page.
      if (response.redirected) {
        if (status) status.textContent='Session unavailable. Sign in again if this continues.'
        return
      }
      if (!response.ok) throw Error()
      const data = await response.json()
      if (!body && current!==request) return
      if (!body) display(data)
      if (body) {
        appendNotes(data)
        if(data.notes.some(note=>!note.mine)) listen()
        status.textContent=''
        return true
      } else if (status?.dataset.offline) {
        status.textContent=''
        delete status.dataset.offline
      }
    } catch {
      if ((!body && current!==request) || !status) return
      if (body) {
        delete status.dataset.offline
        status.textContent='Send not confirmed. Check the conversation before trying again.'
      } else if (!status.textContent) {
        status.dataset.offline='1'
        status.textContent='Reconnecting…'
      }
    } finally {
      clearTimeout(timeout)
      if (body) sending=false
      else if (request===current) {
        if (!document.hidden) timer=setTimeout(()=>refresh(),form?1100:2000)
      }
    }
  }
  if (form) {
    const field = form.elements.body
    field.addEventListener('keydown',e=>{
      if (e.key==='Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault()
        form.requestSubmit()
      }
    })
    form.onsubmit = async e=>{
      e.preventDefault()
      if (sending || !field.value.trim()) return
      const draft = new FormData(form)
      field.value=''
      field.focus()
      form.querySelector('button').disabled=true
      const sent = await refresh(draft)
      if(!sent) field.value=[draft.get('body'),field.value].filter(Boolean).join('\n')
      form.querySelector('button').disabled=false
      field.focus()
    }
  }
  function resume(){ refresh(); listen() }
  function suspend() {
    clearTimeout(timer)
    clearTimeout(retry)
    watcher?.abort()
    request?.abort()
    watcher = request = null
  }
  resume()
  document.addEventListener('visibilitychange',()=>document.hidden ? suspend() : resume())
  window.addEventListener('pageshow',event=>{ if (event.persisted) resume() })
  window.addEventListener('online',resume)
  window.addEventListener('pagehide',suspend)
})()
