;(() => {
  const desktop = matchMedia('(min-width:768px) and (hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)')
  const dot = document.createElement('span')
  dot.className = 'cursor-dot'
  dot.setAttribute('aria-hidden','true')
  let x, y, targetX, targetY, lastTime, frame, idle
  function hide() {
    clearTimeout(idle)
    cancelAnimationFrame(frame)
    frame = null
    dot.remove()
  }
  function glide(now) {
    // Keep the same short trail at different screen refresh rates.
    const step = 1 - Math.exp(-Math.max(0, now - lastTime) / 65)
    lastTime = now
    x += (targetX - x) * step
    y += (targetY - y) * step
    if (Math.hypot(targetX - x, targetY - y) < .15) {
      x = targetX
      y = targetY
      frame = null
    } else frame = requestAnimationFrame(glide)
    dot.style.translate = x+'px '+y+'px'
  }
  function follow(event) {
    if (event.pointerType !== 'mouse') return hide()
    targetX = event.clientX + 9
    targetY = event.clientY + 9
    if (!dot.isConnected) {
      x = targetX
      y = targetY
      dot.style.translate = x+'px '+y+'px'
      document.body.append(dot)
    } else if (frame == null) {
      lastTime = performance.now()
      frame = requestAnimationFrame(glide)
    }
    dot.classList.remove('idle')
    clearTimeout(idle)
    idle = setTimeout(()=>dot.classList.add('idle'),650)
    dot.classList.toggle('interactive', !!event.target.closest('a[href],button:enabled,input:enabled,select:enabled,textarea:enabled,label,summary,[role=button],img,.photo,.reel'))
  }
  function sync() {
    hide()
    if (desktop.matches) document.addEventListener('pointermove',follow,{passive:true})
    else document.removeEventListener('pointermove',follow)
  }
  desktop.addEventListener('change',sync)
  document.documentElement.addEventListener('pointerleave',hide)
  window.addEventListener('blur',hide)
  sync()
})()

document.addEventListener('error', event => {
  if (event.target.matches?.('.photo img')) event.target.remove()
}, true)
document.addEventListener('click', async event => {
    const button = event.target.closest('.save')
    if (!button) return
    const feedback = document.querySelector('#feedback')
    button.disabled = true
    try {
      const response = await fetch(button.dataset.save, {
        method: 'POST',
        headers: {'X-CSRFToken': account.querySelector('input').value},
        body: new URLSearchParams({save: button.getAttribute('aria-pressed') === 'true' ? '0' : '1'})
      })
      if (!response.ok) throw new Error()
      const {saved} = await response.json()
      button.setAttribute('aria-pressed', String(saved))
      feedback.classList.add('success')
      feedback.textContent = saved ? 'Saved for this session.' : 'Removed from saved items.'
      for (const other of document.querySelectorAll('.save')) {
        if (other.dataset.save === button.dataset.save) other.setAttribute('aria-pressed', String(saved))
      }
      if (!saved && new URLSearchParams(location.search).get('group') === 'Saved') {
        document.querySelector('main .save[data-save="'+button.dataset.save+'"]')?.closest('article')?.remove()
        if (searchPanel.hidden) location.reload()
      }
    } catch {
      feedback.classList.remove('success')
      feedback.textContent = 'Could not save this change. Refresh and try again.'
    } finally {
      button.disabled = false
    }
})
const shopForm = document.querySelector('.shop-fields')
if (shopForm) {
  shopForm.elements.phone.inputMode = 'tel'
  for (const target of document.querySelectorAll('[data-preview]')) {
    const field = shopForm.elements[target.dataset.preview]
    const placeholder = target.textContent
    function preview() {
      target.textContent = field.value.trim() || placeholder
      target.hidden = !target.textContent
    }
    field.addEventListener('input', preview)
    preview()
  }
}
const profile = document.querySelector('#profile')
const account = document.querySelector('#account')
const active = document.querySelector('[data-section="' + document.body.dataset.active + '"]')
active?.setAttribute('aria-current', 'page')
function showAccount(show) {
  account.hidden = !show
  profile.setAttribute('aria-expanded', String(show))
}
profile.addEventListener('click', () => showAccount(account.hidden))
const bell = document.querySelector('#bell')
const updates = document.querySelector('#updates')
const latestUpdate = updates.querySelector('[data-update]')?.dataset.update
try {
  if (latestUpdate && sessionStorage.getItem('stockout-update') !== latestUpdate) bell.classList.add('unseen')
} catch {}
function showUpdates(open) {
  updates.hidden = !open
  bell.setAttribute('aria-expanded',String(open))
  if (open && latestUpdate) {
    bell.classList.remove('unseen')
    try { sessionStorage.setItem('stockout-update',latestUpdate) } catch {}
  }
}
bell.addEventListener('click',()=>showUpdates(updates.hidden))

