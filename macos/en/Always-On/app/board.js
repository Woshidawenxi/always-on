function describeLocal(h){
 const en=document.documentElement.lang==='en', t=(zh,eng)=>en?eng:zh
 const x=h.local_inspection,g=h.gmail
 const lines=[
  t('本地心跳 · 桌面启动时及运行期间每 60 分钟检查一次。','Local heartbeat · At desktop startup and every 60 minutes while running.'),
  t('最近检查 · ','Last check · ')+(x.at?new Date(x.at).toLocaleString(en?'en':'zh-CN'):t('暂无记录','No record'))+' · '+({
   fresh:t('记录正常','Recent'),stale:t('记录已过期','Stale'),error:t('检查异常','Check failed'),unknown:t('状态未知','Unknown')
  }[x.freshness]),
  t('心跳只读队列，不调用模型，也不向聊天发消息。','The heartbeat reads the queue without calling a model or posting to chat.'),
  t('由 Always On 调度，无需 Codex 定时任务。','Always On manages scheduling. No Codex timer is needed.')
 ]
 const actions={paused:t('已暂停','Paused'),draining:t('仅收尾','Draining'),busy:t('已有任务在执行','Work in progress'),eligible:t('有项目可由执行器核验领取','Eligible for worker verification'),gated:t('等待满足执行条件','Waiting for prerequisites'),no_admission:t('没有获准自动执行的候选','No approved candidate'),phase_review:t('阶段待核对','Phase needs review'),await_answer:t('等待答复','Awaiting a reply'),blocked:t('受阻或待核对','Blocked or needs review'),idle:t('空闲','Idle')}
 if(x.freshness==='fresh' && actions[x.decision])lines.push(t('上次巡检判断 · ','Last queue check · ')+actions[x.decision])
 const reasons={
  client_missing:t('缺少发行方的 Google 应用配置，无法启动后台授权。','The distributor’s Google app configuration is missing. Background sign-in is unavailable.'),
  consent_required:t('需单独授权并完成本人测试。','Consent and a separate self-test are required.'),
  verified_off:t('本人测试通过，尚未开启。','Self-test passed. Delivery is off.'),
  reauthorize:t('授权记录缺失或账户已变化，请重新核验。','Authorization is missing or the account changed. Verify again.'),
  binding_invalid:t('绑定异常，请重新核验。','Verify the account binding again.'),
  transport_missing:t('邮件发送配置不可用。','Mail transport unavailable.'),
  enabled:t('已开启，收件情况以回执为准。','Enabled. Check receipts for delivery status.'),
  delivery_unconfirmed:t('已开启，上次投递待核对。','Enabled. The last delivery is unconfirmed.')
 }
 lines.push('Gmail · '+(g.host_tested?t('聊天自测已通过。','Chat self-test passed. '):'')+t('后台推送 · ','Background delivery · ')+(reasons[g.state]||t('未知','Unknown')))
 return lines.map(v=>el('p',v))
}
let snapshot=null,category='',signature='';const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const lanes=[['accepted','已完成并验收','现有交付已通过对应验收','#47745a'],['partial','已有部分能力','列出能用的部分和剩余缺口','#c49a55'],['unshipped','尚未交付','没有已交付能力，保留后续任务','#9a9d90']];
const runNames={running:'执行中',waiting_quota:'等额度',queued:'等待推进',done:'已验收',needs_review:'待核对',failed:'失败待处理',waiting_user:'等你的选择',held:'暂缓',cancelled:'已取消'};
function link(text,url){const a=el('a',text);a.href=url;return a}function when(t){return t?new Date(t).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}):'未知'}
function stats(board){$('stats').replaceChildren();for(const [key,label,description,color] of lanes){const b=el('button',undefined,'stat'+(category===key?' active':''));b.style.setProperty('--accent',color);b.append(el('b',board.counts[key]),el('span',label),el('small',description));b.onclick=()=>{category=category===key?'':key;render()};$('stats').append(b)}const b=el('button',undefined,'stat');b.append(el('b',board.running),el('span','当前执行中的工作'),el('small','含追加任务 · 与交付状态独立'));b.onclick=()=>location.href='/manage';$('stats').append(b)}
function progress(p){
 const box=$('project-progress');box.replaceChildren();
 if(!p||p.unavailable){if(p?.note)box.append(el('p',p.note,'muted'));return}
 const a=el('article',undefined,'evidence'),b=el('article',undefined,'evidence current'),j=p.joint;
 a.append(el('h3','资料核验'),el('p',p.wiki_reviewed_files+' / '+p.source_sessions+' 个会话'),el('p','历史记录 '+p.historical_profiles+' 条'));
 b.append(el('h3','已收到的候选批次'),el('p',j.received_candidate_batches+' / '+j.total_batches+' 批 · 等待额度 '+j.quota_batches+' 批'),link('查看执行记录 ↗','/records'));
 box.append(a,b,el('p','候选仍需验收 · 更新时间 '+when(p.observed_at),'muted'))
}
function facts(title,items,todo=false){const box=el('div',undefined,'facts'+(todo?' todo':''));box.append(el('strong',title));for(const text of items)box.append(el('p',(todo?'○ ':'✓ ')+text));return box}
function render(){if(!snapshot)return;const board=snapshot.product_board;$('scope').textContent=board.total+' 项产品能力 · 不含父需求与追加工作';stats(board);progress(board.progress);const areas=[...new Set(board.cards.map(c=>c.area))],area=$('area');if(area.options.length!==areas.length+1){const value=area.value;area.replaceChildren(new Option('全部方向',''),...areas.map(a=>new Option(a,a)));area.value=value}const query=$('search').value.trim().toLowerCase(),sig=JSON.stringify([board.cards,category,query,area.value]);if(sig!==signature){signature=sig;$('roadmap').replaceChildren();for(const [key,label] of lanes){if(category&&category!==key)continue;const lane=el('section',undefined,'lane '+key),head=el('div',undefined,'lane-header'),rows=board.cards.filter(c=>c.category===key&&(!area.value||c.area===area.value)&&(!query||JSON.stringify([c.code,c.title,c.ready,c.missing]).toLowerCase().includes(query)));head.append(el('b',label),el('span',rows.length+' / '+board.counts[key]));lane.append(head);for(const c of rows){const card=el('article',undefined,'capability'),meta=el('div',undefined,'cap-meta');meta.append(el('span',c.code+' / '+c.area,'code'),el('span',runNames[c.execution_status]||c.execution_status,'pill'+(c.execution_status==='waiting_quota'?' wait':'')));const h=el('h3');h.append(link(c.title,'/manage#'+c.id));card.append(meta,h);if(c.ready.length)card.append(facts(c.category==='accepted'?'已有交付':'已经具备',c.ready));if(c.missing.length)card.append(facts('还差什么',c.missing,true));const detail=el('details');detail.append(el('summary','查看交付与执行详情'));const links=el('div',undefined,'cap-links');links.append(link('任务详情','/manage#'+c.id));for(const phase of c.phases.filter(p=>p.has_delivery))links.append(link('阶段交付','/api/output?task='+encodeURIComponent(phase.task_id)+'&phase='+encodeURIComponent(phase.id)));if(c.category==='accepted')links.append(link('任务记录','/api/output?task='+encodeURIComponent(c.id)));if(c.ref==='feedback'){if(snapshot.feedback_portal_url)links.append(link('打开反馈页',snapshot.feedback_portal_url))}else if(c.ref)links.append(link('项目看板',c.ref));detail.append(links);card.append(detail);lane.append(card)}if(!rows.length)lane.append(el('p','当前筛选下没有任务','empty'));$('roadmap').append(lane)}}const extra=snapshot.tasks.filter(t=>t.kind==='task'&&!board.cards.some(c=>c.id===t.id));$('additional').replaceChildren();if(extra.length){$('additional').append(el('h2','追加工作 · 独立统计'));for(const t of extra){const row=el('div',undefined,'extra');row.append(link(t.title,'/manage#'+t.id),el('span',runNames[t.status]||t.status,'pill'));$('additional').append(row)}}}
const baseRender=render;render=function(){baseRender();if(typeof renderViews==="function")renderViews()};
async function refresh(){try{const r=await fetch('/api/tasks');if(!r.ok)throw Error('本地连接失败');snapshot=await r.json();
window.showDiagnosis?.(snapshot);$("dxError").textContent="";render();showDispatch(snapshot);$('sync').textContent='上次刷新 '+when(new Date().toISOString())+' · 页面每5秒更新 · '+(snapshot.paused?'队列已暂停':'自动检查周期另行显示在任务台');$('error').textContent='';const h=await fetch('/api/automation-health').then(r=>r.json());if(h.local_inspection){$('health').replaceChildren(...describeLocal(h));return;}$('health').replaceChildren(...['配置：'+h.configuration_status+' · '+(h.interval_minutes?h.interval_minutes+'分钟':'周期未知'),'最近调度尝试：'+when(h.last_scheduler_attempt?.at),'最近执行端巡检：'+when(h.last_agent_checkin),'最近失败：'+(h.last_native_failure?.error_code||'未取得')+' · '+when(h.last_native_failure?.at)].map(v=>el('p',v)))}catch(e){$("dxError").textContent="刷新异常，请检查连接。"+e.message;$('error').textContent=e.message+'；保留已显示内容，可进入任务列表核查。'}}
$('search').oninput=render;$('area').onchange=render;$('reset').onclick=()=>{category='';$('search').value='';$('area').value='';render()};refresh();setInterval(refresh,5000);

