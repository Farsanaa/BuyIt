const picker = document.getElementById('product-categories')
const choices = JSON.parse(document.getElementById('category-options').textContent)
const more = document.getElementById('more-categories')
function updatePair(row, selected='') {
  const [root, child] = row.querySelectorAll('select')
  const items = choices[root.value] || []
  child.replaceChildren(new Option('Select subcategory (optional)', ''))
  for (const [id, name] of items) child.add(new Option(name, id))
  child.value = selected
  child.parentElement.hidden = !items.length
}
function updateRemove() {
  const buttons = picker.querySelectorAll('.category-pair button')
  buttons.forEach(button=>button.hidden = buttons.length === 1)
}
for (const row of picker.querySelectorAll('.category-pair')) {
  updatePair(row,row.querySelector('[name=subcategory]').dataset.chosen)
}
updateRemove()
picker.addEventListener('change', event=>{
  if (event.target.name === 'main_category') updatePair(event.target.closest('.category-pair'))
})
picker.addEventListener('click', event=>{
  if (event.target === more) {
    const row = picker.querySelector('.category-pair').cloneNode(true)
    const root = row.querySelector('select')
    root.value = ''
    updatePair(row)
    more.before(row)
    root.focus()
  } else if (event.target.matches('.category-pair button')) {
    event.target.closest('.category-pair').remove()
  }
  updateRemove()
})
