(()=>{
const by=id=>document.getElementById(id), esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const date=t=>t?new Date(t).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}):'暂无记录'
const state={queued:'排队',running:'执行中',held:'单独挂起',needs_review:'待审核',done:'完成',implemented:'开发已实现',failed:'失败',cancelled:'已取消',waiting_quota:'等待额度',waiting_user:'等待答复',planned:'计划',claimed:'已领取',archived:'归档'}
const label=x=>state[x]||x
let group='',filter='blocked', chosen='', current, signature='',manual=false
function tab(){
 if(['#activity','#list','#scrum','#map','#lineage','#github'].includes(location.hash)){location.replace('/projects'+location.hash);return}
 if(location.hash==='#claude')history.replaceState(null,'','#diagnosis')
 const id=location.hash.slice(1), mode=['delivery','development','diagnosis'].includes(id)?id:(id?'development':'diagnosis')
 document.body.classList.toggle('diagnostic-mode',mode==='diagnosis')
 for(const a of document.querySelectorAll('.desk-tabs a')){
   a.classList.toggle('on',a.hash==='#'+mode)
 }
 for(const panel of ['delivery','development','diagnosis'])by(panel).hidden=panel!==mode
 if(mode==='delivery'&&typeof setBoardView==='function')setBoardView(document.body.dataset.view||'overview')
}
window.addEventListener('hashchange',tab)
tab()
function paint(s,force=false){
 current=s
 const d=s.diagnostics
 if(!d||d.error){by('dx').textContent='诊断数据不可用，请打开任务管理核对。'+(d?.error||'');signature='';return}
 const sig=JSON.stringify([d,s.tasks.map(t=>[t.id,t.status,t.updated]),s.phases.map(t=>t.updated),s.paused,s.drain_only,Math.floor(Date.now()/30000)])
 if(!force&&sig===signature)return
 signature=sig
 const tasks=s.tasks,all=tasks.concat(s.phases),find=id=>all.find(t=>t.id===id)
 const title=id=>find(id)?.title||id,short=id=>title(id).split(' · ')[0], link=id=>'<a href="/manage#'+encodeURIComponent(find(id)?.task_id||id)+'">'+esc(title(id))+' ↗</a>'
 const pending=tasks.filter(t=>t.status==='queued'),run=all.filter(t=>t.status==='running')
 const ready=[...d.ready,...d.development].map(find).filter(Boolean)
 const blocked=pending.filter(t=>d.paths[t.id]?.length)
 const review=all.filter(t=>['held','needs_review','failed','waiting_user'].includes(t.status))
 const delivered=t=>s.phases.filter(p=>p.task_id===t.id&&p.status==='implemented')
 const staged=pending.filter(t=>delivered(t).length)
 const timed=tasks.filter(t=>['queued','waiting_quota'].includes(t.status)&&t.not_before&&(!Number.isFinite(Date.parse(t.not_before))||Date.parse(t.not_before)>Date.now()))
 const progress=t=>{
   const stages=delivered(t), children=tasks.filter(x=>x.parent_id===t.id)
   if(t.status==='planned')return '子任务完成 '+children.filter(x=>x.status==='done').length+' / '+children.length
   if(t.status==='queued'&&stages.length)return stages.length+' 个阶段已实现 · 整项未验收'
   if(t.status==='waiting_quota'&&t.not_before)return '最早复查 '+date(t.not_before)
   return ''
 }
 const stats=[['blocked','受阻任务',blocked],['review','需处理',review],['ready','可领取',ready],['run','执行中',run],['timed','等待时间',timed],['all','全部任务',tasks]]
 stats.push(['staged','开发有产物',staged])
 if(!manual)filter=run.length?'run':ready.length?'ready':stats.find(x=>x[2].length)?.[0]||'all'
 const rows=stats.find(x=>x[0]===filter)[2]
 const causes={uncertain:'上次执行结果待核实',cancelled:'前置已取消',held:'前置挂起',phase:'开发阶段待处理',pending:'等待前置完成',parent:'父任务不可用',missing:'找不到前置',cycle:'循环依赖',reserved:'已预留',until:'未到执行时间',provider_probe:'需检查执行器',needs_review:'待审核'}
 const reason=r=>{let [key,...rest]=r.split(':'),id=rest.join(':');return (causes[key]||label(key))+(id?' · '+(key==='until'?date(id):short(id)):'')}
 const groups=new Map()
 for(const t of rows){
   const reasons=(d.paths[t.id]||[]).map(x=>x.reason)
   const roots=reasons.filter(x=>!x.startsWith('phase:'))
   const keys=roots.length?roots:reasons
   const head=filter==='staged'?'开发有产物，仍需整体验收':filter==='blocked'?keys.map(reason).join('、'):label(t.status)+(filter==='review'?(t.task_id?' · 开发阶段':' · 整项任务'):'')
   if(!groups.has(head))groups.set(head,[])
   groups.get(head).push(t)
 }
 const sorted=[...groups].sort((a,b)=>b[1].length-a[1].length)
 if(!rows.some(t=>t.id===chosen))chosen=sorted[0]?.[1][0].id
 if(!groups.has(group))group=''
 const visible=group?sorted.filter(([k])=>k===group):sorted
 if(group&&!groups.get(group).some(x=>x.id===chosen))chosen=groups.get(group)[0].id
 const switcher=filter==='blocked'&&sorted.length>1?'<div class="causes">'+sorted.map(([k,items])=>'<button data-group="'+esc(k)+'" aria-pressed="'+(group===k)+'">'+esc(k.replace(/^前置挂起 · (M[0-9]+)、前置挂起 · (M[0-9]+)$/,'$1、$2 挂起'))+'　'+items.length+' 项</button>').join('')+'</div>':''
 const t=find(chosen),paths=d.paths[chosen]||[],l=d.last,n=d.notices
 const age=(Date.now()-Date.parse(d.service.at))/1000
 const fresh=age>=-5&&age<100
 const head=s.paused?'队列已暂停':s.drain_only?'仅收尾，不再领取':run.length?'正在执行 '+run.length+' 项':ready.length?(d.ready.length?d.ready.length+' 个整项可领取':'整项待验收，'+d.development.length+' 个开发阶段可领取'):pending.length?'当前没有可领取的任务':'当前没有排队任务'
 const breakdown=[...new Set(review.map(x=>x.status))].flatMap(st=>[false,true].map(phase=>{
 const count=review.filter(x=>x.status===st&&!!x.task_id===phase).length
 return count?count+' 个'+label(st)+(phase?'阶段':'任务'):''
})).filter(Boolean).join('、')
 const detail=()=>{
 if(!t)return '<p>此分类暂无记录。</p>'
 const phases=s.phases.filter(p=>p.task_id===t.id)
 const why=paths.map(p=>p.reason.split(':')[0])
 const advice=t.status==='waiting_quota'?'到时先探测额度，实际恢复后才能接续。':t.task_id&&t.status==='needs_review'?'先核对旧执行记录和父任务。更换模型不能解除挂起或审核。':why.includes('cancelled')?'先核对被取消的前置是否已有替代交付，再决定是否调整依赖。':t.status==='held'?'核对挂起原因和已有检查点，确认后再恢复。':t.status==='needs_review'?'查看执行结果和回执，由负责人决定是否通过。':why.includes('held')?'先复核链首的挂起任务。所有必需前置完成后，调度器才会重新判断领取条件。':t.status==='queued'?'查看前置状态、执行时间和领取条件。':t.task_id?'阶段状态与整项验收分开记录。':'打开任务查看原始要求与交付记录。'
 return '<small>'+esc(label(t.status))+'　更新于 '+date(t.updated)+'</small><h3>'+link(t.id)+'</h3>'+
 (progress(t)?'<p class="phase-note">'+esc(progress(t))+'</p>':'')+
 (t.task_id?'<p>所属任务　'+link(t.task_id)+'</p>':'')+
 (paths.length?'<b>阻塞路径</b><small>从前置到当前任务，每个原因展示一条最短路径</small>':'')+
 paths.map(p=>'<div class="route"><strong>'+esc(reason(p.reason))+'</strong><div>'+[...p.path].reverse().map(k=>'<a href="/manage#'+encodeURIComponent(k)+'" title="'+esc(title(k))+'">'+esc(short(k))+'</a>').join('<i>→</i>')+'</div></div>').join('')+
 '<p class="next">'+advice+'</p>'+
 (phases.length?'<b>独立开发阶段</b>'+phases.map(p=>'<p>'+esc(p.id)+' · '+esc(label(p.status))+'</p>').join(''):'')+
 (t.result?'<details><summary>执行结果摘录</summary><p>'+esc(t.result.slice(0,480))+'</p></details>':'')+
 '<p>'+link(t.task_id||t.id).replace(/>.*<\/a>/,'>打开任务详情 ↗</a>')+'</p>'
 }
 const html='<div class="dxhead"><div><h2>'+head+'</h2><span>'+pending.length+' 个整项排队，'+blocked.length+' 项受阻。'+(d.summary?'其中 '+d.summary.cancelled_queued.length+' 项涉及前置取消，另有 '+d.summary.held_queued.length+' 项涉及前置挂起。':'')+(breakdown?'需处理含 '+esc(breakdown)+'。':'')+'</span></div><small>最近诊断　'+date(l.at)+'<br>'+(!d.matched?'队列已变化，以下按当前依赖重算':ready.length?'已有候选，等待领取':'连续空闲 '+l.idle+' 次')+'</small></div>'+
 (l.import_error?'<p class="warn">开发清单导入失败　'+esc(l.import_error)+'</p>':'')+
 '<div class="phase-line"><strong>开发与验收</strong><span>'+pending.length+' 项排队中，'+staged.length+' 项已有开发阶段交付。阶段实现只记录开发进度，整项仍须满足验收前置。</span>'+(staged.length?'<button data-filter="staged" aria-pressed="'+(filter==='staged')+'">查看这 '+staged.length+' 项</button>':'')+'</div>'+
 '<div class="meters">'+stats.slice(0,6).map(([id,name,list])=>'<button data-filter="'+id+'" aria-pressed="'+(id===filter)+'">'+name+'<strong>'+list.length+'</strong></button>').join('')+'</div>'+
 '<div class="duo"><div class="panel"><h3>'+({staged:'已有开发交付 · 等整体验收',timed:'未到执行时间',blocked:'按共同原因分组',review:'挂起、待审与异常',ready:'等待领取',run:'当前执行',all:'任务总表'})[filter]+'</h3>'+switcher+'<div class="items">'+(visible.map(([k,items])=>'<div class="group">'+esc(k)+'<em>'+items.length+' 项</em></div>'+items.map(x=>'<button data-row="'+esc(x.id)+'" aria-pressed="'+(x.id===chosen)+'">'+esc(x.title||x.id)+(progress(x)?'<small class="phase-status">'+esc(progress(x))+'</small>':'')+'<span>›</span></button>').join('')).join('')||'<p>暂无记录</p>')+'</div></div><div class="panel focus">'+detail()+'</div></div>'+
 '<div class="duo"><div class="panel"><h3>调度与通知</h3>'+
 [['本地调度心跳',fresh?'最近有更新':'需检查',date(d.service.at),!fresh],
 ['开发清单诊断',l.import_error?'导入异常':l.notice||'暂无提醒',date(l.at),!!l.import_error],
 ['派单记录',d.outbox.filter(o=>['pending','transport_review'].includes(o.state)).map(o=>(o.state==='pending'?'待投递 ':'传输待核对 ')+o.n).join(' · ')||'暂无待投递',(d.worker_reviews?'其中 '+d.worker_reviews+' 条为外部执行结果待核对。':'')+'含历史记录',d.outbox.some(o=>o.state==='transport_review')],
 ['微信与邮件',n?(n.blocked?'微信受阻 · 邮件汇总':n.failures?'微信异常':'微信历史回执 '+(n.accepted||0)):'无法读取',n?[n.reason,n.checked&&Date.now()/1000-n.checked>180?'转发器超时':'','待处理 '+(n.waiting??n.pending??0),'仅本地保留 '+(n.local_only??n.held??0),'已纳入汇总 '+(n.digest_items||0)+' 项',n.blocked?'请在微信向原机器人发送「收到测试」，以新回执确认恢复。历史保留项不会补发。':'','待核对 '+(n.needs_review||0),'邮件已发 '+(n.mail?.sent||0),'邮件待发 '+((n.mail?.pending||0)+(n.mail?.sending||0))].filter(Boolean).join(' · '):'',!n||n.errors||n.blocked||n.failures||n.checked&&Date.now()/1000-n.checked>180],
 ['监督器',d.service.dispatch_error||d.service.watchdog_error||(!d.service.at?'状态未知':'本轮未报错'),'仅表示检查结果',!!(d.service.dispatch_error||d.service.watchdog_error)]].map(([a,b,c,bad])=>'<div class="metric"><b>'+a+'</b><span class="'+(bad?'amber':'')+'">'+esc(b)+'</span><small>'+esc(c)+'</small></div>').join('')+
 '</div><div class="panel"><h3>近期队列事件</h3><div class="log">'+d.events.map(e=>{
 const [action,...parts]=e.event.split(':'),task=e.task?short(e.task):''
 return '<div><small>'+date(e.at)+'</small>'+esc(action==='dispatch_diagnostic'?parts.slice(1).join(':'):action.startsWith('implementation_phase_')?label(action.slice(21))+' · '+parts.join(':'):label(action)+' · '+task)+'</div>'
 }).join('')+'</div></div></div>'
 const el=by('dx'),pos=el.querySelector('.items')?.scrollTop||0,log=el.querySelector('.log')?.scrollTop||0,open=el.querySelector('details')?.open
 const active=document.activeElement?.dataset
 el.innerHTML=html
 el.querySelector('.items').scrollTop=pos
 el.querySelector('.log').scrollTop=log
 if(open&&el.querySelector('details'))el.querySelector('details').open=true
 if(active?.row||active?.filter)Array.from(el.querySelectorAll('button')).find(b=>active.row?b.dataset.row===active.row:b.dataset.filter===active.filter)?.focus({preventScroll:true})
}
by('dx').onclick=e=>{
 const b=e.target.closest('button')
 if(!b)return
 if(b.dataset.group){manual=true;chosen='';group=group===b.dataset.group?'':b.dataset.group;by('dx').querySelector('.items').scrollTop=0}
 if(b.dataset.filter){group='';manual=true;filter=b.dataset.filter;chosen='';by('dx').querySelector('.items').scrollTop=0}
 if(b.dataset.row)chosen=b.dataset.row
 const det=by('dx').querySelector('details');if(det)det.open=false
 paint(current,true)
 if(b.dataset.row&&innerWidth<850)by('dx').querySelector('.focus').scrollIntoView({block:'start'})
}
window.showDiagnosis=paint
})()
