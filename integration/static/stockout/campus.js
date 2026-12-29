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
      feedback.textContent = saved ? 'Saved for this session.' : 'Removed from saved items.'
      for (const other of document.querySelectorAll('.save')) {
        if (other.dataset.save === button.dataset.save) other.setAttribute('aria-pressed', String(saved))
      }
      if (!saved && new URLSearchParams(location.search).get('group') === 'Saved') {
        document.querySelector('main .save[data-save="'+button.dataset.save+'"]')?.closest('article')?.remove()
        if (searchPanel.hidden) location.reload()
      }
    } catch {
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
  tab.addEventListener('click', event => {
    if (event.detail && opened !== tab && matchMedia('(hover:none)').matches) {
      event.preventDefault()
      showMenu(tab)
    }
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
  if (!account.contains(event.target) && !profile.contains(event.target)) showAccount(false)
  if (opened && !opened.parentElement.contains(event.target)) hideMenu()
}
document.addEventListener('pointerdown', dismiss)
document.addEventListener('focusin', dismiss)
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return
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
for (const form of document.querySelectorAll('[data-confirm]')) {
  form.addEventListener('submit', event => {
    if (!confirm(form.dataset.confirm)) event.preventDefault()
  })
}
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
const main = document.querySelector('main')
const searchPanel = document.querySelector('#inline-search')
const searchLink = document.querySelector('[data-section=search]')
const find = document.querySelector('#find')
const results = searchPanel.querySelector('.search-items')
const category = find.elements.category
let searchRequest, delay, previousY, previousFocus

async function readPage(url, options) {
  const response = await fetch(url, {cache:'no-store', ...options})
  if (response.redirected && new URL(response.url).pathname === '/accounts/login/') {
    location.assign(response.url)
  }
  if (!response.ok) throw new Error('Request failed')
  return new DOMParser().parseFromString(await response.text(), 'text/html')
}
async function search(page = '1') {
  clearTimeout(delay)
  searchRequest?.abort()
  const request = searchRequest = new AbortController()
  const params = new URLSearchParams(new FormData(find))
  params.set('page',page)
  results.setAttribute('aria-busy','true')
  try {
    const doc = await readPage(find.action+'?'+params, {signal:request.signal})
    if (request.signal.aborted) return
    const content = doc.querySelector('[data-results]')
    if (!content) throw new Error()
    const options = doc.querySelector('.filters select[name=category]')
    category.replaceChildren(...Array.from(options.children, option => option.cloneNode(true)))
    category.value = options.value
    results.replaceChildren(content)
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
  searchPanel.hidden = false
  active?.removeAttribute('aria-current')
  searchLink.setAttribute('aria-current','page')
  find.reset()
  category.value = ''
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
document.querySelector('.hero form')?.addEventListener('submit', event => {
  event.preventDefault()
  openSearch(event.target.elements.q.value)
})
find.elements.q.addEventListener('input', () => {
  clearTimeout(delay)
  searchRequest?.abort()
  delay = setTimeout(search,200)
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
document.querySelector('nav [data-section=home]').addEventListener('click', event => {
  if (!searchPanel.hidden && main.querySelector('.hero')) {
    event.preventDefault()
    closeSearch()
  }
})

const bag = document.querySelector('#bag')
const cart = document.querySelector('[data-section=cart]')
const body = bag.querySelector('.bag-content')
const closeCart = bag.querySelector('[data-close-cart]')
let busy = false, closing
function dismissBag() {
  bag.classList.remove('visible')
  clearTimeout(closing)
  closing = setTimeout(() => bag.close(), matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 320)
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
    }
    const message = doc.querySelector('.message:not(.success)')
    if (message) {
      if (inline) document.querySelector('#feedback').textContent = message.textContent
      else basket.querySelector('.bag-list').prepend(message)
    }
  } catch (error) {
    if (inline) document.querySelector('#feedback').textContent = error.message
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
const priceSort = document.querySelector('#sort-deals')
priceSort?.addEventListener('click', () => {
  const grid = document.querySelector('#budget .grid')
  grid.replaceChildren(...Array.from(grid.children).reverse())
  const descending = priceSort.textContent.includes('↑')
  priceSort.textContent = descending ? 'Price ↓' : 'Price ↑'
  priceSort.setAttribute('aria-label', descending ? 'Sort by lowest price first' : 'Sort by highest price first')
})
const shops = document.querySelectorAll('.featured-shop')
let shopIndex = 0
document.querySelector('#next-shop')?.addEventListener('click', () => {
  shops[shopIndex].hidden = true
  shopIndex = (shopIndex + 1) % shops.length
  shops[shopIndex].hidden = false
})
function loadingDots(container) {
  const dots = loader.cloneNode(true)
  dots.removeAttribute('id')
  dots.className = 'loading-dots'
  dots.hidden = false
  container.replaceChildren(dots)
}
window.addEventListener('click', event => {
  const link = event.target.closest('a[href]')
  if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey ||
      event.shiftKey || event.altKey || link.target || link.hasAttribute('download') ||
      link.origin !== location.origin || (link.hash && link.pathname === location.pathname && link.search === location.search)) return
  startLoading()
})
window.addEventListener('submit', event => {
  if (!event.defaultPrevented) startLoading()
})

if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window) {
  document.documentElement.classList.add('js-anim')
  const curtainSelectors = '.hero h1,.hero p,.shop-setup h1,.shop-intro,.shop-heading h1,.banner h1,.narrow h1,main>h1,.heading h1,.heading h2,.detail h1'
  const popSelectors = '.grid article,.featured-shop,.pickup,.panel,.narrow,.banner,.shop-preview,.shop-empty,.site-footer-inner>div'
  const targets = []
  for (const el of document.querySelectorAll(curtainSelectors)) {
    if (el.closest('#inline-search,#bag')) continue
    el.dataset.reveal = 'curtain'
    targets.push(el)
  }
  for (const el of document.querySelectorAll(popSelectors)) {
    if (el.closest('#inline-search,#bag')) continue
    if (!el.dataset.reveal) el.dataset.reveal = 'pop'
    if (el.matches('.grid article,.site-footer-inner>div')) {
      const siblingIndex = Array.from(el.parentElement.children).indexOf(el)
      el.style.setProperty('--d', Math.min(siblingIndex, 7) * 55 + 'ms')
    }
    targets.push(el)
  }
  const revealObserver = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue
      entry.target.classList.add('is-visible')
      revealObserver.unobserve(entry.target)
    }
  }, {rootMargin: '0px 0px -16px 0px', threshold: 0.04})
  requestAnimationFrame(() => {
    for (const el of targets) revealObserver.observe(el)
  })
}
