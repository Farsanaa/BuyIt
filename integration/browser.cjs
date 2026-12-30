const {chromium} = require('../trial1/node_modules/playwright')
;(async()=>{
 const browser = await chromium.launch({channel:'chrome'})
 try {
  const page = await browser.newPage({reducedMotion:'reduce'})
  page.setDefaultTimeout(6000)
  page.on('pageerror',e=>console.error(e.message))
  await page.goto('http://127.0.0.1:8000/')
  await page.waitForSelector('#finds button',{state:'attached'})
  await page.click('#account')
  await page.waitForURL('**/accounts/login/')
  await page.locator('input[name=user_id]').waitFor()
  await page.click('a[href="/accounts/register/"]')
  await page.locator('[name=full_name]').waitFor()
  console.log('Explore > Sign in > BuyIt login > Sign Up verified')
 } finally {await browser.close()}
})()
