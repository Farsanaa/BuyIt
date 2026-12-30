const {chromium}=require('../trial1/node_modules/playwright')
const assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch({channel:'chrome'})
try{
for(const [width,height] of [[1366,768],[390,844],[320,568]]){
const page=await browser.newPage({viewport:{width,height},reducedMotion:width===320?'reduce':'no-preference'})
page.setDefaultTimeout(4500)
await page.addInitScript(()=>{
  window.addEventListener('pagereveal',e=>{window.motion=!!e.viewTransition})
})
await page.goto('http://127.0.0.1:8000/signin.html')
await page.locator('#visibility').click()
assert.equal(await page.locator('#password').getAttribute('type'),'text')
await page.locator('#visibility').click()
assert.equal(await page.locator('#password').getAttribute('type'),'password')
assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth))
const pillStyle=()=>page.locator('#submit').evaluate(el=>{
  const s=getComputedStyle(el)
  return [s.width,s.height,s.borderRadius,s.backgroundImage,s.boxShadow,el.querySelector('svg path').getAttribute('d')]
})
const loginStyle=await pillStyle()
const checkOrder=async()=>{
  const link=await page.locator('.signup').boundingBox()
  const button=await page.locator('#submit').boundingBox()
  assert(button.y>link.y+link.height)
}
await checkOrder()
await page.locator('#user_id').fill('sample-admin')
await page.waitForTimeout(250)
for (const id of ['#user_id','#password']) {
  assert(await page.locator(id).evaluate(el=>getComputedStyle(el).borderBottomWidth==='1px' && el.labels[0].getBoundingClientRect().bottom<=el.getBoundingClientRect().top))
}
await page.locator('#user_id').blur()
await page.waitForTimeout(250)
await page.screenshot({path:__dirname+'/login-'+width+'.png',fullPage:true})
await page.click('.switch a')
await page.waitForURL('**/accounts/register/')
await page.locator('#submit').waitFor()
await page.waitForTimeout(500)
assert.equal(await page.evaluate(()=>window.motion),width!==320)
assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth))
const category=page.getByRole('combobox',{name:'Category'})
await checkOrder()
assert(await category.evaluate(s=>{
  const style=getComputedStyle(s)
  return style.borderTopWidth==='0px' && style.borderBottomWidth==='1px' && style.backgroundColor==='rgba(0, 0, 0, 0)'
}))
assert.equal(await category.locator('option:not([hidden])').count(),3)
assert.deepEqual(loginStyle.slice(0,2),['100px','40px'])
const nextSize=await page.locator('#submit').boundingBox()
const field=await category.boundingBox()
assert.deepEqual([nextSize.width,nextSize.height],[46,46])
assert.equal(nextSize.x+nextSize.width/2,field.x+field.width/2)
assert.equal((await page.locator('#submit').innerText()).trim(),'')
await page.getByRole('button',{name:'Next'}).locator('svg').waitFor()
await page.screenshot({path:__dirname+'/signup-'+width+'.png',fullPage:true})
await category.click()
await page.getByRole('option',{name:'Teacher'}).waitFor()
await page.getByRole('option',{name:'Teacher'}).hover()
await page.waitForTimeout(350)
await page.screenshot({path:__dirname+'/category-'+width+'.png',fullPage:true})
await page.getByRole('option',{name:'Teacher'}).click()
assert.equal(await category.inputValue(),'teacher')
const arrow=page.locator('.next-arrow')
await arrow.click()
assert.equal(await arrow.evaluate(b=>b.classList.contains('advancing')),false)
await page.fill('[name=full_name]','Sample Name')
await page.fill('[name=contact]','sample@example.com')
let submissions=0
await page.route('**/accounts/register/',async route=>{
  submissions++
  await route.fulfill({status:204})
})
await arrow.hover()
await page.waitForTimeout(450)
assert.deepEqual(await arrow.evaluate(b=>[getComputedStyle(b).backgroundColor,getComputedStyle(b).color]),['rgb(19, 22, 16)','rgb(197, 255, 98)'])
await arrow.click()
if(width!==320){
  await page.waitForTimeout(75)
  const after=await arrow.boundingBox()
  assert(after.width>=nextSize.width)
  assert(Math.abs(after.x+after.width/2-nextSize.x-nextSize.width/2)<0.1)
}
await page.waitForTimeout(400)
assert.equal(submissions,1)
await page.click('.switch a')
await page.waitForURL('**/accounts/login/')
console.log(width,'passed')
}
}finally{await browser.close()}
})()