const sellTrigger = document.querySelector('header .sell')
const sellMenu = document.querySelector('#sell-menu')
let sellTimer
function positionSell() {
  if (sellMenu.hidden) return
  const header = sellTrigger.closest('header').getBoundingClientRect()
  const trigger = sellTrigger.getBoundingClientRect()
  sellMenu.style.left = Math.max(8,Math.min(trigger.left-header.left+(trigger.width-sellMenu.offsetWidth)/2,header.width-sellMenu.offsetWidth-8))+'px'
  sellMenu.style.top = trigger.bottom-header.top+12+'px'
}
function showSell(open) {
  clearTimeout(sellTimer)
  sellMenu.hidden = !open
  sellTrigger.setAttribute('aria-expanded',String(open))
  if (open) {
    showAccount(false)
    showUpdates(false)
    positionSell()
  }
}
for (const el of [sellMenu,sellTrigger]) {
  el.addEventListener('pointerenter', e=>{if(e.pointerType==='mouse')showSell(true)})
  el.addEventListener('pointerleave', e=>{
    if(e.pointerType==='mouse' && !sellMenu.contains(document.activeElement))
      sellTimer=setTimeout(()=>showSell(false),180)
  })
}
sellTrigger.addEventListener('click',e=>{
  showSell(e.pointerType==='mouse' || sellMenu.hidden)
  if(!e.detail && !sellMenu.hidden) sellMenu.querySelector('a').focus()
})
sellTrigger.addEventListener('keydown', e=>{
  if (e.key==='ArrowDown') {
    e.preventDefault()
    showSell(true)
    sellMenu.querySelector('a').focus()
  }
})
window.addEventListener('resize',positionSell)
window.addEventListener('scroll',()=>{if(!sellMenu.hidden)showSell(false)},{passive:true})
for (const icon of document.querySelectorAll('header [data-section]')) {
  const line = document.createElement('i')
  line.className = 'nav-line'
  const surface = document.createElement('i')
  surface.className = 'nav-surface'
  icon.append(surface)
  icon.append(line)
}
let opened
function hideMenu() {
  if (!opened) return
  opened.nextElementSibling.hidden = true
  opened.setAttribute('aria-expanded', 'false')
  opened = null
}
function showMenu(tab) {
  if (opened === tab) return
  hideMenu()
  const menu = tab.nextElementSibling
  menu.hidden = false
  tab.setAttribute('aria-expanded', 'true')
  opened = tab
  positionMenu(tab, menu)
}
function positionMenu(tab, menu) {
  const offset = tab.getBoundingClientRect().left
  menu.style.left = Math.min(0, innerWidth - offset - menu.offsetWidth - 16) + 'px'
}
for (const tab of document.querySelectorAll('.tab[aria-controls]')) {
  const group = tab.parentElement
  group.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse') showMenu(tab)
  })
  group.addEventListener('pointerleave', event => {
    if (event.pointerType === 'mouse' && opened === tab) hideMenu()
  })
  tab.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown' || event.key === ' ') {
      event.preventDefault()
      showMenu(tab)
      tab.nextElementSibling.querySelector('a').focus()
    }
  })
}
function dismiss(event) {
  if (!sellMenu.contains(event.target) && !sellTrigger.contains(event.target)) showSell(false)
  if (!updates.contains(event.target) && !bell.contains(event.target)) showUpdates(false)
  if (!account.contains(event.target) && !profile.contains(event.target)) showAccount(false)
  if (opened && !opened.parentElement.contains(event.target)) hideMenu()
}
document.addEventListener('pointerdown', dismiss)
document.addEventListener('focusin', dismiss)
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return
  if (!sellMenu.hidden) { showSell(false); sellTrigger.focus() }
  if (!updates.hidden) {
    showUpdates(false)
    bell.focus()
  }
  if (opened) {
    opened.focus()
    hideMenu()
  }
  if (!account.hidden) {
    showAccount(false)
    profile.focus()
  }
})
window.addEventListener('resize', () => {
  if (opened) positionMenu(opened, opened.nextElementSibling)
})
for (const thumb of document.querySelectorAll('.thumbs button')) {
  thumb.addEventListener('click', () => {
    document.querySelector('#feature').src = thumb.querySelector('img').src
  })
}
const delivery = document.querySelector('#delivery-method')
if (delivery) {
  function updateDelivery() {
    for (const field of document.querySelectorAll('[data-field]')) {
      const name = field.dataset.field
      if (name === 'address') field.hidden = delivery.value !== 'seller_delivery'
      if (['class_name', 'year', 'room_number'].includes(name)) field.hidden = delivery.value !== 'college_pickup'
    }
  }
  delivery.addEventListener('change', updateDelivery)
  updateDelivery()
}

