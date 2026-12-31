(() => {
  const dialog = document.getElementById('decision')
  const keep = dialog.querySelector('[data-keep]')
  const accept = dialog.querySelector('[data-accept]')
  let pending = false
  window.stockoutConfirm = async ({confirm, note, keep:back, accept:action, icon}) => {
    if (pending) return false
    pending = true
    dialog.querySelector('h2').textContent = confirm
    dialog.querySelector('p').textContent = note || 'This action cannot be undone.'
    keep.textContent = back || 'Go back'
    accept.textContent = action || 'Confirm'
    dialog.dataset.icon = icon || 'delete'
    dialog.returnValue = ''
    try {
      return await new Promise(resolve => {
        dialog.addEventListener('close', () => resolve(dialog.returnValue === 'yes'), {once:true})
        dialog.showModal()
      })
    } finally { pending = false }
  }
  keep.onclick = () => dialog.close('no')
  accept.onclick = () => dialog.close('yes')
  dialog.onclick = event => {
    if (event.target !== dialog) return
    const r = dialog.getBoundingClientRect()
    if (event.clientX < r.left || event.clientX > r.right ||
        event.clientY < r.top || event.clientY > r.bottom) dialog.close('no')
  }
  // Replay only the approved submission, preserving validation, CSRF and the submitter.
  const approved = new WeakSet()
  document.addEventListener('submit', async event => {
    const form = event.target
    if (!form.matches('form[data-confirm]') || approved.has(form) || event.defaultPrevented) return
    event.preventDefault()
    event.stopImmediatePropagation()
    const button = event.submitter
    if (!await window.stockoutConfirm(form.dataset) || !form.isConnected) return
    approved.add(form)
    try { form.requestSubmit(button || undefined) }
    finally { approved.delete(form) }
  }, true)
  function dismissible(node) {
    if (!node.textContent.trim() || node.querySelector('button')) return
    const dismiss = document.createElement('button')
    dismiss.type = 'button'
    dismiss.setAttribute('aria-label','Dismiss notification')
    dismiss.textContent = '×'
    const clear = () => {
      if (!dismiss.isConnected) return
      if (node.id === 'feedback') node.replaceChildren()
      else node.remove()
    }
    dismiss.onclick = clear
    node.append(dismiss)
    if (node.matches('.success,.info,.profile-saved')) {
      const timer = setTimeout(clear, 6000)
      for (const name of ['focusin','pointerenter']) node.addEventListener(name,()=>clearTimeout(timer),{once:true})
    }
  }
  document.querySelectorAll('.notice-stack .message').forEach(dismissible)
  const feedback = document.getElementById('feedback')
  new MutationObserver(()=>dismissible(feedback)).observe(feedback,{childList:true})
})()
