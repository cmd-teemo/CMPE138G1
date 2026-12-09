const $ = id => document.getElementById(id);
let config, loadedProduct;
let pending = false;
let estimatedQuery = null, currentResult = null, comparisonBaseline = null;
let statusTimer;
const bytes = n => n == null ? '—' : n < 1024 ? `${n} B` : n < 1048576 ? `${(n/1024).toFixed(2)} KiB` : `${(n/1048576).toFixed(2)} MiB`;
function status(message, error=false, busy=false) {
  clearTimeout(statusTimer);
  $('status').textContent=message;
  $('status').className=error?'error':busy?'busy':'';
  if (!error && !busy) statusTimer=setTimeout(()=>$('status').classList.add('hidden'),7000);
}
$('status').onclick=()=>{if(!pending)$('status').classList.add('hidden');};
async function api(path, data={}) {
  const response=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':config.csrf},body:JSON.stringify(data)});
  const body=await response.json();
  if(!response.ok) throw new Error(body.error || 'Request failed');
  return body;
}
async function task(message, action) {
  if(pending) return;
  pending=true;
  const controls=Array.from(document.querySelectorAll('button,input,select,textarea'));
  const states=controls.map(control=>control.disabled);
  controls.forEach(control=>control.disabled=true);
  status(message,false,true);
  try {await action(); status('Complete. Results are ready.');}
  catch(e){status(e.message,true);}
  finally {pending=false;controls.forEach((control,index)=>control.disabled=states[index]);syncQueryControls();window.syncAgentControls?.();}
}
function table(rows) {
  const container=document.createElement('div');container.className='table-scroll';
  if(!rows.length){const p=document.createElement('p');p.className='empty';p.textContent='Query completed. No rows matched these inputs.';container.append(p);return container;}
  const t=document.createElement('table'), head=document.createElement('thead'),tr=document.createElement('tr');
  const keys=Object.keys(rows[0]);
  keys.forEach(k=>{const th=document.createElement('th');th.textContent=k;tr.append(th);});head.append(tr);t.append(head);
  const tbody=document.createElement('tbody');
  rows.forEach(r=>{const line=document.createElement('tr');keys.forEach(k=>{const td=document.createElement('td');td.textContent=r[k]===null?'NULL':typeof r[k]==='object'?JSON.stringify(r[k]):String(r[k]);td.title=td.textContent;line.append(td);});tbody.append(line);});
  t.append(tbody);container.append(t);return container;
}
function output(id, result) {
  const node=$(id);node.classList.remove('hidden');node.replaceChildren();
  const p=document.createElement('p');p.textContent=result.message || 'Change committed successfully.';node.append(p);
  if(result.rows)node.append(table(result.rows));
  if(result.checks)node.append(table(result.checks.rows));
  if(result.orphans)node.append(table(result.orphans.rows));
  const details=document.createElement('details'),sum=document.createElement('summary'),pre=document.createElement('pre');
  sum.textContent='Job metadata';pre.textContent=JSON.stringify(result,null,2);details.append(sum,pre);node.append(details);
}
document.querySelectorAll('.nav').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('hidden',p.id!==b.dataset.panel));
  document.querySelectorAll('.nav').forEach(n=>n.classList.toggle('active',n===b));
  history.replaceState(null,'','#'+b.dataset.panel);
});
function queryData(){return {id:$('query-id').value,design:$('design').value,parameters:{customer_id:$('customer').value,product_id:$('product').value,category:$('category').value,budget:$('budget').value}};}
function querySignature(){return JSON.stringify(queryData());}
function syncQueryControls(){
  $('run-query').disabled=pending || estimatedQuery!==querySignature();
  $('keep-before').disabled=pending || !currentResult || currentResult.signature!==querySignature();
}
function showComparison(){
  $('comparison').classList.toggle('hidden',!comparisonBaseline);
  if(!comparisonBaseline)return;
  const matching=comparisonBaseline.signature===querySignature();
  $('comparison-note').textContent=`Saved ${comparisonBaseline.title} at ${comparisonBaseline.time}. ${comparisonBaseline.totalRows.toLocaleString()} rows${comparisonBaseline.truncated?' (first 1,000 shown)':''}. `+(matching?'Make a change, then estimate and run again to compare.':'Return to the same query, design and inputs to compare.');
  $('comparison-before').replaceChildren(table(comparisonBaseline.rows));
  const latest=matching && currentResult && currentResult.signature===comparisonBaseline.signature;
  $('comparison-latest').classList.toggle('hidden',!latest);
  $('comparison-after').replaceChildren();
  if(latest)$('comparison-after').append(table(currentResult.rows));
}
function showEstimate(r){$('estimate-value').textContent=bytes(r.estimate_bytes);$('estimate-bytes').textContent=`${r.estimate_bytes.toLocaleString()} bytes estimated`;$('sql').textContent=r.sql;}
function clearQuery(){estimatedQuery=null;currentResult=null;['estimate-value','actual-value','elapsed-value'].forEach(id=>$(id).textContent='—');$('estimate-bytes').textContent='Dry-run bytes processed';$('billed-value').textContent='Billed bytes shown after a run';$('cache-value').textContent='Query cache disabled';$('row-count').textContent='READY';$('result-title').textContent='Estimate, then run to update results.';$('query-results').replaceChildren();$('query-results').className='empty';$('query-results').textContent='Estimate this query, then run to see current results.';$('job-link').replaceChildren();$('sql').textContent='Estimate or run to view SQL.';$('plan').textContent='';syncQueryControls();showComparison();}
$('query-form').querySelectorAll('input,select').forEach(el=>{
  el.addEventListener('change',clearQuery);
  el.addEventListener('input',clearQuery);
});
$('estimate').onclick=()=>{
  if(!$('query-form').reportValidity())return;
  clearQuery();
  task('Requesting a live scan estimate…',async()=>{const data=queryData();showEstimate(await api('estimate',data));estimatedQuery=JSON.stringify(data);});
};
$('query-form').onsubmit=e=>{e.preventDefault();
  if(estimatedQuery!==querySignature()){status('Estimate this query first, read the scan, then run.',true);return;}
  task('Running the workload with cache disabled…',async()=>{
  const r=await api('query',queryData());showEstimate(r);
  $('actual-value').textContent=bytes(r.bytes_processed);$('billed-value').textContent=`${r.bytes_billed.toLocaleString()} billed bytes`;
  $('elapsed-value').textContent=`${r.elapsed_ms.toLocaleString()} ms`;$('cache-value').textContent=`Cache hit: ${r.cache_hit}`;
  $('result-title').textContent=$('query-id').selectedOptions[0].textContent;
  $('row-count').textContent=`${r.total_rows.toLocaleString()} ROWS${r.truncated?' · PREVIEW':''}`;
  $('query-results').className='';$('query-results').replaceChildren(table(r.rows));
  currentResult={signature:querySignature(),rows:r.rows,totalRows:r.total_rows,truncated:r.truncated,title:$('result-title').textContent,time:new Date().toLocaleTimeString()};showComparison();
  $('plan').textContent=JSON.stringify(r.query_plan,null,2);
  const link=document.createElement('a');link.href=r.console_url;link.target='_blank';link.rel='noopener';link.textContent='Open BigQuery job & Execution graph ↗';$('job-link').replaceChildren(link);
});};
$('keep-before').onclick=()=>{comparisonBaseline=currentResult;currentResult=null;showComparison();syncQueryControls();};
$('clear-comparison').onclick=()=>{comparisonBaseline=null;showComparison();};
$('load-product-form').onsubmit=e=>{e.preventDefault();loadedProduct=null;$('edit-form').classList.add('hidden');task('Loading current product values…',async()=>{
  const r=await api('product',{product_id:$('edit-id').value});loadedProduct=r.rows[0];
  $('edit-name').value=loadedProduct.product_name??'';$('edit-price').value=loadedProduct.price==null?'':Number(loadedProduct.price).toFixed(2);$('edit-description').value=loadedProduct.description??'';$('edit-form').classList.remove('hidden');
});};
$('edit-id').oninput=()=>{loadedProduct=null;$('edit-form').classList.add('hidden');};
$('edit-form').onsubmit=e=>{e.preventDefault();if(!loadedProduct)return;task('Checking for concurrent changes and saving this edit…',async()=>{
  const r=await api('product/update',{product_id:loadedProduct.product_id,new_price:$('edit-price').value,new_name:$('edit-name').value,new_description:$('edit-description').value,expected_price:loadedProduct.price,expected_name:loadedProduct.product_name,expected_description:loadedProduct.description});
  output('change-result',r);loadedProduct=null;$('edit-form').classList.add('hidden');clearQuery();
});};
$('delete-form').onsubmit=e=>{e.preventDefault();task('Deleting order items and the order in one transaction…',async()=>{const r=await api('order/delete',{order_id:$('delete-id').value,confirmation:$('delete-confirm').value});output('change-result',{...r,message:'Order and items deleted. Refresh summaries before using the tuned recommendations.'});$('delete-confirm').value='';clearQuery();});};
$('load-tables').onclick=()=>task('Reading live table counts and logical sizes…',async()=>{const r=await api('tables');$('tables').replaceChildren(table(r.tables));});
$('refresh').onclick=()=>task('Rebuilding both summary tables. This can take a minute…',async()=>{clearQuery();output('maintenance-result',await api('refresh'));});
$('reset-form').onsubmit=e=>{e.preventDefault();task('Restoring the source snapshot, rebuilding summaries, and checking integrity…',async()=>{clearQuery();loadedProduct=null;$('edit-form').classList.add('hidden');const r=await api('reset',{confirmation:$('reset-confirm').value});output('maintenance-result',r);$('reset-confirm').value='';if(!r.checks_passed)throw new Error('Integrity checks failed. Inspect the reset results.');});};
fetch('/api/config').then(r=>r.json()).then(c=>{config=c;$('project-label').textContent=c.project?`${c.project} · US`:'Project not configured';$('setup').classList.toggle('hidden',!!c.project);$('fixture-banner').classList.toggle('hidden',!c.fixture);$('reset-target').textContent=`${c.project||'YOUR_PROJECT_ID'}.cmpe138_project`;c.queries.forEach(q=>{const option=document.createElement('option');option.value=q.id;option.textContent=`${q.id} · ${q.title}`;$('query-id').append(option);});$('query-id').value='Q05';window.syncAgentControls?.();}).catch(e=>status(e.message,true));