// Keep BuyIt's regular links and forms as fallbacks. The panels reuse the same
// server-rendered results, stock checks, cart quantities and seller totals.
// Animate only visible items. Content remains readable if animations are interrupted.
const calmMotion = matchMedia('(prefers-reduced-motion: reduce)')
const contentObserver = new IntersectionObserver(entries=>{
  let order = 0
  for(const entry of entries){
    if(!entry.isIntersecting) continue
    const el = entry.target
    contentObserver.unobserve(el)
    if(calmMotion.matches || !el.isConnected) continue
    if (el.closest('.welcome')) continue
    const compact = el.closest('dialog') || el.matches('.thread-link,.line,.comment-entry,.work-rows a')
    el.animate([{opacity:0,translate:compact?'0 7px':'0 14px'},{opacity:1,translate:'0 0'}],{
      duration:compact?260:420,delay:Math.min(7,order++)*30,
      easing:'cubic-bezier(.2,.75,.22,1)',fill:'backwards'
    })
  }
},{threshold:0})
function watchContent(root){
  if(calmMotion.matches) return
  root.querySelectorAll([
    '.pickup','.heading','.deal-title','.back','.pages',
    '.grid>article','.shop-stage','.line','.cart-line','.bag-total',
    'main>.split>div','main>.split>section','main>.split>form',
    'main>.banner','main>.panel','main>.narrow','main>.empty','main>form','main>h1','main>h2',
    '.storefront','.shop-setup','.shop-heading','.site-foot',
    '.folio-grid>a','.work-post','.work-rows a','.comment-entry','.thread-link',
    '.checkout-heading','.checkout-body section','.member-heading','.maker-info','.member-details',
    '.analytics .metrics>div','.analysis-pair>section','.report-head','.work-report','.proof',
    '.settings-side','.settings-form','.shop-discussion','.groups','.shop-fields','.chat-head'
  ].join(','))
    .forEach(el=>{if(!el.closest('.welcome')) contentObserver.observe(el)})
}
watchContent(document.body)
const greetingCard = document.querySelector('#marketplace')
if (greetingCard) {
  const slides = [...greetingCard.querySelectorAll('.reel img')]
  let opened = false
  function openGreeting(){
    if (opened) return
    opened = true
    if (calmMotion.matches || !greetingCard.animate) return
    // Keep the resting layout visible if the entrance is interrupted.
    const enter = (element,transform,duration,delay=0,opacity=.35) => {
      element.animate([
        {transform,opacity},
        {transform:'none',opacity:1}
      ],{duration,delay,easing:'cubic-bezier(.2,.75,.25,1)',fill:'backwards'})
    }
    enter(greetingCard,'translateY(12px) scale(.985)',480,0,.85)
    enter(greetingCard.querySelector('h1'),'translateY(14px)',420)
    enter(greetingCard.querySelector('p'),'translateY(10px)',410,45)
    enter(greetingCard.querySelector('form'),'translateY(9px)',400,90,.6)
    enter(greetingCard.querySelector('.reel'),'translateX(8%) rotate(3deg)',560,35)
  }
  const controls = greetingCard.querySelector('.reel-dots')
  const dots = [...controls.querySelectorAll('button')]
  let index = 0, timer, visible = false
  function selectProduct(target){
    index = target
    slides.forEach((slide,i)=>{
      const position = (i-index+slides.length)%slides.length
      slide.className = ['showing','next','previous'][position]
      dots[i].setAttribute('aria-pressed',String(i===index))
    })
    cycle()
  }
  function cycle(){
    clearTimeout(timer)
    if (!visible || document.hidden || calmMotion.matches) return
    timer = setTimeout(()=>{
      let target = (index+1)%slides.length
      while (target!==index && !slides[target].naturalWidth) target = (target+1)%slides.length
      selectProduct(target)
    },4200)
  }
  dots.forEach((dot,i)=>dot.addEventListener('click',()=>selectProduct(i)))
  controls.hidden = false
  // Start once the card is actually on screen, not at a one-pixel intersection.
  const revealCard = new IntersectionObserver(entries=>{
    const entry = entries[entries.length-1]
    visible = entry.isIntersecting && entry.intersectionRatio >= .12
    if (visible) openGreeting()
    cycle()
  },{threshold:[0,.12]})
  revealCard.observe(greetingCard)
  window.addEventListener('pageshow',cycle)
  document.addEventListener('visibilitychange',cycle)
  calmMotion.addEventListener('change',cycle)
}
const main = document.querySelector('main')
const searchPanel = document.querySelector('#inline-search')
const searchLink = document.querySelector('[data-section=search]')
const find = document.querySelector('#find')
const results = searchPanel.querySelector('.search-items')
const marketHeader = document.querySelector('header')
function setupFilters(form) {
  const tools = form.querySelector('.search-tools')
  const children = Array.from(tools.querySelector('template').content.querySelectorAll('option'))
  const {category,subcategory} = form.elements
  const selected = children.find(option=>option.value === tools.dataset.selected)
  if (selected) category.value = selected.dataset.parent
  function refresh() {
    const items = children.filter(option=>option.dataset.parent === category.value)
    subcategory.replaceChildren(new Option('All subcategories',''),...items.map(option=>option.cloneNode(true)))
    subcategory.hidden = !items.length
  }
  refresh()
  if (selected) subcategory.value = selected.value
  category.addEventListener('change',refresh)
}
for (const form of [find,document.querySelector('.catalog-search')]) {
  if (!form) continue
  if (form !== find) setupFilters(form)
  form.addEventListener('formdata',({formData})=>{
    if (formData.get('subcategory')) formData.set('category',formData.get('subcategory'))
    formData.delete('subcategory')
  })
}
let searchRequest, delay, previousY, previousFocus