function showDispatch(s){
 const note=document.querySelector('#development-list>p')
 if(!note)return
 const rows=s.tasks, states=new Map(rows.map(t=>[t.id,t.status]))
 const current=rows.filter(t=>t.status==='running').concat(s.phases.filter(t=>t.status==='running'))
 const labels={queued:'排队',held:'挂起',needs_review:'待审',running:'执行中',done:'已完成',cancelled:'已取消'}
 const lines=[]
 for(const t of rows){
  const deps=JSON.parse(t.depends_on||'[]').filter(id=>states.get(id)!=='done')
  const badge=labels[t.status]||t.status
  const dev=/^dev-([A-Za-z0-9_]+)-(\d+)$/.exec(t.id)
  if(dev){
   const pill=document.getElementById(dev[1])?.querySelector('li:nth-child('+Number(dev[2])+') .pill')
   if(pill)pill.textContent=badge+(deps.length?' · 等待 '+deps.join('、'):'')
  }
  const cancelled=(t.blocking_ancestors||[]).filter(x=>x.status==='cancelled')
  if(['held','needs_review','failed'].includes(t.status)||cancelled.length)lines.push(badge+' · '+t.title+cancelled.map(x=>'（'+(deps.includes(x.id)?'直接':'间接')+'前置已取消 · '+(rows.find(y=>y.id===x.id)?.title||x.id)+'）').join(''))
 }
 note.style.whiteSpace='pre-line'
 note.textContent=[s.paused?'全局暂停':s.drain_only?'只收尾':current.length?'执行中 · '+current.map(t=>t.title||t.id).join('、'):s.diagnostics?.ready?.length||s.diagnostics?.development?.length?'有可领取工作，请核对派单回执。':rows.some(t=>t.status==='queued')?'排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段。':rows.some(t=>t.status==='waiting_quota')?'等待额度复查。':'无待执行项',...lines].join('\n')
}
