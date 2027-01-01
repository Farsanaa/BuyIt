(() => {
  const button = document.querySelector('#generate-listing')
  if (!button) return
  const form = button.form, fields = form.elements
  const status = document.querySelector('#draft-status')
  const work = form.id === 'publish-work'
  const photos = fields.namedItem(work ? 'photos' : 'images')
  let generated = false
  photos.addEventListener('change', () => {
    generated = false
    status.textContent = ''
    button.textContent = '✦ Generate with AI'
  })
  button.onclick = async () => {
    const file = photos.files[0]
    if (!file || file.size > 5242880) {
      status.textContent = 'Choose a product photo up to 5 MB first.'
      return
    }
    const body = new FormData()
    body.append('csrfmiddlewaretoken', fields.csrfmiddlewaretoken.value)
    body.append('image', file)
    if (work) body.append('purpose', 'work')
    body.append('refresh', generated ? '1' : '0')
    button.disabled = true
    button.setAttribute('aria-busy', 'true')
    button.textContent = '✦ Analysing…'
    status.textContent = ''
    try {
      const response = await fetch(button.dataset.url, {method:'POST', body, signal:AbortSignal.timeout(75000)})
      const data = await response.json()
      if (file !== photos.files[0]) return
      if (!response.ok) {
        status.textContent = data.error
        return
      }
      generated = true
      const [main, sub] = form.querySelectorAll('.category-pair select')
      const values = {name:data.name, description:data.description}
      if (!work) values.tags = data.tags.join(', ')
      const filled = Object.keys(values).some(k => fields.namedItem(k).value.trim()) || main?.value || sub?.value
      if (filled && !await stockoutConfirm({
        confirm:'Use AI suggestions?', note:work ? 'This will replace your work name and description.' : 'This will replace the name, description, tags and first category.',
        keep:'Keep mine', accept:'Use suggestions', icon:'spark'
      })) {
        status.textContent = 'Your details are unchanged.'
        return
      }
      if (file !== photos.files[0]) return
      for (const [key, value] of Object.entries(values)) fields.namedItem(key).value = value
      if (work) {
        status.textContent = 'Review and edit your draft before publishing.'
        return
      }
      main.value = data.root
      main.dispatchEvent(new Event('change', {bubbles:true}))
      if (data.root !== data.category) sub.value = data.category
      status.textContent = 'Review the suggested details before publishing. ' + data.price
    } catch {
      if (file !== photos.files[0]) return
      status.textContent = 'Could not analyse this photo. Try again or add the details manually.'
    } finally {
      button.disabled = false
      button.removeAttribute('aria-busy')
      button.textContent = generated ? '✦ Regenerate' : '✦ Generate with AI'
    }
  }
})()