async function readPage(url, options) {
  const response = await fetch(url, {cache:'no-store', ...options})
  if (response.redirected && new URL(response.url).pathname === '/accounts/login/') {
    location.assign(response.url)
  }
  if (!response.ok) throw new Error('Request failed')
  return new DOMParser().parseFromString(await response.text(), 'text/html')
}
async function search(page = '1', preview = false) {
  clearTimeout(delay)
  searchRequest?.abort()
  const request = searchRequest = new AbortController()
  const params = new URLSearchParams(new FormData(find))
  params.set('page',page)
  if (preview) params.set('preview','1')
  if (!preview && params.get('q')) loadingDots(results)
  results.setAttribute('aria-busy','true')
  try {
    const doc = await readPage(find.action+'?'+params, {signal:request.signal})
    if (request.signal.aborted) return
    const content = doc.querySelector('[data-results]')
    if (!content) throw new Error()
    if (!find.elements.category) {
      find.querySelector('.search-tools').replaceWith(doc.querySelector('.catalog-search .search-tools'))
      setupFilters(find)
    }
    results.replaceChildren(content)
    watchContent(content)
  } catch (error) {
    if (!request.signal.aborted) results.textContent = 'Search is unavailable. Please try again.'
  } finally {
    if (!request.signal.aborted) results.removeAttribute('aria-busy')
  }
}
function openSearch(value = '') {
  if (!searchPanel.hidden) return find.elements.q.focus()
  previousY = scrollY
  previousFocus = document.activeElement
  showAccount(false)
  hideMenu()
  main.hidden = true
  marketHeader.hidden = true
  searchPanel.hidden = false
  active?.removeAttribute('aria-current')
  searchLink.setAttribute('aria-current','page')
  find.reset()
  find.querySelector('.search-tools').replaceChildren()
  find.elements.q.value = value
  window.scrollTo(0,0)
  find.elements.q.focus()
  loadingDots(results)
  search()
}
function closeSearch() {
  clearTimeout(delay)
  searchRequest?.abort()
  searchPanel.hidden = true
  marketHeader.hidden = false
  main.hidden = false
  searchLink.removeAttribute('aria-current')
  active?.setAttribute('aria-current','page')
  previousFocus?.focus({preventScroll:true})
  window.scrollTo(0,previousY)
}
searchLink.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey) return
  event.preventDefault()
  openSearch()
})
document.querySelector('.hero input')?.addEventListener('click', event => openSearch(event.target.value))
document.querySelector('.hero form')?.addEventListener('submit', event => {
  event.preventDefault()
  openSearch(event.target.elements.q.value)
})
find.elements.q.addEventListener('input', () => {
  clearTimeout(delay)
  searchRequest?.abort()
  delay = setTimeout(()=>search('1',true),300)
})
find.addEventListener('submit', event => {event.preventDefault(); search()})
searchPanel.addEventListener('change', event => {if (event.target.matches('select')) search()})
searchPanel.querySelector('[data-close-search]').addEventListener('click', closeSearch)
results.addEventListener('click', event => {
  const link = event.target.closest('.pages a')
  if (!link) return
  event.preventDefault()
  search(new URL(link.href).searchParams.get('page'))
  window.scrollTo(0,0)
})

