document.addEventListener('DOMContentLoaded', () => {
  for (const course of document.querySelectorAll('select[data-courses],.academic-grid select[name=course]')) {
    const form = course.form
    const catalog = JSON.parse(course.dataset.courses || document.getElementById('course-catalog').textContent)
    const {department,level} = form.elements
    function refresh() {
      const value = course.value
      const choices = catalog[department.value]?.[level.value] || []
      const empty = new Option(choices.length ? 'Select' : 'Choose department and level','')
      empty.disabled = empty.hidden = true
      course.replaceChildren(empty)
      for (const name of choices) {
        const option = new Option(name,name)
        const label = document.createElement('span')
        label.textContent = name
        option.replaceChildren(label)
        course.add(option)
      }
      course.value = choices.includes(value) ? value : ''
      course.disabled = !choices.length
    }
    department.addEventListener('change',refresh)
    level.addEventListener('change',refresh)
    window.addEventListener('pageshow',refresh)
    refresh()
  }
})
