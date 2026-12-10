/* MCP chat and data views. All model/database text is rendered as text, never HTML. */
(() => {
  const turns = [];
  let active = null, lastChartWidth = 0;
  const money = value => new Intl.NumberFormat('en-US', {style:'currency',currency:'USD'}).format(value);
  const finite = value => typeof value === 'number' && Number.isFinite(value);
  const metrics = {price:'Price ($)', average_rating:'Average rating (0–5)', orders_purchased_together:'Shared orders'};
  const byId = id => turns.find(t => t.id === id);
  const node = (tag, cls, text) => {const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n;};
  const payload = turn => turn?.payload;
  const metricKeys = turn => Object.keys(metrics).filter(key => turn?.payload?.rows.some(r => finite(r[key])));
  const scatterRows = turn => (turn?.payload?.rows || []).filter(r => finite(r.price) && finite(r.average_rating));
  function sync() {
    $('agent-send').disabled = pending || !config?.project || !$('agent-question').value.trim();
    $('agent-clear').disabled = pending;
    $('agent-check-connections').disabled = pending || !config?.project;
    document.querySelectorAll('.prompt-chip,.view-agent-turn').forEach(b => b.disabled=pending);
    const current=payload(active), numeric=metricKeys(active);
    $('agent-chart-type').disabled = pending || !numeric.length;
    $('agent-chart-metric').disabled = pending || !numeric.length || active?.chartType==='scatter';
    $('agent-export-chart').disabled = pending || !$('agent-chart').querySelector('svg');
    $('agent-export-csv').disabled = pending || !current?.rows?.length;
    $('agent-export-json').disabled = pending || !active?.result;
  }
  window.syncAgentControls = sync;

  function pipeline(turn) {
    const index={connecting:0,thinking:1,selected:2,results:3,complete:4,clarification:4,error:0}[turn?.stage] ?? -1;
    Array.from($('agent-pipeline').children).forEach((li,i) => {
      li.className=i<index?'done':i===index?'current':'';
      if(turn?.stage==='error')li.className='';
      if(turn?.stage==='clarification' && i===2)li.className='skipped';
    });
  }
  function selectTurn(turn) {
    active=turn;
    $('agent-state').textContent = turn ? ({connecting:'CONNECTING',thinking:'THINKING',selected:'QUERYING',results:'WRITING ANSWER',complete:'COMPLETE',clarification:'NO QUERY',error:'ERROR'}[turn.stage] || 'READY') : 'READY';
    $('agent-state').classList.toggle('agent-error',turn?.stage==='error');
    pipeline(turn);
    $('agent-tool-name').textContent=turn?.tool?.name || (turn?.result?'No tool selected':'Waiting for tool selection');
    $('agent-tool-args').classList.toggle('hidden',!turn?.tool);
    $('agent-tool-args').textContent=turn?.tool ? JSON.stringify(turn.tool.arguments || turn.tool.args || {},null,2) : '';
    $('agent-context').textContent=turn?.result?`${turn.result.context_turns || 0} previous exchanges used`:'Fixed team SQL · parameters bound by the server';
    $('agent-turn-label').textContent=turn ? `Question ${turn.id}: ${turn.question}` : 'Tool selection and parameters appear here before the query finishes.';
    const data=turn?.payload;
    $('agent-empty-evidence').classList.toggle('hidden',!!data);
    ['agent-metrics','agent-data','agent-visuals'].forEach(id => $(id).classList.toggle('hidden',!data));
    if(!data){
      $('agent-chart').replaceChildren();
      $('agent-empty-evidence').querySelector('p').textContent=turn?.stage==='error'?'The request failed. Check the message in chat and try again.':turn?.result?'The assistant did not run a database query for this message. Include the required category, budget, or product ID.':'Your answer, selected tool, query results and charts will stay connected. Only returned rows are visualized.';
      sync();return;
    }
    $('agent-processed').textContent=bytes(data.bytes_processed);
    $('agent-estimate').textContent=`Estimated ${bytes(data.estimate_bytes)} · cache hit: ${data.cache_hit}`;
    $('agent-query-time').textContent=`${data.elapsed_ms.toLocaleString()} ms`;
    $('agent-billed').textContent=`${data.bytes_billed.toLocaleString()} billed bytes`;
    $('agent-total-time').textContent=turn.result?`${(turn.result.elapsed_ms/1000).toFixed(2)} s`:turn.stage==='error'?'Stopped':'In progress';
    $('agent-grounding').textContent=turn.result?.grounding_check?.passes?'Recommended IDs verified against rows':turn.result?.status==='invalid_grounding'?'Answer failed the ID check':turn.stage==='error'?'Answer unavailable; query rows retained':'Waiting for the answer';
    $('agent-row-count').textContent=`Showing ${data.rows.length} of ${data.total_rows.toLocaleString()} query rows${data.truncated?' · preview limited to 5':''}. Charts use only these returned rows.`;
    $('agent-job-link').href=`https://console.cloud.google.com/bigquery?project=${encodeURIComponent(data.project)}&j=bq:${encodeURIComponent(data.location)}:${encodeURIComponent(data.job_id)}&page=queryresults`;
    $('agent-job-link').textContent=`Open ${data.query_id} BigQuery job ↗`;
    const grid=table(data.rows);
    grid.querySelectorAll('tbody tr').forEach((tr,i) => {
      const td=node('td'), b=node('button','inspect-product','Inspect');b.type='button';b.setAttribute('aria-label',`Inspect product ${data.rows[i].product_id}`);
      b.onclick=()=>inspect(data.rows[i].product_id);td.append(b);tr.prepend(td);
    });
    if(data.rows.length)grid.querySelector('thead tr').prepend(node('th','','Product'));
    $('agent-result-table').replaceChildren(grid);
    $('agent-transcript').textContent=turn.result?JSON.stringify(turn.result,null,2):'The complete MCP transcript appears when the answer is ready.';
    const available=metricKeys(turn);
    turn.metric=available.includes(turn.metric)?turn.metric:available[0];
    const options=available.map(key=>{const o=node('option','',metrics[key]);o.value=key;return o;});
    $('agent-chart-metric').replaceChildren(...options);$('agent-chart-metric').value=turn.metric || '';
    $('agent-chart-type').querySelector('[value="scatter"]').disabled=!scatterRows(turn).length;
    if(turn.chartType==='scatter' && !scatterRows(turn).length)turn.chartType='bar';
    $('agent-chart-type').value=turn.chartType;
    const summary=$('agent-row-summary');summary.replaceChildren();
    const prices=data.rows.map(r=>r.price).filter(finite), ratings=data.rows.map(r=>r.average_rating).filter(finite);
    [[String(data.rows.length),'Products shown'],[prices.length?`${money(Math.min(...prices))}–${money(Math.max(...prices))}`:'—','Price range · shown rows'],[ratings.length?(ratings.reduce((a,b)=>a+b,0)/ratings.length).toFixed(2):'—','Mean rating · shown rows']].forEach(([value,label])=>{const box=node('div');box.append(node('strong','',value),node('span','',label));summary.append(box);});
    renderChart();renderProduct();sync();
  }
  function inspect(id) {if(!active)return;active.selected=id;renderProduct();renderChart();}
  function renderProduct() {
    const row=active?.payload?.rows.find(r=>r.product_id===active.selected);
    const target=$('agent-product-detail');target.replaceChildren();
    if(!row){target.append(node('p','hint','Select a bar, point, or table row to inspect a product.'));return;}
    target.append(node('span','step',`SELECTED PRODUCT · ${row.product_id}`),node('h3','',row.product_name || `Product ${row.product_id}`));
    const dl=node('dl');Object.entries(row).filter(([k])=>!['product_id','product_name','description'].includes(k)).forEach(([k,v])=>{dl.append(node('dt','',k.replaceAll('_',' ')),node('dd','',v==null?'Not supplied':k==='price'?money(v):typeof v==='object'?JSON.stringify(v):String(v)));});target.append(dl);
    if(row.description)target.append(node('p','product-description',row.description));
    document.querySelectorAll('#agent-result-table .inspect-product').forEach(b=>b.setAttribute('aria-pressed',String(b.getAttribute('aria-label')===`Inspect product ${row.product_id}`)));
  }
  const NS='http://www.w3.org/2000/svg';
  function svgNode(tag,attrs={},text) {const n=document.createElementNS(NS,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));if(text!=null)n.textContent=text;return n;}
  function svgText(svg,x,y,text,attrs={}) {svg.append(svgNode('text',{x,y,fill:'#52635a','font-size':12,...attrs},text));}
  function mark(svg,attrs,rows,label) {
    const selected=rows.some(r=>r.product_id===active.selected), g=svgNode('g',{tabindex:0,role:'button','aria-label':label,'aria-pressed':selected,class:'chart-mark'+(selected?' is-selected':'')});
    g.append(svgNode('title',{},label));
    const shape=svgNode(attrs.shape || 'rect',{...attrs,fill:selected?'#174f49':'#73a98b',stroke:selected?'#173d33':'#256954','stroke-width':selected?3:1});shape.removeAttribute('shape');g.append(shape);
    const choose=()=>{const index=rows.findIndex(r=>r.product_id===active.selected);inspect(rows[(index+1)%rows.length].product_id);};
    g.addEventListener('click',choose);g.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();choose();}});svg.append(g);return g;
  }
  function niceMax(value) {if(value<=0)return 1;const unit=10**Math.floor(Math.log10(value));return Math.ceil(value/unit)*unit;}
  function renderChart() {
    const container=$('agent-chart');container.replaceChildren();
    if(!active?.payload)return;
    const w=Math.max(280,Math.floor(container.clientWidth || 640)-32), scatter=active.chartType==='scatter', key=active.metric;
    const rows=scatter?scatterRows(active):active.payload.rows.filter(r=>finite(r[key]));
    if(!rows.length){container.append(node('p','empty','No numeric values are available to chart.'));$('agent-chart-note').textContent='The query rows are still available below.';sync();return;}
    const h=scatter?320:rows.length*58+52;
    const svg=svgNode('svg',{viewBox:`0 0 ${w} ${h}`,width:'100%',role:'group','aria-label':scatter?'Price versus average rating of returned products':`${metrics[key]} comparison of returned products`,'font-family':'system-ui, sans-serif'});
    svg.append(svgNode('title',{},scatter?'Price versus average rating':metrics[key]));svg.append(svgNode('rect',{x:0,y:0,width:w,height:h,fill:'#fff'}));
    if(!scatter){
      const max=key==='average_rating'?5:niceMax(Math.max(...rows.map(r=>r[key]))*1.1), left=8, width=w-28, bottom=h-34;
      for(let i=0;i<=4;i++){const x=left+width*i/4;svg.append(svgNode('line',{x1:x,y1:8,x2:x,y2:bottom,stroke:'#e6ece4'}));svgText(svg,x,h-12,key==='price'?money(max*i/4):Number((max*i/4).toFixed(2)).toLocaleString(),{'text-anchor':i===0?'start':i===4?'end':'middle','font-size':10});}
      rows.forEach((r,i)=>{const y=26+i*58,label=r.product_name || `Product ${r.product_id}`,maxChars=Math.max(16,Math.floor((w-105)/6.5));
        const g=mark(svg,{x:left,y:y+9,width:Math.max(0,width*r[key]/max),height:18,rx:4},[r],`${label}, product ${r.product_id}: ${key==='price'?money(r[key]):r[key]}`);
        g.append(svgNode('text',{x:left,y,fill:'#203c36','font-size':12},label.length>maxChars?label.slice(0,maxChars-1)+'…':label));
        svgText(svg,w-12,y,key==='price'?money(r[key]):r[key].toLocaleString(),{'text-anchor':'end',fill:'#174f49','font-size':12});
      });
      $('agent-chart-note').textContent=`${rows.length} of ${active.payload.rows.length} returned rows have ${metrics[key].toLowerCase()} values. Order follows the query ranking. Select a bar to inspect its product.`;
    } else {
      const left=44,right=w-20,top=36,bottom=264,max=niceMax(Math.max(...rows.map(r=>r.price))*1.1);
      for(let i=0;i<=5;i++){const y=bottom-(bottom-top)*i/5;svg.append(svgNode('line',{x1:left,y1:y,x2:right,y2:y,stroke:'#e6ece4'}));svgText(svg,left-12,y+4,String(i),{'text-anchor':'end'});}
      for(let i=0;i<=4;i++){const x=left+(right-left)*i/4;svgText(svg,x,bottom+22,money(max*i/4),{'text-anchor':i===0?'start':i===4?'end':'middle','font-size':10});}
      svgText(svg,left,12,'Rating (0–5)',{'font-size':10});svgText(svg,(left+right)/2,h-10,'Price ($)',{'text-anchor':'middle'});
      const groups=new Map();rows.forEach(r=>{const k=`${r.price}|${r.average_rating}`;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r);});
      [...groups.values()].sort((a,b)=>Number(a.some(r=>r.product_id===active.selected))-Number(b.some(r=>r.product_id===active.selected))).forEach(group=>{
        const r=group[0],x=left+(right-left)*r.price/max,y=bottom-(bottom-top)*r.average_rating/5;
        const g=mark(svg,{shape:'circle',cx:x,cy:y,r:7+Math.log2(group.length)*2},group,`${group.map(v=>v.product_name).join('; ')}: ${money(r.price)}, rating ${r.average_rating}. Select to inspect${group.length>1?' or cycle products':''}.`);
        if(group.length>1)g.append(svgNode('text',{x,y:y+3.5,fill:group.some(v=>v.product_id===active.selected)?'#fff':'#173d33','font-size':10,'font-weight':700,'text-anchor':'middle'},String(group.length)));
      });
      $('agent-chart-note').textContent=`${rows.length} returned products have both price and rating. A numbered point groups identical values; select again to cycle those products. Hover or inspect for names. Ratings are not model confidence.`;
    }
    container.append(svg);sync();
  }

  function addTurn(question) {
    $('agent-welcome')?.remove();$('agent-chat-log').querySelector('.empty')?.remove();
    const user=node('div','chat-message user-message');user.append(node('span','message-label','YOU'),node('p','',question));
    const assistant=node('div','chat-message assistant-message'), answer=node('p','chat-answer','Connecting to the MCP server…'), view=node('button','secondary view-agent-turn','View query & chart');
    assistant.append(node('span','message-label','CYMBAL ASSISTANT'),answer);view.type='button';view.classList.add('hidden');assistant.append(view);
    const turn={id:turns.length+1,question,stage:'connecting',tool:null,payload:null,result:null,answerNode:answer,viewButton:view,chartType:'bar'};
    view.onclick=()=>selectTurn(turn);turns.push(turn);$('agent-chat-log').append(user,assistant);
    $('agent-chat-log').scrollTop=$('agent-chat-log').scrollHeight;selectTurn(turn);return turn;
  }
  function applyEvent(turn,event,data) {
    if(event==='connected'){turn.stage='thinking';turn.answerNode.textContent='MCP connected. Gemini is choosing a tool…';}
    else if(event==='tool_selected'){turn.stage='selected';turn.tool=data;turn.answerNode.textContent=`Selected ${data.name}. Running the fixed query in BigQuery…`;}
    else if(event==='tool_result'){turn.stage='results';turn.payload=data;turn.answerNode.textContent=`BigQuery returned ${data.rows.length} preview rows. Preparing the answer…`;}
    else if(event==='complete'){
      turn.result=data;turn.tool=turn.tool || data.selected_tool;turn.payload=turn.payload || data.tool_result?.structuredContent;
      turn.stage=data.status==='complete'?'complete':data.status==='no_tool_selected'?'clarification':'error';
      turn.answerNode.textContent=typeof data.answer==='string'?data.answer:data.answer?.answer || 'The agent could not produce an answer. Please try again.';
      turn.viewButton.classList.remove('hidden');turn.viewButton.disabled=false;
    } else if(event==='error')throw new Error(data.error || 'The agent request failed');
    if(active===turn)selectTurn(turn);
    $('agent-chat-log').scrollTop=$('agent-chat-log').scrollHeight;
  }
  async function ask(question) {
    const history=turns.filter(t=>t.result && ['complete','no_tool_selected'].includes(t.result.status)).slice(-4).map(t=>({question:t.question,answer:(typeof t.result.answer==='string'?t.result.answer:t.result.answer.answer).slice(0,2000)}));
    while(history.reduce((n,t)=>n+t.question.length+t.answer.length,question.length)>11000)history.shift();
    const turn=addTurn(question);
    try {
      const response=await fetch('/api/agent',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':config.csrf},body:JSON.stringify({question,history})});
      if(!response.ok){const error=await response.json();throw new Error(error.error || 'Agent request failed');}
      if(!response.body || !response.headers.get('Content-Type')?.includes('application/x-ndjson'))throw new Error('Expected an agent response stream; restart the app and refresh.');
      const reader=response.body.getReader(),decoder=new TextDecoder();let buffer='';
      while(true){const {value,done}=await reader.read();buffer+=decoder.decode(value || new Uint8Array(),{stream:!done});let split;
        while((split=buffer.indexOf('\n'))>=0){const line=buffer.slice(0,split);buffer=buffer.slice(split+1);if(line.trim()){const e=JSON.parse(line);applyEvent(turn,e.event,e.data);}}
        if(done)break;
      }
      if(!turn.result)throw new Error('The connection ended before an answer arrived. Inspect the tool results before retrying.');
      if(turn.stage==='error')throw new Error(turn.answerNode.textContent);
      $('agent-question').value='';
    } catch(error){turn.stage='error';turn.answerNode.textContent=error.message;if(active===turn)selectTurn(turn);throw error;}
  }
  $('agent-form').onsubmit=event=>{event.preventDefault();const question=$('agent-question').value.trim();if(!question || pending)return;task('Asking the MCP agent…',()=>ask(question));};
  $('agent-question').addEventListener('input',sync);
  $('agent-question').addEventListener('keydown',event=>{if(event.key==='Enter' && !event.shiftKey && !event.isComposing){event.preventDefault();if(!$('agent-send').disabled)$('agent-form').requestSubmit();}});
  document.querySelectorAll('.prompt-chip').forEach(b=>b.onclick=()=>{if(pending)return;$('agent-question').value=b.dataset.question;sync();$('agent-question').focus();});
  $('agent-clear').onclick=()=>{if(pending)return;turns.length=0;active=null;$('agent-chat-log').replaceChildren(node('p','empty','A fresh conversation. Ask a question to begin.'));$('agent-question').value='';selectTurn(null);$('agent-question').focus();};
  $('agent-check-connections').onclick=()=>task('Checking ADC, BigQuery and Vertex AI…',async()=>{
    const target=$('agent-connections');target.classList.remove('hidden');target.replaceChildren(node('p','hint','Checking the configured Cloud project…'));
    const result=await api('connections');target.replaceChildren(node('span','step',`CLOUD CONNECTIONS · ${result.project}`));
    result.checks.forEach(check=>{const box=node('div','connection-check'+(check.ok?' connection-ok':' connection-error'));box.append(node('strong','',`${check.ok?'✓':'!'} ${check.service}`),node('p','',check.detail));target.append(box);});
    target.append(node('p','hint',`Reference: ${result.baseline_reference} · ${result.authentication}`));
    if(!result.ok)throw new Error('A Cloud connection check failed. See the connection details above.');
  });
  $('agent-chart-type').onchange=()=>{if(!active)return;active.chartType=$('agent-chart-type').value;renderChart();sync();};
  $('agent-chart-metric').onchange=()=>{if(!active)return;active.metric=$('agent-chart-metric').value;renderChart();};
  function download(contents,type,name){const url=URL.createObjectURL(new Blob([contents],{type})),a=node('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  $('agent-export-json').onclick=()=>{if(active?.result)download(JSON.stringify(active.result,null,2),'application/json',`cymbal-agent-${active.id}.json`);};
  $('agent-export-csv').onclick=()=>{const rows=active?.payload?.rows;if(!rows?.length)return;const keys=Object.keys(rows[0]);const cell=value=>{let text=value==null?'':typeof value==='object'?JSON.stringify(value):String(value);if(/^[\s]*[=+@-]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';};download([keys,...rows.map(r=>keys.map(k=>r[k]))].map(row=>row.map(cell).join(',')).join('\r\n'),'text/csv;charset=utf-8',`cymbal-results-${active.id}.csv`);};
  $('agent-export-chart').onclick=()=>{const svg=$('agent-chart').querySelector('svg');if(svg)download(new XMLSerializer().serializeToString(svg),'image/svg+xml',`cymbal-chart-${active.id}-${active.chartType}.svg`);};
  new ResizeObserver(entries=>{const width=Math.floor(entries[0].contentRect.width);if(width && width!==lastChartWidth){lastChartWidth=width;renderChart();}}).observe($('agent-chart'));
  if(location.hash==='#agent')document.querySelector('[data-panel="agent"]').click();
  selectTurn(null);sync();
})();