// Keep the current page and scroll position while browsing order history.
const orderSheet = document.querySelector('#order-sheet')
const ordersLink = document.querySelector('[data-section="orders"]')
const orderBody = orderSheet.querySelector('.order-body')
let orderRequest, orderClose
async function loadOrders() {
  orderRequest?.abort()
  const request = orderRequest = new AbortController()
  loadingDots(orderBody)
  orderBody.setAttribute('aria-busy','true')
  try {
    const doc = await readPage(ordersLink.href, {signal:request.signal})
    const rows = doc.querySelector('[data-order-list]')
    if (!rows) throw Error()
    if (request.signal.aborted) return
    orderBody.replaceChildren(rows)
    watchContent(rows)
    orderBody.scrollTop = 0
  } catch {
    if (request.signal.aborted) return
    const note = document.createElement('p')
    note.className = 'empty'
    note.textContent = 'Couldn’t load your orders.'
    const retry = document.createElement('button')
    retry.textContent = 'Try again'
    retry.onclick = loadOrders
    note.append(retry)
    orderBody.replaceChildren(note)
  } finally {
    if (request === orderRequest) orderBody.removeAttribute('aria-busy')
  }
}
function closeOrders() {
  orderRequest?.abort()
  orderSheet.classList.remove('visible')
  clearTimeout(orderClose)
  orderClose = setTimeout(()=>orderSheet.close(),matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 208)
}
orderSheet.querySelector('button').onclick = closeOrders
orderSheet.oncancel = event=>{event.preventDefault();closeOrders()}
orderSheet.onclick = event=>{
  if (event.target !== orderSheet) return
  const r = orderSheet.getBoundingClientRect()
  if (event.clientX<r.left || event.clientX>r.right || event.clientY<r.top || event.clientY>r.bottom) closeOrders()
}
document.addEventListener('click', event=>{
  const link = event.target.closest('a[href]')
  if (!link || link.href !== ordersLink.href || link.target || event.defaultPrevented ||
      event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  showAccount(false)
  showUpdates(false)
  showSell(false)
  clearTimeout(orderClose)
  const bounds = link.getBoundingClientRect()
  orderSheet.style.setProperty('--from-x', (bounds.left+bounds.width/2-innerWidth/2)*.14+'px')
  orderSheet.style.setProperty('--from-y', (bounds.top+bounds.height/2-innerHeight/2)*.14+'px')
  loadOrders()
  orderSheet.showModal()
  orderSheet.getBoundingClientRect()
  orderSheet.classList.add('visible')
})
window.addEventListener('pageshow',event=>{
  if (event.persisted && orderSheet.open) loadOrders()
})

const bag = document.querySelector('#bag')
const cart = document.querySelector('[data-section=cart]')
const body = bag.querySelector('.bag-content')
const closeCart = bag.querySelector('[data-close-cart]')
let busy = false, closing
function dismissBag() {
  bag.classList.remove('visible')
  clearTimeout(closing)
  closing = setTimeout(() => bag.close(), matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 256)
}
closeCart.addEventListener('click', dismissBag)
bag.addEventListener('cancel', event => {event.preventDefault(); dismissBag()})
bag.addEventListener('click', event => {
  const bounds = bag.getBoundingClientRect()
  if (event.target === bag && (event.clientX < bounds.left || event.clientX > bounds.right ||
      event.clientY < bounds.top || event.clientY > bounds.bottom)) dismissBag()
})
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !bag.open && !searchPanel.hidden && !event.defaultPrevented) closeSearch()
})
async function refreshBag(form) {
  if (busy) return
  busy = true
  clearTimeout(closing)
  const inline = form?.closest('main .basket')
  if (!inline && !bag.open) {
    loadingDots(body)
    bag.querySelector('.bag-head span').textContent = ''
    bag.showModal()
    bag.getBoundingClientRect()
    bag.classList.add('visible')
  }
  const oldScroll = body.querySelector('.bag-list')?.scrollTop || 0
  const target = inline || body
  target.setAttribute('aria-busy','true')
  try {
    const options = form ? {method:'POST',body:new FormData(form)} : {}
    const doc = await readPage(form?.action || cart.href, options)
    const basket = doc.querySelector('.basket')
    if (!basket) {
      const message = doc.querySelector('.message')?.textContent
      throw new Error(message || 'Could not load the cart. Please try again.')
    }
    const count = Number(basket.dataset.count)
    const text = count + (count === 1 ? ' item' : ' items')
    cart.querySelector('b').textContent = count
    cart.querySelector('b').hidden = !count
    cart.setAttribute('aria-label','Cart, '+text)
    bag.querySelector('.bag-head span').textContent = text
    const fullCart = main.querySelector('.basket')
    if (fullCart) fullCart.replaceWith(basket.cloneNode(true))
    if (!inline) {
      body.replaceChildren(basket)
      basket.querySelector('.bag-list').scrollTop = oldScroll
      if (!form || form.matches('[data-add-cart]')) watchContent(basket)
    }
    const message = doc.querySelector('.message:not(.success)')
    if (message) {
      if (inline) {
        document.querySelector('#feedback').classList.remove('success')
        document.querySelector('#feedback').textContent = message.textContent
      }
      else basket.querySelector('.bag-list').prepend(message)
    }
  } catch (error) {
    if (inline) {
      document.querySelector('#feedback').classList.remove('success')
      document.querySelector('#feedback').textContent = error.message
    }
    else {
      body.textContent = error.message+' '
      const link = document.createElement('a')
      link.href = cart.href
      link.textContent = 'View full cart'
      body.append(link)
    }
  } finally {
    busy = false
    target.removeAttribute('aria-busy')
  }
}
cart.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey) return
  event.preventDefault()
  showAccount(false)
  refreshBag()
})
document.addEventListener('submit', event => {
  if (!event.target.matches('[data-add-cart],[data-change]')) return
  event.preventDefault()
  refreshBag(event.target)
})
document.addEventListener('click', event => {
  const button = event.target.closest('[data-step]')
  if (!button || busy) return
  const field = button.form.elements.quantity
  field.value = field.valueAsNumber + Number(button.dataset.step)
  button.form.requestSubmit()
})
document.addEventListener('change', event => {
  if (event.target.matches('.quantity input')) event.target.form.requestSubmit()
})
const deals = document.querySelector('#budget .finds')
if (deals && deals.children.length>1) {
  const sort = document.querySelector('#sort-deals')
  const prev = document.querySelector('#prev-deal')
  const next = document.querySelector('#next-deal')
  let descending=false, timer, visible=false
  function move(direction){
    const end=deals.scrollWidth-deals.clientWidth
    const step=deals.children[1].offsetLeft-deals.children[0].offsetLeft
    let left=deals.scrollLeft+direction*step
    if(direction>0 && deals.scrollLeft>=end-1) left=0
    if(direction<0 && deals.scrollLeft<=1) left=end
    deals.scrollTo({left,behavior:calmMotion.matches?'instant':'smooth'})
  }
  function schedule(){
    clearTimeout(timer)
    const fits=deals.scrollWidth<=deals.clientWidth+1
    prev.hidden=next.hidden=fits
    if(!fits && visible && !document.hidden && !calmMotion.matches && !deals.matches(':focus-within,:hover')){
      timer=setTimeout(()=>{move(1);schedule()},5000)
    }
  }
  sort.onclick=()=>{
    descending=!descending
    deals.replaceChildren(...Array.from(deals.children).reverse())
    deals.scrollLeft=0
    sort.textContent=descending?'Highest first':'Lowest first'
    sort.setAttribute('aria-label',descending?'Sort by lowest price first':'Sort by highest price first')
    schedule()
  }
  prev.onclick=()=>{move(-1);schedule()}
  next.onclick=()=>{move(1);schedule()}
  new ResizeObserver(schedule).observe(deals)
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;schedule()}).observe(deals)
  for(const event of ['pointerenter','pointerleave','focusin','focusout','scrollend'])
    deals.addEventListener(event,()=>requestAnimationFrame(schedule))
  document.addEventListener('visibilitychange',schedule)
  calmMotion.addEventListener('change',schedule)
}
const rail = document.querySelector('#arrivals .finds')
if (rail && rail.children.length > 1) {
  const cards = [...rail.children]
  const count = cards.length
  let current = count > 2 ? 1 : 0
  let timer, startX, visible = false, paused = calmMotion.matches, descending = false
  function layout(direction = 0) {
    cards.forEach((card,i)=>{
      const offset = (i-current+count)%count
      const slot = offset===0 ? 0 : offset===1 ? 1 : offset===count-1 ? -1 : null
      const previous = card.dataset.slot
      card.inert = slot===null
      card.dataset.slot = slot===null ? 'off' : slot
      // Wrapped cards enter from the outside instead of crossing the centre.
      if (count>2 && direction && slot===direction && previous!==String(slot) && !calmMotion.matches && card.animate) {
        card.animate([{opacity:0,transform:'translateX('+direction*128+'%) scale(.82)'},
          {opacity:.55,transform:'translateX('+direction*98+'%) scale(.89)'}],
          {duration:580,easing:'cubic-bezier(.25,.7,.25,1)'})
      }
    })
  }
  function scheduleArrivals(){
    clearTimeout(timer)
    if (visible && !paused && !document.hidden && startX==null && !rail.matches(':focus-within')) {
      timer=setTimeout(()=>move(1),4000)
    }
  }
  function move(direction){
    current=(current+direction+count)%count
    layout(direction)
    scheduleArrivals()
  }
  rail.addEventListener('keydown',event=>{
    if (!['ArrowLeft','ArrowRight'].includes(event.key)) return
    event.preventDefault()
    move(event.key==='ArrowRight'?1:-1)
    cards[current].querySelector('a').focus({preventScroll:true})
  })
  rail.addEventListener('touchstart',e=>{
    startX=e.touches.length===1?e.touches[0].clientX:null
    scheduleArrivals()
  },{passive:true})
  rail.addEventListener('touchend',e=>{
    const dx=startX==null?0:e.changedTouches[0].clientX-startX
    startX=null
    if(Math.abs(dx)>36) move(dx<0?1:-1)
    else scheduleArrivals()
  },{passive:true})
  rail.addEventListener('touchcancel',()=>{startX=null;scheduleArrivals()})
  rail.addEventListener('focusin',scheduleArrivals)
  rail.addEventListener('focusout',()=>requestAnimationFrame(scheduleArrivals))
  calmMotion.addEventListener('change',()=>{paused=calmMotion.matches;scheduleArrivals()})
  document.addEventListener('visibilitychange',scheduleArrivals)
  layout()
  rail.classList.add('rotating')
  requestAnimationFrame(()=>requestAnimationFrame(()=>rail.classList.add('deals-ready')))
  new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting && entry.intersectionRatio>=.15
    scheduleArrivals()
  },{threshold:[0,.15]}).observe(rail)
}
const shops = document.querySelectorAll('.featured-shop')
if (shops.length > 1) {
  const stage = document.querySelector('.shop-stage')
  const dots = stage.querySelectorAll('.shop-dots button')
  const play = document.querySelector('#play-shops')
  let index = 0, timer, visible = false
  let paused = matchMedia('(prefers-reduced-motion: reduce)').matches
  function schedule() {
    clearTimeout(timer)
    play.textContent = paused ? '▶' : 'Ⅱ'
    play.setAttribute('aria-label',paused ? 'Play slideshow' : 'Pause slideshow')
    if (!paused && visible && !document.hidden && !stage.matches(':hover,:focus-within')) {
      timer = setTimeout(()=>slide(index+1),6000)
    }
  }
  function slide(next) {
    shops[index].hidden = true
    dots[index].setAttribute('aria-current','false')
    index = (next + shops.length) % shops.length
    shops[index].hidden = false
    dots[index].setAttribute('aria-current','true')
    schedule()
  }
  play.onclick = ()=>{paused = !paused; schedule()}
  document.querySelector('#previous-shop').onclick = ()=>slide(index-1)
  document.querySelector('#next-shop').onclick = ()=>slide(index+1)
  dots.forEach((dot,i)=>dot.onclick=()=>slide(i))
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting; schedule()}).observe(stage)
  for (const event of ['pointerenter','pointerleave','focusin','focusout']) {
    stage.addEventListener(event,()=>requestAnimationFrame(schedule))
  }
  document.addEventListener('visibilitychange',schedule)
  schedule()
}
function loadingDots(container) {
  const dots = document.createElement('div')
  dots.setAttribute('role','status')
  dots.setAttribute('aria-label','Loading')
  for (let i=0;i<3;i++) dots.append(document.createElement('i'))
  dots.className = 'loading-dots'
  dots.hidden = false
  container.replaceChildren(dots)
}
