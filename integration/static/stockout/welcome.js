(() => {
  const story = document.querySelector('.welcome')
  const stage = story.querySelector('.welcome-stage')
  const scenes = [...stage.querySelectorAll('.scene')]
  const greeting = document.querySelector('.welcome-sky')
  const header = document.querySelector('header')
  const panel = stage.querySelector('.welcome-panel')
  let greetingTimer
  let waitingForGreeting = Boolean(greeting)
  function reveal() {
    if(!greeting || (!waitingForGreeting && !greeting.isConnected)) return
    clearTimeout(greetingTimer)
    waitingForGreeting = false
    greeting.remove()
    schedule()
  }
  if (greeting) {
    // A cancelled animation must not leave the rest of the homepage paused.
    greetingTimer = setTimeout(reveal,3400)
    greeting.addEventListener('animationstart',event=>{
      if (event.animationName === 'welcome-clear') {
        waitingForGreeting = false
        schedule()
      }
    })
    greeting.addEventListener('animationend',event=>{
      if (event.animationName === 'welcome-clear') reveal()
    })
    greeting.addEventListener('click',reveal)
    document.addEventListener('keydown',reveal,{once:true})
  }
  const brand = header.querySelector('.brand')
  const slot = stage.querySelector('.logo-slot')
  const logo = slot.querySelector('svg')
  const title = scenes[0].querySelector('.intro-title')
  const finale = stage.querySelector('.finale')
  const line = finale.querySelector('h2')
  const phrase = line.textContent
  stage.style.setProperty('--letters',phrase.length)
  const accent = phrase.indexOf('favourite')
  line.setAttribute('aria-label',phrase)
  const word = document.createElement('b')
  word.className = 'accent-word'
  line.replaceChildren()
  Array.from(phrase).forEach((letter,i)=>{
    const span = document.createElement('span')
    span.textContent = letter
    span.style.setProperty('--i',i)
    if (i===accent) line.append(word)
    if (i>=accent && i<accent+'favourite'.length) {
      span.className = 'olive'
      word.append(span)
    } else line.append(span)
  })
  let entering = true
  function placeLogo(progress) {
    const t = smooth(progress/.97)
    // Switch between identical SVGs only once the moving one reaches the navbar.
    brand.classList.toggle('docked',t===1)
    logo.style.opacity = t===1 ? 0 : 1
    title.style.opacity = 1-smooth(t*5)
    if (progress>.04 && entering) {
      stage.classList.add('opened')
      for (const element of [title,logo,header]) {
        for(const animation of element.getAnimations()) {
          if(['curtain-lift','welcome-drop'].includes(animation.animationName)) animation.finish()
        }
      }
      entering = false
    }
    if (t<=0 || t===1) {
      logo.style.transform = ''
      return
    }
    // Measure the stationary slot so transforms never feed back into the next frame.
    const from = slot.getBoundingClientRect()
    const to = brand.querySelector('svg').getBoundingClientRect()
    // Finish travelling before handing off to the clickable navbar logo.
    const scale = mix(1,to.width/from.width,t)
    const x = (to.left-from.left)*t
    const y = (to.top-from.top)*t
    logo.style.transform = 'translate3d('+x+'px,'+y+'px,0) scale('+scale+')'
  }
  const shortcut = story.querySelector('.shop-now')
  const hero = document.querySelector('#marketplace')
  const simple = matchMedia('(prefers-reduced-motion: reduce), (max-height:540px)')
  const mobile = matchMedia('(max-width:700px)')
  const clamp = x => Math.max(0, Math.min(1, x))
  const smooth = x => clamp(x)**2 * (3 - 2*clamp(x))
  const mix = (a,b,t) => a + (b-a)*t
  let pending = false
  let progress, lastFrame, opening
  let needsOpening = !location.hash
  // Ease toward the scroll position without springing past the scene range.
  function follow(requested, now) {
    const gap = now-(lastFrame ?? now)
    lastFrame = now
    if (progress==null || gap>280) {
      progress = requested
      return progress
    }
    const dt = Math.min(40,Math.max(0,gap))
    const step = 1-Math.exp(-dt/90)
    progress += (requested-progress)*step
    progress = Math.min(2.2,Math.max(0,progress))
    if (Math.abs(progress-requested)<.0008) progress = requested
    else schedule()
    return progress
  }
  // Use elapsed time so a slow frame never holds the square at its seed size.
  // Only this small loop writes the opening clip. Scroll owns it afterwards.
  function finishOpening() {
    if (!opening) return
    cancelAnimationFrame(opening.frame)
    clearTimeout(opening.timer)
    panel.style.clipPath = opening.target
    opening = null
  }
  function clipPanel(w,h,top,gap,bottom,radius,footRadius,scrolled) {
    const target = 'inset('+top+'px '+gap+'px '+bottom+'px round '+radius+'px '+radius+'px '+footRadius+'px '+footRadius+'px)'
    if (scrolled) {
      needsOpening = false
      finishOpening()
    }
    if (needsOpening && (waitingForGreeting || document.hidden)) return
    panel.classList.add('panel-ready')
    if (!opening && needsOpening) {
      needsOpening = false
      const duration = 1280
      const start = performance.now()
      function expand(now) {
        const t = 1 - (1-clamp((now-start)/duration))**4
        if (t >= 1) return finishOpening()
        const {width,height,inset,side,base} = opening
        const x = mix(width/2,side,t)
        const y = mix(height/2,inset,t)
        const lower = mix(height/2,base,t)
        panel.style.clipPath = 'inset('+y+'px '+x+'px '+lower+'px round '+mix(24,12,t)+'px)'
        opening.frame = requestAnimationFrame(expand)
      }
      opening = {timer:setTimeout(finishOpening,duration+100)}
      Object.assign(opening,{target,width:w,height:h,inset:top,side:gap,base:bottom})
      expand(start)
    } else if (opening) {
      Object.assign(opening,{target,width:w,height:h,inset:top,side:gap,base:bottom})
    } else {
      panel.style.clipPath = target
    }
  }
  function paint(now = performance.now()) {
    pending = false
    if (!story.offsetWidth) return
    if (simple.matches) {
      needsOpening = false
      finishOpening()
      progress = undefined
      reveal()
      finale.classList.remove('typing')
      const pastIntro = scenes[0].getBoundingClientRect().bottom < innerHeight*.55
      header.style.setProperty('--compact',Number(pastIntro))
      header.style.removeProperty('--lift')
      placeLogo(pastIntro ? 1 : 0)
      panel.classList.add('panel-ready')
      panel.style.cssText = ''
      shortcut.style.cssText = ''
      shortcut.inert = false
      scenes.forEach(el=>{el.style.cssText=''; el.inert=false})
      scenes[1].classList.remove('lifted')
      return
    }
    const small = mobile.matches
    const h = stage.clientHeight, w = stage.clientWidth
    const y = -story.getBoundingClientRect().top
    if (y>4 || (waitingForGreeting && !greeting.isConnected)) reveal()
    const end = story.offsetHeight - h
    if (y>end+h && progress===2.2 && shortcut.inert) return
    // Give the wordmark a full screen of travel and hold the shop links before the wipe.
    const scroll = follow(clamp(y/Math.max(end,1))*2.2,now)
    const p = scroll<=1 ? scroll : 1+clamp(scroll-1.2)
    const phase = smooth(p)
    const wipe = smooth(p-1)
    header.style.setProperty('--lift',phase-wipe)
    header.style.setProperty('--compact',smooth((p-1)/.85))
    placeLogo(p)
    // Keep the navigation on white, then lower the top edge of the lime panel.
    const inset = header.getBoundingClientRect().height + parseFloat(getComputedStyle(header).marginTop) + 8*(1-phase)
    const gutter = Math.min(32, Math.max(12, w*.02))
    const top = mix(inset,h,wipe)
    const gap = mix(gutter*1.5,gutter,phase)
    const bottom = h*.10*(1-smooth(p/.96))
    const radius = mix(12,22,phase)
    const footRadius = radius*(1-phase)
    clipPanel(w,h,top,gap,bottom,radius,footRadius,y>4 || p>.01)
    const buttonY = mix(h*.66,h*(small ? .93 : .91),phase)
    shortcut.style.transform = 'translate3d('+w/2+'px,'+(buttonY-h)+'px,0) translate(-50%,50%)'
    // Start once at halfway, with a small buffer for reverse scrolling.
    if(wipe>=.5) finale.classList.add('typing')
    if(wipe<.44) finale.classList.remove('typing')
    const typing = finale.classList.contains('typing')
    shortcut.style.opacity = typing ? 1-smooth((y-end)/(h*.24)) : 1-smooth((wipe-.35)/.5)
    shortcut.inert = Number(shortcut.style.opacity)<.35
    scenes.forEach((scene,n)=>{
      if (n===0) {
        scene.inert = p>.4
        return
      }
      const opacity = n===1 ? smooth((p-.56)/.22)*(1-smooth((p-1.12)/.37)) : smooth((wipe-.44)/.06)
      scene.style.opacity = opacity
      scene.inert = opacity < .5
      if (n===1) {
        scene.style.clipPath = panel.style.clipPath
        if(p>=.55 && p<1.48) scene.classList.add('lifted')
        if(p<.48 || p>1.52) scene.classList.remove('lifted')
      }
    })
  }
  function schedule() {
    if (!pending) {pending=true; requestAnimationFrame(paint)}
  }

  window.addEventListener('scroll',schedule,{passive:true})
  window.addEventListener('resize',schedule)
  // A fresh document already runs the entrance. Only a restored document
  // needs a replay. Don't let late image loads restart the zoom.
  if (!location.hash) window.scrollTo({top:0,behavior:'instant'})
  window.addEventListener('pagehide',finishOpening)
  document.addEventListener('visibilitychange',()=>{
    if (document.hidden && opening) {
      finishOpening()
      needsOpening = true
    }
    if (!document.hidden) schedule()
  })
  window.addEventListener('pageshow',event=>{
    if (!location.hash && event.persisted) {
      reveal()
      window.scrollTo({top:0,behavior:'instant'})
      progress = lastFrame = undefined
      entering = needsOpening = true
      finishOpening()
      pending = false
      stage.classList.remove('opened')
      scenes[1].classList.remove('lifted')
      finale.classList.remove('typing')
      for (const element of [title,logo,header,shortcut]) {
        for (const animation of element.getAnimations()) {
          if (['curtain-lift','welcome-drop','opening-action'].includes(animation.animationName)) {
            animation.currentTime = 0
            animation.play()
          }
        }
      }
      paint()
    } else schedule()
  })
  simple.addEventListener('change',schedule)
  const observer = new ResizeObserver(schedule)
  observer.observe(hero)
  observer.observe(scenes[0].querySelector("h2"))
  story.querySelector('.shop-now').addEventListener('click',event=>{
    event.preventDefault()
    hero.focus({preventScroll:true})
    hero.scrollIntoView({behavior:simple.matches?'instant':'smooth'})
  })
  // The above-the-fold layout is ready. Product photos can load separately.
  if (typeof stopLoading === 'function') stopLoading()
  paint()
})()
