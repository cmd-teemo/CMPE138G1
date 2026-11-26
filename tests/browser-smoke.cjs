// Optional UI smoke check: requires Playwright, but the application itself does not.
// Mock responses below are UI fixtures, never report measurements.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
(async () => {
  const screenshots=process.env.CMPE138_SCREENSHOTS || fs.mkdtempSync(path.join(os.tmpdir(),'cmpe138-ui-'));
  fs.mkdirSync(screenshots,{recursive:true});
  const browser = await chromium.launch({headless:true,channel:process.env.CMPE138_BROWSER || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1050}});
    const errors=[];page.on('pageerror',error=>errors.push(error.message));
    const base='http://127.0.0.1:8000';
    const raw=await page.request.get(base+'/api/config');const config=await raw.json();
    assert.equal(raw.status(),200);
    assert.equal(config.project,null,'Run the server without --project for UI smoke checks; no live cloud operations should run');
    const forbidden=await page.request.post(base+'/api/reset',{data:{confirmation:'RESET anything'}});
    assert.equal(forbidden.status(),403);
    const wrongOrigin=await page.request.post(base+'/api/refresh',{headers:{'X-CSRF-Token':config.csrf,'Origin':'https://untrusted.invalid'},data:{}});
    assert.equal(wrongOrigin.status(),403);
    const wrongHost=await page.request.get(base+'/api/config',{headers:{Host:'untrusted.invalid'}});
    assert.equal(wrongHost.status(),403);
    await page.goto(base);
    await page.getByRole('heading',{name:'From orders to insight.'}).waitFor();
    await page.screenshot({path:path.join(screenshots,'desktop.png'),fullPage:true});
    await page.getByRole('button',{name:'Estimate scan',exact:true}).click();
    await page.getByRole('status').filter({hasText:'Restart with python3'}).waitFor();
    await page.route('**/api/**',async route=>{
      const url=new URL(route.request().url());
      if(url.pathname==='/api/config')return route.fulfill({json:{...config,project:'browser-test-project'}});
      const data=route.request().postDataJSON();
      const sample={estimate_bytes:69084712,bytes_processed:69084712,bytes_billed:69206016,elapsed_ms:492,
        cache_hit:false,sql:'SELECT /* UI fixture */ 1;',query_plan:[],total_rows:1,truncated:false,
        rows:[{product_id:102,product_name:'Test product <script>',orders_purchased_together:123}],
        console_url:'https://console.cloud.google.com/bigquery'};
      if(url.pathname==='/api/estimate')return route.fulfill({json:{estimate_bytes:sample.estimate_bytes,sql:sample.sql}});
      if(url.pathname==='/api/query')return route.fulfill({json:sample});
      if(url.pathname==='/api/product')return route.fulfill({json:{rows:[{product_id:102,product_name:'Demo product',price:12.5,description:'Description'}]}});
      if(url.pathname==='/api/product/update')return route.fulfill({status:409,json:{error:'Product changed since loading; reload and review'}});
      if(url.pathname==='/api/order/delete'){
        assert.equal(data.confirmation,'DELETE 722351');return route.fulfill({json:{rows:[{deleted_order_id:722351}]}});
      }
      if(url.pathname==='/api/tables')return route.fulfill({json:{tables:[{table:'products',rows:'205',logical_bytes:'12345'}]}});
      if(url.pathname==='/api/refresh')return route.fulfill({json:{message:'Both summaries rebuilt',jobs:[]}});
      if(url.pathname==='/api/reset')return route.fulfill({json:{message:'Reset finished',checks_passed:true,checks:{rows:[]},orphans:{rows:[]}}});
      throw new Error('Unexpected API request '+url.pathname);
    });
    await page.reload();
    await page.getByRole('button',{name:'Estimate scan',exact:true}).click();
    await page.locator('#estimate-value').filter({hasText:'65.88 MiB'}).waitFor();
    await page.getByRole('button',{name:'Run workload query'}).click();
    await page.getByRole('cell',{name:'Test product <script>',exact:true}).waitFor();
    assert.equal(await page.locator('#elapsed-value').textContent(),'492 ms');
    await page.locator('#design').selectOption('after');
    assert.equal(await page.locator('#actual-value').textContent(),'—');
    await page.getByRole('button',{name:'Manage data'}).click();
    await page.getByRole('button',{name:'Load current product'}).click();
    await page.locator('#edit-name').waitFor({state:'visible'});
    await page.locator('#edit-price').fill('15.00');
    await page.getByRole('button',{name:'Save product changes'}).click();
    await page.getByRole('status').filter({hasText:'Product changed since loading'}).waitFor();
    await page.locator('#delete-confirm').fill('DELETE 722351');
    await page.getByRole('button',{name:'Delete order and its items'}).click();
    await page.locator('#change-result > p').filter({hasText:'Order and items deleted.'}).waitFor();
    await page.getByRole('button',{name:'Schema & reset'}).click();
    await page.getByRole('button',{name:'Inspect live tables'}).click();
    await page.getByRole('cell',{name:'205',exact:true}).waitFor();
    await page.getByRole('button',{name:'Refresh both summaries'}).click();
    await page.getByText('Both summaries rebuilt',{exact:true}).waitFor();
    await page.getByText('Seed / reset copied data',{exact:true}).click();
    await page.locator('#reset-confirm').fill('RESET browser-test-project');
    await page.getByRole('button',{name:'Reset and check dataset'}).click();
    await page.getByText('Reset finished',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Explore workload'}).click();
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:path.join(screenshots,'mobile.png'),fullPage:true});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth),false);
    assert.deepEqual(errors,[]);
    console.log('Browser smoke checks passed: setup, CSRF/origin/host guards, estimates/results, stale edits, deletion, tables, refresh/reset, responsive layout. BigQuery responses mocked.');
    console.log('Screenshots:',screenshots);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
