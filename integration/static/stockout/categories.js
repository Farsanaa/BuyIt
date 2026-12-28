const taxonomy = document.querySelector('.taxonomy')
function toggleForm(id, show) {
  const form = document.getElementById(id)
  const trigger = taxonomy.querySelector('[aria-expanded][data-toggle="'+id+'"]')
  form.hidden = !show
  trigger.setAttribute('aria-expanded',String(show))
  if (show) form.elements.namedItem('name').focus()
  else trigger.focus()
}
taxonomy.addEventListener('click', event => {
  const id = event.target.dataset.toggle
  if (!id) return
  const show = document.getElementById(id).hidden
  taxonomy.querySelectorAll('form:not([hidden])').forEach(form=>toggleForm(form.id,false))
  if (show) toggleForm(id,true)
})
taxonomy.addEventListener('keydown', event => {
  if (event.key === 'Escape' && event.target.form) toggleForm(event.target.form.id,false)
})
document.getElementById('category-search').addEventListener('input', event => {
  const term = event.target.value.trim().toLowerCase()
  const rows = [...taxonomy.querySelectorAll('section')]
  for (const row of rows) {
    row.hidden = ![...row.querySelectorAll('a')].some(a=>a.textContent.toLowerCase().includes(term))
  }
  document.getElementById('no-category').hidden = !term || rows.some(row=>!row.hidden)
})
