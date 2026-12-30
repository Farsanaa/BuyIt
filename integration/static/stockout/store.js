(() => {
  const filters = document.querySelector('.maker-tools form')
  filters.onchange = () => filters.requestSubmit()
  const picker = document.querySelector('#choose-item')
  if (picker) document.querySelector('#contact-shop').onclick = e => {
    e.preventDefault()
    picker.showModal()
  }
})()
