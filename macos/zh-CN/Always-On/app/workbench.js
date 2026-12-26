// Only the content pane is replaced. Each group owns a single DOM tree and controller.
const factories = new Map()
factories.set('manage',function(panel,pane){
const findId=id=>pane.querySelector('#'+CSS.escape(id))

;(()=>{
const dict={"Codex CLI · 只读执行，发送给模型":"Codex CLI · read-only, send to model","将这条需求发送给 Codex CLI？可能使用账户额度。":"Send this request to Codex CLI? This can use your account quota.","项目看板":"Project board","活动":"Activity","需求列表":"Requests","关系图":"Dependencies","任务管理":"Task manager","执行记录":"Run history","重新载入":"Reload","全局依赖图":"Dependency map","适合全图":"Fit all","可读尺寸":"Actual size","缩小":"Zoom out","放大":"Zoom in","绿色已完成":"Green · done","蓝色执行中":"Blue · running","橙色待处理":"Amber · attention","灰色待开始":"Gray · pending","把任务排好，关掉网页。需要你做决定时，再回到原任务":"Queue your work, close the tab and come back when a decision is needed","为什么两项排队，只有一项能做":"Why can only one of two jobs start","取消订单导入后，销售统计还要等数据。整理客户名单只需要通讯录，可以先做。打开":"Without the import, sales must wait. Contact cleanup can use the address book. Open","看箭头，到":" and follow the arrows to the ","四列看板":"four-column board","核对具体状态":" to check each task","在全新目录试运行":"Try it in a clean directory","解压后在项目目录启动服务。不要在当前实例的端口重复启动":"Extract the archive and start the service in the project directory. Use an available port","另开一个终端，在相同目录验证任务顺序。演示将英文转换为大写，不调用模型":"In a second terminal, test the job order. The demo converts English text to uppercase without using a model","接入执行器和通知":"Runners and notifications","为可信任务配置外部":"Connect trusted tasks to an external","保持本机服务运行。默认本地收件，微信、飞书、邮件需要分别授权。详细配置见发布包":"Keep the service running. Local inbox by default. Authorize WeChat, Feishu and email separately. See the package","和":"and","目录":"directory","首页本地预览":"Local preview","源码限非商业使用":"Noncommercial use only","待开始":"To do","进行中":"Running","待复核":"In review","完成":"Done","已取消":"Cancelled","挂起":"On hold","已拆分":"Split","等答复":"Needs input","异常":"Error","等额度":"Quota wait","月":"mo","活跃天数":"Active days","活动记录":"Events","已记录":"Recorded","未知":"Unknown","进行中的任务":"In progress","年度活动":"Year in review","按活动次数显示":"Event count","按":"By","显示":"view","少":"Less","多":"More","次活动":"events","次":"times","每小时已记录":"Hourly usage","每小时活动次数":"Hourly events","时":"h","按浏览器本地时间统计队列领取、完成与异常事件":"Claims, completions and errors are grouped by browser time","已授权会话按累计用量去重，统计单次":"Deduplicated authorized session usage, per call","含缓存输入":"Includes cached input","当前无法读取已授权会话用量":"Session usage unavailable","用量来自本地执行记录":"Usage from local runs","无用量时显示未知":"Missing usage is marked unknown","等待前置":"Blocked","前置记录缺失":"Missing prerequisite","无前置":"No prerequisites","关闭":"Close","队列原题":"Original title","登记的父项":"Parent request","直接子项":"Direct children","上游待处理":"Pending upstream","直接前置":"Prerequisites","后续需求":"Downstream","没有登记后续依赖":"No dependent tasks","开发阶段":"Development stages","已实现":"Implemented","阶段进度单列，整项仍按验收状态展示":"Stage progress is separate from final acceptance","在全局依赖图中定位":"Locate on map","打开任务管理":"Open task manager","依赖图":"Map","个大需求":"groups","个子需求":"tasks","等待与复核":"Waiting & review","已结束":"Closed","前置":"Requires","暂无任务":"No tasks","还没有需求":"No requests yet","安排第一项任务":"Add your first task","全部项目":"All projects","查找需求、描述或编号":"Search requests, details or ID","搜索需求":"Search requests","状态":"Status","全部状态":"All statuses","全部展开":"Expand all","全部收起":"Collapse all","个项目":"projects","另有":"plus","条项目总项":"parent requests","共":"Total","条队列记录":"queue entries","个分组":"groups","项任务":"tasks","项总需求":"parent requests","已完成":"Completed","没有符合条件的记录":"No matching entries","按前置关系从左向右排列。项目总项单独统计":"Left to right by dependency. Parent requests counted separately","条前置关系在当前范围外，可切换到全部项目或打开详情":"dependencies outside this view. Open details or select all projects","需求关系图":"Dependencies","执行活动":"Activity","看板":"board","首页":"Home","正在读取":"Loading","本机更新":"Local update","读取失败，请重新载入":"Unable to load. Please reload","全部产品任务依赖图":"Product dependencies","等待额度":"Quota wait","已挂起":"On hold","执行中":"Running","已完成并验收":"Accepted","部分实现":"Partial","已有":"Available","缺口":"Gaps","项":"items","个任务":"tasks","检测到依赖环，请核对":"Dependency cycle detected","箭头表示前置依赖":"Arrows lead to dependent tasks","点击任务看详情":"Select a task for details","全图概览":"Fit all","可滚动阅读":"Scroll to explore","缩放":"Zoom","任务工作台":"Task workspace","工作区":"Workspace","上下文":"Context","需求":"Request","任务":"Task","检查点":"Checkpoint","交付":"Delivery","自动执行按宿主实际配置执行，需应用与额度可用":"Automatic runs require an available host, app and quota","安排任务":"Add task","正在连接本地队列":"Connecting to the local queue","调度与执行状态":"Scheduler and workers","正在读取桌面调度日志":"Reading desktop log","搜索任务名称或原始需求":"Search by title or original request","搜索任务":"Find tasks","筛选状态":"Filter by status","待处理":"Pending","全部记录":"All entries","待核对":"Review","依赖阻塞":"Blocked","暂停队列":"Pause queue","刷新":"Refresh","导出清单":"Export list","导入":"Import","任务详情":"Task details","安排一个目标":"Set a goal","处理方式":"Type","自然语言需求":"Natural language request","由":"via","拆分":"breakdown","明确单项任务":"Single task","任务名称（可选":"Task title (optional","你的需求":"Your request","说清想解决的问题、已有资料和希望拿到的产出即可":"Describe the goal, available materials and desired outcome","取消":"Cancel","保存到队列":"Add to queue","补充你的选择":"Your decision","你的答复":"Your reply","提交答复":"Submit reply","开发中":"In development","数据验收待完成":"Pending data validation","开发完成":"Development complete","等待全量验收":"Pending full review","排队中":"Queued","非完成":"Incomplete","等待上游":"Waiting on upstream","等待你的选择":"Needs input","执行失败":"Failed","已暂缓":"Deferred","已归档":"Archived","队列已暂停":"Queue paused","保存失败":"Save failed","编辑任务":"Edit task","待选择":"Needs input","阻塞":"Blocked","恢复队列":"Resume queue","这个筛选下没有任务":"No tasks match this filter","从一个目标开始":"Start with a goal","点击“安排任务”，直接描述你希望完成的事情":"Select Add task and describe the outcome","所属目标":"Goal","最近更新":"Last updated","已领取":"Claimed","个":"items","目标拆解":"Breakdown","项完成":"done","已拆分表示计划已保存，只有逐项验收后的任务才计入完成":"Split means the plan is saved. Completion requires individual acceptance","前置任务":"Prerequisites","已取消，影响":"Cancelled, affects","直接":"direct","间接":"indirect","上游":"upstream","尚未满足":"not met","最早再次检查":"Next check","尚无可靠额度重置时间；等待执行端核实":"Waiting for the runner to confirm quota reset","需要你的选择":"Your decision is needed","其他答复":"Other answer","邮件已发送，也可在这里作答":"An email was sent. You can reply here too","邮件发送状态待核对，不会重复催问":"Delivery unconfirmed. No repeat request","问题已保存，可直接在此选择":"Question saved. Choose an answer here","最近检查点":"Latest checkpoint","阶段已记录":"Stage saved","副作用状态":"Side effects","原输入与产物哈希已保存":"Input and artifact hashes saved","执行记录与交付":"Runs and deliverables","尚无执行结果；排队和拆分不算完成":"No result yet. Queued and split work is still pending","打开任务":"Open task","打开交付文档":"Open deliverable","已锁定，禁止重复派发":"Locked to prevent duplicate dispatch","原始需求与验收标准":"Original request and acceptance criteria","评价这次交付":"Rate delivery","分环节复盘":"Review stages","编辑":"Edit","复制为新需求":"Duplicate request","副本":"Copy","暂缓":"Defer","恢复排队":"Requeue","取消任务":"Cancel task","取消原因（会保留记录，依赖项继续阻塞":"Reason for cancellation (saved, dependent tasks stay blocked","上移":"Move up","下移":"Move down","归档":"Archive","正在执行的任务请在当前":"Stop active runs in the current","聊天停止；待核对":"chat. Review","失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑":"Failed jobs require an artifact check before resuming","未取得记录":"No records","定时配置":"Scheduled check","分钟":"min","最近桌面调度尝试":"Latest desktop dispatch attempt","最近成功写下的执行端巡检":"Last recorded worker check","最近桌面失败":"Latest desktop error","未取得失败记录":"No errors found","调度触发":"Scheduler wake","模型成功执行":"Successful model call","工作任务完成；模型被额度拦截时，下面的原生日志仍可读取，不依赖模型调用":"Task completion. Logs are available even when model quota is exhausted","最近额度查询":"Last quota check","小时窗口已用":"hour window used","最近调度与失败明细":"Recent dispatches and errors","桌面已尝试触发":"Desktop trigger attempted","本地连接失败":"Local connection failed","查看":"View","已连接":"Connected","更新":"Updated","页面每":"Page refreshes every","秒刷新，自动执行周期另行配置":"seconds. The run schedule is separate","连接中断，编辑内容保留；稍后重试":"Disconnected. Edits preserved. Retrying shortly","需要":"Required","字段":"field","已作为新需求导入":"Imported as new requests","项；未覆盖原执行状态":"items. Existing states preserved","本机私有":"Private · local","回放只展示记录，不执行命令":"Read-only replay. Commands will not run","搜索项目、任务或编号":"Search project, task or ID","正在读取本地记录":"Loading local history","已锁定":"Locked","阶段通过":"Stage passed","已采集":"Captured","待结算":"Pending settlement","工具归档":"Tool archive","条记录":"records","未记录":"Not recorded","历史":"History","暂无执行记录":"No runs yet","任务尚未开始，或此前没有保存执行日志":"No task has started or earlier logs were unavailable","未归属项目":"Unassigned","模型未知":"Unknown model","版本未知":"Unknown version","强度未知":"Unknown effort","耗时未知":"Duration unknown","秒":"s","执行编号":"Run ID","输入与输出":"Input and output","过程回放":"Replay","文件与工具":"Files and tools","对比":"Compare","关联需求":"Related request","输入与":"Input and","快照":"snapshot","任务结果":"Result","非模型原文":"Summary","模型可见输出":"Visible model output","失败原因":"Failure","验收依据":"Acceptance evidence","用量明细":"Usage details","未采集到可见过程，无法回放":"No visible steps recorded","模型调用":"Model calls","用量":"Usage","定位到模型调用":"Jump to call","第":"Step","上一步":"Back","下一步":"Next","文件变更":"File changes","可复用工具":"Reusable tools","个版本":"versions","查看版本和来源":"Versions and sources","同一任务至少需要两条记录才能对比":"Two runs of the same task are required to compare","变更":"Changes","无法读取记录，请检查本机服务":"History unavailable. Check the local service","任务看板":"Task board","本地工作台":"Local workspace","跟踪任务、核对阻塞原因，查看开发与交付进度":"Track work, blockers, development and delivery","任务列表与编辑":"Manage tasks","看板视图":"Board views","开发清单":"Development list","正在读取队列":"Reading queue","产品交付总览":"Delivery overview","能力总览":"Capabilities","任务变化时唤醒，空闲最多等待":"Changes wake the queue. Idle wait up to","秒；页面每":"seconds. Refresh every","秒刷新":"s refresh","能力清单":"Capabilities","卡片直接列出已有能力和缺口；“部分实现”不等于整项已完成":"Each card shows available features and gaps. Partial work still needs acceptance","搜索能力":"Search capabilities","搜索能力或任务":"Search capabilities or tasks","按工作方向筛选":"Filter by area","全部方向":"All areas","重置筛选":"Reset filters","所有任务，一张图":"All tasks in one view","绿色：整项已验收":"Green · accepted","金色：已有部分能力":"Gold · partial","灰色：尚未交付":"Gray · pending","调度与执行记录":"Scheduler and run history","开发实现不自动改变任务验收状态":"Implementation and acceptance are tracked separately","现有交付已通过对应验收":"Accepted against the criteria","已有部分能力":"Partly available","列出能用的部分和剩余缺口":"Available features and gaps","尚未交付":"Not delivered","没有已交付能力，保留后续任务":"No deliveries yet. Follow-up tasks retained","等待推进":"Pending","已验收":"Accepted","失败待处理":"Failure pending","等你的选择":"Needs input","当前执行中的工作":"Current work","含追加任务":"Includes extra tasks","与交付状态独立":"Independent of delivery","资料核验":"Evidence review","个会话":"sessions","历史记录":"History","条":"records","已收到的候选批次":"Candidate batches","批":"batches","查看执行记录":"View run history","候选仍需验收":"Candidates need review","更新时间":"Updated","项产品能力":"capabilities","不含父需求与追加工作":"Excludes parent requests and extra work","已有交付":"Delivered","已经具备":"Available","还差什么":"Remaining","查看交付与执行详情":"Delivery and run details","阶段交付":"Stage delivery","任务记录":"Task history","打开反馈页":"Open feedback","当前筛选下没有任务":"No tasks match","追加工作":"Extra work","独立统计":"Counted separately","上次刷新":"Last refresh","秒更新":"s refresh","自动检查周期另行显示在任务台":"Check schedule in the task manager","配置":"Configuration","周期未知":"Unknown interval","最近调度尝试":"Last dispatch attempt","最近执行端巡检":"Latest worker check","最近失败":"Last failure","未取得":"Unavailable","刷新异常，请检查连接":"Refresh failed. Check connection","保留已显示内容，可进入任务列表核查":"Showing saved data. Open the list to verify","排队":"Queued","待审":"Review","等待":"Waiting","前置已取消":"Prerequisite cancelled","全局暂停":"Paused","只收尾":"Draining","有可领取工作，请核对派单回执":"Work ready. Check dispatch receipts","排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段":"No eligible tasks yet. Check dependencies and stages","等待额度复查":"Waiting for quota check","无待执行项":"No jobs pending","暂无记录":"No records","单独挂起":"On hold","待审核":"Pending review","开发已实现":"Implemented","失败":"Failed","等待答复":"Awaiting reply","计划":"Plan","诊断数据不可用，请打开任务管理核对":"Diagnostics unavailable. Check the task manager","子任务完成":"subtasks complete","个阶段已实现":"stages implemented","整项未验收":"Not accepted","最早复查":"Earliest check","受阻任务":"Blocked tasks","需处理":"Action needed","可领取":"Ready","等待时间":"Waiting for time","全部任务":"All tasks","开发有产物":"Stage delivered","上次执行结果待核实":"Check last result","前置挂起":"Prerequisite on hold","开发阶段待处理":"Stages pending","等待前置完成":"Waiting on prerequisites","父任务不可用":"Parent unavailable","找不到前置":"Missing prerequisite","循环依赖":"Cycle","已预留":"Reserved","未到执行时间":"Not due yet","需检查执行器":"Check runner","开发有产物，仍需整体验收":"Stage delivered. Final acceptance pending","整项任务":"Whole task","仅收尾，不再领取":"Finishing active work only","正在执行":"Running","个整项可领取":"tasks ready","整项待验收":"Acceptance pending","个开发阶段可领取":"stages ready","当前没有可领取的任务":"No tasks ready","当前没有排队任务":"Queue empty","阶段":"Stage","此分类暂无记录":"No records in this group","到时先探测额度，实际恢复后才能接续":"Check quota before resuming","先核对旧执行记录和父任务。更换模型不能解除挂起或审核":"Check the previous run and parent. Switching models does not clear holds or reviews","先核对被取消的前置是否已有替代交付，再决定是否调整依赖":"Check for a replacement deliverable before changing dependencies","核对挂起原因和已有检查点，确认后再恢复":"Check the hold reason and checkpoints before resuming","查看执行结果和回执，由负责人决定是否通过":"Review the result and receipt before accepting","先复核链首的挂起任务。所有必需前置完成后，调度器才会重新判断领取条件":"Review the first hold in the chain. Eligibility is rechecked once prerequisites finish","查看前置状态、执行时间和领取条件":"Check prerequisites, timing and eligibility","阶段状态与整项验收分开记录":"Stage and task statuses are tracked separately","打开任务查看原始要求与交付记录":"Open task to view requirements and deliveries","更新于":"Updated","所属任务":"Parent task","阻塞路径":"Blocking path","从前置到当前任务，每个原因展示一条最短路径":"Shortest path per cause, from prerequisite to task","独立开发阶段":"Independent development","执行结果摘录":"Latest result","打开任务详情":"Task details","个整项排队":"tasks queued","项受阻":"blocked","其中":"including","项涉及前置取消，另有":"with cancelled prerequisites and","项涉及前置挂起":"with held prerequisites","需处理含":"Action needed includes","最近诊断":"Last check","队列已变化，以下按当前依赖重算":"Queue changed. Dependencies recalculated","已有候选，等待领取":"Ready for pickup","连续空闲":"Idle streak","开发清单导入失败":"List import failed","开发与验收":"Development and acceptance","项排队中":"queued","项已有开发阶段交付。阶段实现只记录开发进度，整项仍须满足验收前置":"have stage results. Final acceptance still requires all prerequisites","查看这":"View these","已有开发交付":"Stage delivered","等整体验收":"Pending final review","按共同原因分组":"By cause","挂起、待审与异常":"Holds, reviews and issues","等待领取":"Ready for pickup","当前执行":"Running now","任务总表":"Task list","调度与通知":"Dispatch and notifications","本地调度心跳":"Local heartbeat","最近有更新":"Recently updated","需检查":"Check needed","开发清单诊断":"List diagnostics","导入异常":"Import error","暂无提醒":"No alerts","派单记录":"Dispatch history","待投递":"Pending delivery","传输待核对":"Check delivery","暂无待投递":"Nothing pending","条为外部执行结果待核对":"external results to verify","含历史记录":"Includes history","微信与邮件":"WeChat and email","微信受阻":"WeChat blocked","邮件汇总":"Email digest","微信异常":"WeChat error","微信历史回执":"WeChat receipts","无法读取":"Unavailable","转发器超时":"Relay timed out","仅本地保留":"Kept locally","已纳入汇总":"Included in digest","请在微信向原机器人发送「收到测试」，以新回执确认恢复。历史保留项不会补发":"Send the test response in WeChat to confirm recovery. Older items will stay local","邮件已发":"Email sent","邮件待发":"Email pending","监督器":"Supervisor","状态未知":"Unknown status","本轮未报错":"No errors this round","仅表示检查结果":"Check results only","近期队列事件":"Recent events","使用偏好复核":"Preference review","偏好复核":"Preferences","哪些":"Which","还要保留":"should stay","同一场景中，至少两次独立比较都选择了同一个":"At least two independent comparisons in this context favored the same","另一个从未被选中。请先检查它在其他场景的用途":"The alternative was never selected. Check its use elsewhere","本页离线生成。选择会导出一份决定文件，导入原账本并通过复核后才生效":"Generated offline. Choices apply only after importing and reviewing the decision file","暂不处理":"Skip","对比记录":"Comparisons","保留，维持当前设置":"Keep current settings","仅在此场景降优先级，缺少其他匹配时仍可用":"Lower priority here, keep as fallback","在":"In","的所有场景停用，可恢复":"disable for all contexts, reversible","从":"From","移除":"remove","导出决定":"Export decision","确认从":"Confirm removal from","移除后所有场景都不再匹配它。保留本地安装文件与历史记录":"Removal excludes it in all contexts. Local files and history stay intact","输入":"Enter","名称":"name","导出移除申请":"Export removal request","如何处理":"Action","个独立任务选择了":"independent tasks chose","这组比较中没有选过":"Never chosen in these comparisons","喜欢":"Liked","选择了其他候选":"Picked another option","次记录":"records","其他匹配场景":"Other matching contexts","未登记":"Not listed","其他场景中曾获喜欢":"Liked in other contexts","已请求下载决定文件，尚未更改路由":"Decision downloaded. Routing unchanged","个独立任务":"independent tasks","查看并选择":"Review","暂无待复核建议":"No pending suggestions","请逐字输入":"Enter exactly","导入时还需单独确认":"Confirm separately during import","本机巡检记录":"Local checks","本机巡检快照":"Local check snapshot","生成时间":"Generated","触发规则":"Trigger","字符":"characters","指令":"Instructions","队列、执行和通知状态":"Queue, runs and notifications","本机宿主的定时设置与指令":"Local host schedule and instructions","用量记录":"Usage history","领取到完成的耗时":"Claim to completion","已记录 Token":"Tokens recorded","按 Token 显示":"Token usage","每小时已记录 Token":"Tokens per hour","父任务":"Parent task","全部":"All","正在运行":"Running","正在加载":"Loading","本地工作区":"Local workspace","本地工作空间":"Local workspace","独立需求":"Individual requests","独立任务":"Standalone task","未分组":"Ungrouped","本机快照":"Local snapshot","等待执行":"Queued","等待中":"Waiting","任务队列":"Queue","无":"None","已暂停":"Paused","任务名称（可选）":"Task title (optional)","自然语言需求 · 等待宿主拆分":"Request · awaits a connected host","取消原因（会保留记录，依赖项继续阻塞）":"Reason for cancellation (saved, dependent tasks stay blocked)","处理中":"Processing","待确认":"Pending","个阶段":"stages","确认":"Confirm","执行":"Run","任务状态":"Task status","导入失败":"Import failed","提示":"Notice","运行诊断":"Diagnostics","产品交付":"Delivery","暂无数据":"No data","等待确认":"Needs input","待验收":"Pending review","已结束 / 已拆分":"Closed / split","时间":"Time","问题":"Question","队列":"Queue","待执行":"Queued","未开始":"Not started","产品能力":"Capabilities","已通过":"Passed","已实现，等待验收":"Pending acceptance","收件箱":"Inbox","新建任务":"New task","本地":"Local","任务执行":"Task execution","领取":"Claim","继续":"Continue","独立工作":"Independent work","任务已完成":"Task complete","尚无执行结果；排队和拆分不算完成。":"No result yet. Queued and split work is still pending.","为什么日报在等，趋势图能先做？":"Why can the chart start before the daily report?","营业日还需要店长确认。小时汇总已经就绪，可以先画客流趋势。打开":"The store manager needs to confirm the cutoff. Hourly counts are ready, so the chart can start. Open ","正在执行的任务请在当前Codex聊天停止；待核对/失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑。":"Stop active runs in the current Codex chat. Check artifacts before resuming a failed run."},key='always-on.locale',local=location.protocol==='file:',cache=new WeakMap()
 let en=english
 const chars=/[\u3400-\u9fff]/,names=Object.keys(dict).sort((a,b)=>b.length-a.length)
 const pattern=new RegExp(names.map(a=>a.replace(/[.*+?^$()|[\]\\]/g,'\\$&')).join('|'),'g')
 function tr(s){
  if(!s||!chars.test(s))return s
  if(Object.hasOwn(dict,s.trim()))return s.replace(s.trim(),()=>dict[s.trim()])
  let result=s.replace(/(\d+) 个(等待答复|待审核|异常|单独挂起|待复核|待核对|失败|等待额度)(阶段|任务)/g,(_,n,l,k)=>n+' '+dict[k].toLowerCase()+(n==='1'?'':'s')+' ('+dict[l].toLowerCase()+')').replace(pattern,m=>dict[m])
  if(chars.test(result))return s
  return result.replace(/every(\d+)seconds/g,'every $1 seconds').replace(/。/g,'. ').replace(/，/g,', ').replace(/；/g,'. ').replace(/：/g,': ').replaceAll('？','?').replaceAll('（',' (').replaceAll('）',')').replaceAll('、',', ').replace(/\b1 (items|tasks|projects|times|groups|records|events|parent requests)\b/g,(_,w)=>'1 '+w.slice(0,-1)).replace('1 time','once').replace('currentCodexchat. Review/Failed jobs require an artifact check before resuming','Stop active runs in the current Codex chat. Check artifacts before resuming a failed run').replace('Stop active runs in the Stop active','Stop active').replace('Unknown Token','Token count unknown').replace('. including ','. Including ').replace('Harness, Keep','Harness. Keep').replace(/(\d+) mo\b/g,(_,n)=>['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][n]||n).replace(/\s+([.,:!?])/g,'$1')
 }
 function change(el,field){
  const s=field?el.getAttribute(field):el.data
  if(!s)return
  let map=cache.get(el)
  if(!map){if(!chars.test(s))return;map=new Map;cache.set(el,map)}
  const prev=map.get(field),orig=prev?.shown===s?prev.orig:s
  let shown=en?tr(orig):orig
  map.set(field,{orig,shown})
  if(shown!==s){if(field)el.setAttribute(field,shown);else el.data=shown}
 }
 const excluded='[data-project]:not([data-project=""]),script,style,textarea,code,[data-literal],[contenteditable],.task .title,.key,pre:not(.message),.literal,.crumb,svg a[data-task] text:nth-of-type(2),svg a[data-task] text:nth-of-type(3)'
 function apply(root){
  if(!root||!root.isConnected)return
  if(root.nodeType===3){if(root.parentElement&&!root.parentElement.closest(excluded))change(root,'');return}
  if(root.nodeType!==1||root.closest(excluded))return
  if(root.tagName==='OPTION'&&!root.hasAttribute('value'))root.value=root.text
  for(const k of ['placeholder','aria-label','title','alt'])if(root.hasAttribute(k))change(root,k)
  for(const ch of root.childNodes)apply(ch)
 }
 const watch=new MutationObserver(ms=>{for(let m of ms){if(m.type==='childList'){for(const a of m.addedNodes)apply(a)}else apply(m.target)}})
 
    const locale={get english(){return en},tr:s=>en?tr(s):s}
    watch.observe(pane,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder','alt']})
    panel.translate=value=>{
      en=value;pane.lang=en?'en':'zh-CN';window.aoLocale=locale;apply(pane)
    }
    panel.translate(english)
    })()
    
;

const token=panel.token,$=id=>findId(id);let state={tasks:[],questions:[],paused:false},selected=null,editing=null,questionId=null,initialized=false,detailSignature='',refreshing=false;const messages=[];
const names={development_running:'开发中 · 数据验收待完成',implemented_waiting_acceptance:'开发完成 · 等待全量验收',queued:'排队中',planned:'已拆分 · 非完成',running:'执行中',waiting_dependency:'等待上游',dependency_blocked:'依赖阻塞',waiting_quota:'等待额度',waiting_user:'等待你的选择',needs_review:'待核对',failed:'执行失败',done:'已完成',held:'已暂缓',archived:'已归档',cancelled:'已取消',paused:'队列已暂停'};
const terminal=['done','cancelled','archived'];const el=(tag,value,cls)=>{const e=document.createElement(tag);e.textContent=String(value??'');if(cls)e.className=cls;return e};
const parse=v=>{try{return JSON.parse(v||'[]')}catch{return []}};const pending=q=>!['answered','cancelled'].includes(q.status);
function btn(label,fn){const b=el('button',label);b.onclick=async()=>{try{await fn();await refresh()}catch(e){$('notice').textContent=e.message}};return b}
async function api(action,data){const r=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json','X-Queue-Token':token},body:JSON.stringify(data)});const v=await r.json();if(!r.ok)throw Error(v.error||'保存失败');return v}
function badge(t){return el('span',names[t.execution_state||t.status]||t.status,'badge '+(t.execution_state||t.status))}
function select(id){selected=id;$('detail').scrollTop=0;detailSignature='';render();history.replaceState(null,'','#'+encodeURIComponent(id));panel.hash=location.hash}
function taskLink(id){const t=state.tasks.find(x=>x.id===id);return btn(t?.title||id,()=>select(id))}
function openEditor(t=null){editing=t?.id||null;$('composeTitle').textContent=editing?'编辑任务':'安排一个目标';$('title').value=t?.title||'';$('prompt').value=t?.prompt||'';$('kind').value=t?.kind||'intake';$('kind').disabled=!!editing;$('formNotice').textContent='';$('compose').showModal()}
function render(){
 const tasks=state.tasks,done=tasks.filter(x=>x.status==='done').length;
 $('stats').replaceChildren(...[['待处理',tasks.filter(x=>!terminal.includes(x.status)&&x.status!=='planned').length],['执行中',tasks.filter(x=>x.status==='running'||x.execution_state==='development_running').length],['已完成',done],['待选择',state.questions.filter(pending).length],['待核对 / 阻塞',tasks.filter(x=>['needs_review','dependency_blocked','failed'].includes(x.execution_state)).length]].map(([label,value])=>{const e=el('div','','stat');e.append(el('b',value),el('span',label));return e}));
 $('pause').textContent=state.paused?'恢复队列':'暂停队列';
 const search=$('search').value.trim().toLowerCase(),filter=$('filter').value;
 const rows=tasks.filter(t=>(!search||(t.title+' '+t.prompt).toLowerCase().includes(search))&&(filter==='all'||(filter==='active'?!terminal.includes(t.status):t.status===filter||t.execution_state===filter)));
 const list=$('list'),scroll=list.scrollTop;list.replaceChildren();
 for(const t of rows){const b=el('button','','task'+(selected===t.id?' selected':''));b.dataset.task=t.id;b.append(el('span',t.title,'title'),badge(t));b.onclick=()=>select(t.id);list.append(b)}
 if(!rows.length)list.append(el('p','这个筛选下没有任务。','empty'));list.scrollTop=scroll;
 if(!selected||!tasks.some(t=>t.id===selected))selected=tasks.find(t=>t.status==='running')?.id||rows[0]?.id||tasks[0]?.id;
 renderDetail();
}
function renderDetail(){
 const t=state.tasks.find(x=>x.id===selected),d=$('detail');if(!t){d.replaceChildren(el('h2','从一个目标开始'),el('p','点击“安排任务”，直接描述你希望完成的事情。'));return}
 const children=state.tasks.filter(x=>x.parent_id===t.id),questions=state.questions.filter(q=>q.task_id===t.id&&pending(q)),deps=parse(t.depends_on);
 const sig=JSON.stringify([t,children,questions,deps.map(id=>state.tasks.find(x=>x.id===id)?.status)]);if(sig===detailSignature)return;detailSignature=sig;
 const scroll=d.scrollTop,opens=new Set([...d.querySelectorAll('details[open]')].map(x=>x.dataset.key));d.replaceChildren();
 if(t.parent_id){const nav=el('div','','links');nav.append(el('span','所属目标：','muted'),taskLink(t.parent_id));d.append(nav)}
 d.append(el('p','任务 '+t.id,'muted'),badge(t),Object.assign(el('h2',t.title),{className:'literal'}));
 d.append(el('p','最近更新 '+new Date(t.updated).toLocaleString()+' · 已领取 '+(t.attempts||0)+' 次 · 检查点 '+(t.checkpoint_count||0)+' 个','muted'));
 if(children.length){const n=children.filter(x=>x.status==='done').length;d.append(el('h3','目标拆解 · '+n+' / '+children.length+' 项完成'));const progress=el('div','','progress'),fill=el('div','');fill.style.width=100*n/children.length+'%';progress.append(fill);d.append(progress);const links=el('div','','links');for(const c of children)links.append(taskLink(c.id));d.append(links,el('p','已拆分表示计划已保存，只有逐项验收后的任务才计入完成。','muted'))}
 if(deps.length){d.append(el('h3','前置任务'));const links=el('div','','links');for(const id of deps)links.append(taskLink(id));d.append(links)}
 if(t.affected?.length)d.append(el('p','已取消，影响 '+t.affected.map(x=>(x.direct?'直接 · ':'间接 · ')+(state.tasks.find(v=>v.id===x.id)?.title||x.id)).join('、')))
 for(const x of t.blocking_ancestors||[])if(!t.blocked_by.some(d=>d.id===x.id))d.append(el('p','上游 '+(state.tasks.find(v=>v.id===x.id)?.title||x.id)+' · '+(names[x.status]||x.status),'notice'))
 if(t.blocked_by?.length)d.append(el('p','尚未满足：'+t.blocked_by.map(x=>(state.tasks.find(v=>v.id===x.id)?.title||x.id)+'（'+(names[x.status]||x.status)+'）').join('；'),'notice'));
 if(t.status==='waiting_quota')d.append(el('p',t.not_before?'最早再次检查：'+new Date(t.not_before).toLocaleString():'尚无可靠额度重置时间；等待执行端核实。','notice'));
 const say=(zh,en)=>document.documentElement.lang==='en'?en:zh
 if(t.worktree_state){
  const box=el('div','','section')
  box.append(btn(say('查看独立工作区','View task worktree'),async()=>{
   const w=await api('worktree',{id:t.id})
   const detail=[w.branch,w.base,w.path,w.state]
   if(w.dirty!==undefined)detail.push(w.dirty?say('有本地文件，保留目录','Local changes, keeping checkout'):say('目录干净','Clean checkout'))
   window.alert(detail.join('\n'))
  }))
  if(t.worktree_state==='ready'&&['done','cancelled'].includes(t.status)){
   box.append(btn(say('清理干净的工作区','Remove clean checkout'),async()=>{
    const w=await api('worktree',{id:t.id})
    if(w.dirty!==false)throw Error(say('有本地文件，保留目录','Local changes, keeping checkout'))
    if(window.confirm(say('移除此目录？保留分支。','Remove this checkout and keep its branch?')+'\n'+w.path))
     await api('remove-clean',{id:t.id,confirm_remove:true})
   }))
  }
  d.append(box)
 }
 if(t.desktop_steps){
  const {saved,total}=t.desktop_steps
  d.append(el('p',say('已保存步骤回执 ','Saved step receipts ')+saved+' / '+total,'notice'))
 }
 if(t.untracked_run){
  const box=el('div','','section')
  box.append(el('p',say('旧版没有记录执行进程。先核对原进程是否已经停止。','This run has no worker signal. Verify that the original process has stopped.')))
  box.append(btn(say('核对旧版任务','Review legacy run'),()=>{
   if(window.confirm(say('已确认原进程和助手都已停止？这会结束原执行并请求你核对结果。','Have the original worker and agent stopped? This closes the old run for review.')))
    return api('review-legacy',{id:t.id,run:t.untracked_run,confirmed_stopped:true})
  }))
  d.append(box)
 }
 for(const q of questions){const box=el('div','','section');box.append(el('h3','需要你的选择'),Object.assign(el('p',q.question),{className:'literal'}));for(const o of parse(q.options)){const answer=typeof o==='string'?o:JSON.stringify(o);box.append(Object.assign(btn(answer,()=>api('answer',{id:q.id,answer})),{className:'literal'}))}if(!q.id.startsWith('Q-resume-'))box.append(btn('其他答复',()=>{questionId=q.id;$('answerQuestion').textContent=q.question;$('answerText').value='';$('answerDialog').showModal()}));box.append(el('p',q.status==='sent'?'邮件已发送，也可在这里作答。':['sending','send_uncertain'].includes(q.status)?'邮件发送状态待核对，不会重复催问。':'问题已保存，可直接在此选择。','muted'));d.append(box)}
 if(t.checkpoint){const cp=t.checkpoint.payload;const section=el('div','','section');section.append(el('h3','最近检查点 · '+cp.stage),el('p',cp.note||'阶段已记录'),el('p','副作用状态：'+cp.side_effects+' · 原输入与产物哈希已保存','muted'));for(const [i,a] of cp.artifacts.entries()){const link=el('a',a.path.split(/[\\/]/).pop());link.href='/api/output?task='+encodeURIComponent(t.id)+'&artifact='+i;link.target='_blank';link.rel='noopener';section.append(link,el('span',' · '))}d.append(section)}
 const rec=el('div','','section');rec.append(el('h3','执行记录与交付'),Object.assign(el('pre',t.result||'尚无执行结果；排队和拆分不算完成。'),{className:t.result?'literal':'message'}));const links=el('div','','links');const md=el('a','打开任务 Markdown');md.href='/api/output?task='+encodeURIComponent(t.id);md.target='_blank';md.rel='noopener';links.append(md);if(/交付[：:]\s*[A-Za-z]:/.test(t.result||'')){const output=el('a','打开交付文档');output.href='/api/output?task='+encodeURIComponent(t.id)+'&delivery=1';output.target='_blank';output.rel='noopener';links.append(output)}const trace=el('a','执行记录 ↗');trace.href='/records#'+encodeURIComponent(t.id);trace.target='_blank';links.append(trace);rec.append(links);d.append(rec);if(t.status==='running'||t.implementation_phases?.some(x=>x.status==='running')||state.reserved_task_ids?.includes(t.id))d.append(el('p','执行中 · 已锁定，禁止重复派发','notice'));
 const raw=document.createElement('details');raw.dataset.key='prompt';raw.open=opens.has('prompt');raw.append(el('summary','原始需求与验收标准'),el('pre',t.prompt));d.append(raw);
 const actions=el('div','','toolbar');if(t.status==='done'&&state.feedback_portal_url){const rating=el('a','评价这次交付 / 分环节复盘');rating.href=state.feedback_portal_url+'?task='+encodeURIComponent(t.id);rating.target='_blank';rating.rel='noopener';actions.append(rating)}if(['queued','held','waiting_quota'].includes(t.status))actions.append(btn('编辑',()=>openEditor(t)));
 actions.append(btn('复制为新需求',()=>openEditor({title:t.title+'（副本）',prompt:t.prompt,kind:'intake'})));
 if(['queued','waiting_quota'].includes(t.status))actions.append(btn('暂缓',()=>api('hold',{id:t.id})));
 if(['held','waiting_quota'].includes(t.status))actions.append(btn('恢复排队',()=>api('resume',{id:t.id})));
 if(!['running','done','cancelled','planned','archived'].includes(t.status))actions.append(btn('取消任务',()=>{const reason=window.prompt(window.aoLocale.tr('取消原因（会保留记录，依赖项继续阻塞）'));if(reason?.trim())return api('cancel',{id:t.id,reason})}));
 if(['queued','held'].includes(t.status))actions.append(btn('上移',()=>api('reorder',{id:t.id,direction:'up'})),btn('下移',()=>api('reorder',{id:t.id,direction:'down'})));
 if(!['running','planned','waiting_user','cancelled','done','archived'].includes(t.status))actions.append(btn('归档',()=>api('archive',{id:t.id})));
 d.append(actions);if(['running','needs_review','failed'].includes(t.status))d.append(el('p','正在执行的任务请在当前Codex聊天停止；待核对/失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑。','muted'));d.scrollTop=scroll;
}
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
 if(x.freshness==='fresh' && x.interrupted)lines.push(t('上次巡检发现中断，请查看最新任务记录。','The last check detected an interruption. See the latest run history.'))
 if(x.freshness==='fresh' && x.recovery_pending)lines.push(t('上次巡检有待核对的中断任务 · ','Interrupted tasks awaiting review at last check · ')+x.recovery_pending)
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
async function refreshAutomationHealth(){const r=await fetch('/api/automation-health');if(!r.ok)return;const h=await r.json(),box=$('automationHealthBody');if(!box)return;if(h.local_inspection){box.replaceChildren(...describeLocal(h));return;}const fmt=t=>t?new Date(t).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}):'未取得记录';const failed=h.last_native_failure;const lines=['定时配置：'+(h.configuration_status||'未知')+' · '+(h.interval_minutes||'?')+'分钟','最近桌面调度尝试：'+fmt(h.last_scheduler_attempt?.at),'最近成功写下的执行端巡检：'+fmt(h.last_agent_checkin),'最近桌面失败：'+fmt(failed?.at)+' · '+(failed?.error_code||'未取得失败记录'),'调度触发 ≠ 模型成功执行 ≠ 工作任务完成；模型被额度拦截时，下面的原生日志仍可读取，不依赖模型调用。'];const u=h.current_usage_observation;if(u)lines.splice(4,0,'最近额度查询：'+fmt(u.at)+' · 5小时窗口已用 '+(u.primary?.usedPercent??u.rateLimits?.primary?.usedPercent??'未知')+'%');box.replaceChildren(...lines.map(t=>el('p',t)));const log=el('details'),title=el('summary','最近调度与失败明细');log.append(title);for(const e of (h.recent_events||[]).slice(-20).reverse())log.append(el('p',fmt(e.at)+' · '+(e.event==='scheduler_attempt'?'桌面已尝试触发':e.error_code)));box.append(log)}
async function refresh(){if(refreshing)return;refreshing=true;try{const r=await fetch('/api/tasks');if(!r.ok)throw Error('本地连接失败');const next=await r.json();if(initialized){for(const t of next.tasks){const before=state.tasks.find(x=>x.id===t.id);if(before&&before.status!==t.status&&['done','failed','needs_review'].includes(t.status))messages.unshift({id:t.id,text:(names[t.status]||t.status)+'：'+t.title})}}state=next;initialized=true;render();refreshAutomationHealth().catch(()=>{});$('updates').replaceChildren(...messages.slice(0,3).map(m=>{const e=el('div','','toast');e.append(el('span',m.text),btn('查看',()=>select(m.id)));return e}));$('sync').textContent='已连接 · '+new Date().toLocaleTimeString()+' 更新 · 页面每5秒刷新，自动执行周期另行配置'+(state.paused?' · 队列已暂停':'')}catch(e){$('sync').textContent='连接中断，编辑内容保留；稍后重试。';throw e}finally{refreshing=false}}
$('new').onclick=()=>openEditor();$('closeCompose').onclick=()=>$('compose').close();$('closeAnswer').onclick=()=>$('answerDialog').close();
$('save').onclick=async()=>{try{const v={title:$('title').value,prompt:$('prompt').value,kind:$('kind').value};if(!editing&&v.kind==='codex'){if(!window.confirm(window.aoLocale.tr('将这条需求发送给 Codex CLI？可能使用账户额度。')))return;v.confirm_codex=true}if(editing)v.id=editing;const r=await api(editing?'edit':'add',v);$('compose').close();if(r.id)selected=r.id;detailSignature='';await refresh()}catch(e){$('formNotice').textContent=e.message}};
$('saveAnswer').onclick=async()=>{try{await api('answer',{id:questionId,answer:$('answerText').value});$('answerDialog').close();await refresh()}catch(e){$('notice').textContent=e.message}};
$('pause').onclick=async()=>{try{await api('pause',{paused:!state.paused});await refresh()}catch(e){$('notice').textContent=e.message}};$('refresh').onclick=()=>refresh().catch(e=>$('notice').textContent=e.message);$('filter').onchange=render;$('search').oninput=render;
$('export').onclick=()=>{const a=el('a',''),u=URL.createObjectURL(new Blob([JSON.stringify(state,null,2)],{type:'application/json'}));a.href=u;a.download='task-queue.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
$('importButton').onclick=()=>$('import').click();$('import').onchange=async e=>{try{const v=JSON.parse(await e.target.files[0].text()),rows=Array.isArray(v)?v:v.tasks;if(!Array.isArray(rows)||rows.some(x=>!x.title||!x.prompt))throw Error('需要title和prompt字段');for(const t of rows)await api('add',{title:t.title,prompt:t.prompt,kind:'intake'});$('notice').textContent='已作为新需求导入 '+rows.length+' 项；未覆盖原执行状态';await refresh()}catch(e){$('notice').textContent=e.message}};

        panel.enter=()=>{
          if(location.hash){selected=decodeURIComponent(location.hash.slice(1));detailSignature=''}
          if(initialized)render()
          refresh().catch(e=>$('notice').textContent=e.message)
        }
        panel.enter()
        setInterval(()=>{if(pane.isConnected&&!document.hidden)refresh().catch(()=>{})},5000)
        
});

factories.set('board',function(panel,pane){
const findId=id=>pane.querySelector('#'+CSS.escape(id))

;(()=>{
const dict={"项目看板":"Project board","活动":"Activity","需求列表":"Requests","关系图":"Dependencies","任务管理":"Task manager","执行记录":"Run history","重新载入":"Reload","全局依赖图":"Dependency map","适合全图":"Fit all","可读尺寸":"Actual size","缩小":"Zoom out","放大":"Zoom in","绿色已完成":"Green · done","蓝色执行中":"Blue · running","橙色待处理":"Amber · attention","灰色待开始":"Gray · pending","把任务排好，关掉网页。需要你做决定时，再回到原任务":"Queue your work, close the tab and come back when a decision is needed","为什么两项排队，只有一项能做":"Why can only one of two jobs start","取消订单导入后，销售统计还要等数据。整理客户名单只需要通讯录，可以先做。打开":"Without the import, sales must wait. Contact cleanup can use the address book. Open","看箭头，到":" and follow the arrows to the ","四列看板":"four-column board","核对具体状态":" to check each task","在全新目录试运行":"Try it in a clean directory","解压后在项目目录启动服务。不要在当前实例的端口重复启动":"Extract the archive and start the service in the project directory. Use an available port","另开一个终端，在相同目录验证任务顺序。演示将英文转换为大写，不调用模型":"In a second terminal, test the job order. The demo converts English text to uppercase without using a model","接入执行器和通知":"Runners and notifications","为可信任务配置外部":"Connect trusted tasks to an external","保持本机服务运行。默认本地收件，微信、飞书、邮件需要分别授权。详细配置见发布包":"Keep the service running. Local inbox by default. Authorize WeChat, Feishu and email separately. See the package","和":"and","目录":"directory","首页本地预览":"Local preview","源码限非商业使用":"Noncommercial use only","待开始":"To do","进行中":"Running","待复核":"In review","完成":"Done","已取消":"Cancelled","挂起":"On hold","已拆分":"Split","等答复":"Needs input","异常":"Error","等额度":"Quota wait","月":"mo","活跃天数":"Active days","活动记录":"Events","已记录":"Recorded","未知":"Unknown","进行中的任务":"In progress","年度活动":"Year in review","按活动次数显示":"Event count","按":"By","显示":"view","少":"Less","多":"More","次活动":"events","次":"times","每小时已记录":"Hourly usage","每小时活动次数":"Hourly events","时":"h","按浏览器本地时间统计队列领取、完成与异常事件":"Claims, completions and errors are grouped by browser time","已授权会话按累计用量去重，统计单次":"Deduplicated authorized session usage, per call","含缓存输入":"Includes cached input","当前无法读取已授权会话用量":"Session usage unavailable","用量来自本地执行记录":"Usage from local runs","无用量时显示未知":"Missing usage is marked unknown","等待前置":"Blocked","前置记录缺失":"Missing prerequisite","无前置":"No prerequisites","关闭":"Close","队列原题":"Original title","登记的父项":"Parent request","直接子项":"Direct children","上游待处理":"Pending upstream","直接前置":"Prerequisites","后续需求":"Downstream","没有登记后续依赖":"No dependent tasks","开发阶段":"Development stages","已实现":"Implemented","阶段进度单列，整项仍按验收状态展示":"Stage progress is separate from final acceptance","在全局依赖图中定位":"Locate on map","打开任务管理":"Open task manager","依赖图":"Map","个大需求":"groups","个子需求":"tasks","等待与复核":"Waiting & review","已结束":"Closed","前置":"Requires","暂无任务":"No tasks","还没有需求":"No requests yet","安排第一项任务":"Add your first task","全部项目":"All projects","查找需求、描述或编号":"Search requests, details or ID","搜索需求":"Search requests","状态":"Status","全部状态":"All statuses","全部展开":"Expand all","全部收起":"Collapse all","个项目":"projects","另有":"plus","条项目总项":"parent requests","共":"Total","条队列记录":"queue entries","个分组":"groups","项任务":"tasks","项总需求":"parent requests","已完成":"Completed","没有符合条件的记录":"No matching entries","按前置关系从左向右排列。项目总项单独统计":"Left to right by dependency. Parent requests counted separately","条前置关系在当前范围外，可切换到全部项目或打开详情":"dependencies outside this view. Open details or select all projects","需求关系图":"Dependencies","执行活动":"Activity","看板":"board","首页":"Home","正在读取":"Loading","本机更新":"Local update","读取失败，请重新载入":"Unable to load. Please reload","全部产品任务依赖图":"Product dependencies","等待额度":"Quota wait","已挂起":"On hold","执行中":"Running","已完成并验收":"Accepted","部分实现":"Partial","已有":"Available","缺口":"Gaps","项":"items","个任务":"tasks","检测到依赖环，请核对":"Dependency cycle detected","箭头表示前置依赖":"Arrows lead to dependent tasks","点击任务看详情":"Select a task for details","全图概览":"Fit all","可滚动阅读":"Scroll to explore","缩放":"Zoom","任务工作台":"Task workspace","工作区":"Workspace","上下文":"Context","需求":"Request","任务":"Task","检查点":"Checkpoint","交付":"Delivery","自动执行按宿主实际配置执行，需应用与额度可用":"Automatic runs require an available host, app and quota","安排任务":"Add task","正在连接本地队列":"Connecting to the local queue","调度与执行状态":"Scheduler and workers","正在读取桌面调度日志":"Reading desktop log","搜索任务名称或原始需求":"Search by title or original request","搜索任务":"Find tasks","筛选状态":"Filter by status","待处理":"Pending","全部记录":"All entries","待核对":"Review","依赖阻塞":"Blocked","暂停队列":"Pause queue","刷新":"Refresh","导出清单":"Export list","导入":"Import","任务详情":"Task details","安排一个目标":"Set a goal","处理方式":"Type","自然语言需求":"Natural language request","由":"via","拆分":"breakdown","明确单项任务":"Single task","任务名称（可选":"Task title (optional","你的需求":"Your request","说清想解决的问题、已有资料和希望拿到的产出即可":"Describe the goal, available materials and desired outcome","取消":"Cancel","保存到队列":"Add to queue","补充你的选择":"Your decision","你的答复":"Your reply","提交答复":"Submit reply","开发中":"In development","数据验收待完成":"Pending data validation","开发完成":"Development complete","等待全量验收":"Pending full review","排队中":"Queued","非完成":"Incomplete","等待上游":"Waiting on upstream","等待你的选择":"Needs input","执行失败":"Failed","已暂缓":"Deferred","已归档":"Archived","队列已暂停":"Queue paused","保存失败":"Save failed","编辑任务":"Edit task","待选择":"Needs input","阻塞":"Blocked","恢复队列":"Resume queue","这个筛选下没有任务":"No tasks match this filter","从一个目标开始":"Start with a goal","点击“安排任务”，直接描述你希望完成的事情":"Select Add task and describe the outcome","所属目标":"Goal","最近更新":"Last updated","已领取":"Claimed","个":"items","目标拆解":"Breakdown","项完成":"done","已拆分表示计划已保存，只有逐项验收后的任务才计入完成":"Split means the plan is saved. Completion requires individual acceptance","前置任务":"Prerequisites","已取消，影响":"Cancelled, affects","直接":"direct","间接":"indirect","上游":"upstream","尚未满足":"not met","最早再次检查":"Next check","尚无可靠额度重置时间；等待执行端核实":"Waiting for the runner to confirm quota reset","需要你的选择":"Your decision is needed","其他答复":"Other answer","邮件已发送，也可在这里作答":"An email was sent. You can reply here too","邮件发送状态待核对，不会重复催问":"Delivery unconfirmed. No repeat request","问题已保存，可直接在此选择":"Question saved. Choose an answer here","最近检查点":"Latest checkpoint","阶段已记录":"Stage saved","副作用状态":"Side effects","原输入与产物哈希已保存":"Input and artifact hashes saved","执行记录与交付":"Runs and deliverables","尚无执行结果；排队和拆分不算完成":"No result yet. Queued and split work is still pending","打开任务":"Open task","打开交付文档":"Open deliverable","已锁定，禁止重复派发":"Locked to prevent duplicate dispatch","原始需求与验收标准":"Original request and acceptance criteria","评价这次交付":"Rate delivery","分环节复盘":"Review stages","编辑":"Edit","复制为新需求":"Duplicate request","副本":"Copy","暂缓":"Defer","恢复排队":"Requeue","取消任务":"Cancel task","取消原因（会保留记录，依赖项继续阻塞":"Reason for cancellation (saved, dependent tasks stay blocked","上移":"Move up","下移":"Move down","归档":"Archive","正在执行的任务请在当前":"Stop active runs in the current","聊天停止；待核对":"chat. Review","失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑":"Failed jobs require an artifact check before resuming","未取得记录":"No records","定时配置":"Scheduled check","分钟":"min","最近桌面调度尝试":"Latest desktop dispatch attempt","最近成功写下的执行端巡检":"Last recorded worker check","最近桌面失败":"Latest desktop error","未取得失败记录":"No errors found","调度触发":"Scheduler wake","模型成功执行":"Successful model call","工作任务完成；模型被额度拦截时，下面的原生日志仍可读取，不依赖模型调用":"Task completion. Logs are available even when model quota is exhausted","最近额度查询":"Last quota check","小时窗口已用":"hour window used","最近调度与失败明细":"Recent dispatches and errors","桌面已尝试触发":"Desktop trigger attempted","本地连接失败":"Local connection failed","查看":"View","已连接":"Connected","更新":"Updated","页面每":"Page refreshes every","秒刷新，自动执行周期另行配置":"seconds. The run schedule is separate","连接中断，编辑内容保留；稍后重试":"Disconnected. Edits preserved. Retrying shortly","需要":"Required","字段":"field","已作为新需求导入":"Imported as new requests","项；未覆盖原执行状态":"items. Existing states preserved","本机私有":"Private · local","回放只展示记录，不执行命令":"Read-only replay. Commands will not run","搜索项目、任务或编号":"Search project, task or ID","正在读取本地记录":"Loading local history","已锁定":"Locked","阶段通过":"Stage passed","已采集":"Captured","待结算":"Pending settlement","工具归档":"Tool archive","条记录":"records","未记录":"Not recorded","历史":"History","暂无执行记录":"No runs yet","任务尚未开始，或此前没有保存执行日志":"No task has started or earlier logs were unavailable","未归属项目":"Unassigned","模型未知":"Unknown model","版本未知":"Unknown version","强度未知":"Unknown effort","耗时未知":"Duration unknown","秒":"s","执行编号":"Run ID","输入与输出":"Input and output","过程回放":"Replay","文件与工具":"Files and tools","对比":"Compare","关联需求":"Related request","输入与":"Input and","快照":"snapshot","任务结果":"Result","非模型原文":"Summary","模型可见输出":"Visible model output","失败原因":"Failure","验收依据":"Acceptance evidence","用量明细":"Usage details","未采集到可见过程，无法回放":"No visible steps recorded","模型调用":"Model calls","用量":"Usage","定位到模型调用":"Jump to call","第":"Step","上一步":"Back","下一步":"Next","文件变更":"File changes","可复用工具":"Reusable tools","个版本":"versions","查看版本和来源":"Versions and sources","同一任务至少需要两条记录才能对比":"Two runs of the same task are required to compare","变更":"Changes","无法读取记录，请检查本机服务":"History unavailable. Check the local service","任务看板":"Task board","本地工作台":"Local workspace","跟踪任务、核对阻塞原因，查看开发与交付进度":"Track work, blockers, development and delivery","任务列表与编辑":"Manage tasks","看板视图":"Board views","开发清单":"Development list","正在读取队列":"Reading queue","产品交付总览":"Delivery overview","能力总览":"Capabilities","任务变化时唤醒，空闲最多等待":"Changes wake the queue. Idle wait up to","秒；页面每":"seconds. Refresh every","秒刷新":"s refresh","能力清单":"Capabilities","卡片直接列出已有能力和缺口；“部分实现”不等于整项已完成":"Each card shows available features and gaps. Partial work still needs acceptance","搜索能力":"Search capabilities","搜索能力或任务":"Search capabilities or tasks","按工作方向筛选":"Filter by area","全部方向":"All areas","重置筛选":"Reset filters","所有任务，一张图":"All tasks in one view","绿色：整项已验收":"Green · accepted","金色：已有部分能力":"Gold · partial","灰色：尚未交付":"Gray · pending","调度与执行记录":"Scheduler and run history","开发实现不自动改变任务验收状态":"Implementation and acceptance are tracked separately","现有交付已通过对应验收":"Accepted against the criteria","已有部分能力":"Partly available","列出能用的部分和剩余缺口":"Available features and gaps","尚未交付":"Not delivered","没有已交付能力，保留后续任务":"No deliveries yet. Follow-up tasks retained","等待推进":"Pending","已验收":"Accepted","失败待处理":"Failure pending","等你的选择":"Needs input","当前执行中的工作":"Current work","含追加任务":"Includes extra tasks","与交付状态独立":"Independent of delivery","资料核验":"Evidence review","个会话":"sessions","历史记录":"History","条":"records","已收到的候选批次":"Candidate batches","批":"batches","查看执行记录":"View run history","候选仍需验收":"Candidates need review","更新时间":"Updated","项产品能力":"capabilities","不含父需求与追加工作":"Excludes parent requests and extra work","已有交付":"Delivered","已经具备":"Available","还差什么":"Remaining","查看交付与执行详情":"Delivery and run details","阶段交付":"Stage delivery","任务记录":"Task history","打开反馈页":"Open feedback","当前筛选下没有任务":"No tasks match","追加工作":"Extra work","独立统计":"Counted separately","上次刷新":"Last refresh","秒更新":"s refresh","自动检查周期另行显示在任务台":"Check schedule in the task manager","配置":"Configuration","周期未知":"Unknown interval","最近调度尝试":"Last dispatch attempt","最近执行端巡检":"Latest worker check","最近失败":"Last failure","未取得":"Unavailable","刷新异常，请检查连接":"Refresh failed. Check connection","保留已显示内容，可进入任务列表核查":"Showing saved data. Open the list to verify","排队":"Queued","待审":"Review","等待":"Waiting","前置已取消":"Prerequisite cancelled","全局暂停":"Paused","只收尾":"Draining","有可领取工作，请核对派单回执":"Work ready. Check dispatch receipts","排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段":"No eligible tasks yet. Check dependencies and stages","等待额度复查":"Waiting for quota check","无待执行项":"No jobs pending","暂无记录":"No records","单独挂起":"On hold","待审核":"Pending review","开发已实现":"Implemented","失败":"Failed","等待答复":"Awaiting reply","计划":"Plan","诊断数据不可用，请打开任务管理核对":"Diagnostics unavailable. Check the task manager","子任务完成":"subtasks complete","个阶段已实现":"stages implemented","整项未验收":"Not accepted","最早复查":"Earliest check","受阻任务":"Blocked tasks","需处理":"Action needed","可领取":"Ready","等待时间":"Waiting for time","全部任务":"All tasks","开发有产物":"Stage delivered","上次执行结果待核实":"Check last result","前置挂起":"Prerequisite on hold","开发阶段待处理":"Stages pending","等待前置完成":"Waiting on prerequisites","父任务不可用":"Parent unavailable","找不到前置":"Missing prerequisite","循环依赖":"Cycle","已预留":"Reserved","未到执行时间":"Not due yet","需检查执行器":"Check runner","开发有产物，仍需整体验收":"Stage delivered. Final acceptance pending","整项任务":"Whole task","仅收尾，不再领取":"Finishing active work only","正在执行":"Running","个整项可领取":"tasks ready","整项待验收":"Acceptance pending","个开发阶段可领取":"stages ready","当前没有可领取的任务":"No tasks ready","当前没有排队任务":"Queue empty","阶段":"Stage","此分类暂无记录":"No records in this group","到时先探测额度，实际恢复后才能接续":"Check quota before resuming","先核对旧执行记录和父任务。更换模型不能解除挂起或审核":"Check the previous run and parent. Switching models does not clear holds or reviews","先核对被取消的前置是否已有替代交付，再决定是否调整依赖":"Check for a replacement deliverable before changing dependencies","核对挂起原因和已有检查点，确认后再恢复":"Check the hold reason and checkpoints before resuming","查看执行结果和回执，由负责人决定是否通过":"Review the result and receipt before accepting","先复核链首的挂起任务。所有必需前置完成后，调度器才会重新判断领取条件":"Review the first hold in the chain. Eligibility is rechecked once prerequisites finish","查看前置状态、执行时间和领取条件":"Check prerequisites, timing and eligibility","阶段状态与整项验收分开记录":"Stage and task statuses are tracked separately","打开任务查看原始要求与交付记录":"Open task to view requirements and deliveries","更新于":"Updated","所属任务":"Parent task","阻塞路径":"Blocking path","从前置到当前任务，每个原因展示一条最短路径":"Shortest path per cause, from prerequisite to task","独立开发阶段":"Independent development","执行结果摘录":"Latest result","打开任务详情":"Task details","个整项排队":"tasks queued","项受阻":"blocked","其中":"including","项涉及前置取消，另有":"with cancelled prerequisites and","项涉及前置挂起":"with held prerequisites","需处理含":"Action needed includes","最近诊断":"Last check","队列已变化，以下按当前依赖重算":"Queue changed. Dependencies recalculated","已有候选，等待领取":"Ready for pickup","连续空闲":"Idle streak","开发清单导入失败":"List import failed","开发与验收":"Development and acceptance","项排队中":"queued","项已有开发阶段交付。阶段实现只记录开发进度，整项仍须满足验收前置":"have stage results. Final acceptance still requires all prerequisites","查看这":"View these","已有开发交付":"Stage delivered","等整体验收":"Pending final review","按共同原因分组":"By cause","挂起、待审与异常":"Holds, reviews and issues","等待领取":"Ready for pickup","当前执行":"Running now","任务总表":"Task list","调度与通知":"Dispatch and notifications","本地调度心跳":"Local heartbeat","最近有更新":"Recently updated","需检查":"Check needed","开发清单诊断":"List diagnostics","导入异常":"Import error","暂无提醒":"No alerts","派单记录":"Dispatch history","待投递":"Pending delivery","传输待核对":"Check delivery","暂无待投递":"Nothing pending","条为外部执行结果待核对":"external results to verify","含历史记录":"Includes history","微信与邮件":"WeChat and email","微信受阻":"WeChat blocked","邮件汇总":"Email digest","微信异常":"WeChat error","微信历史回执":"WeChat receipts","无法读取":"Unavailable","转发器超时":"Relay timed out","仅本地保留":"Kept locally","已纳入汇总":"Included in digest","请在微信向原机器人发送「收到测试」，以新回执确认恢复。历史保留项不会补发":"Send the test response in WeChat to confirm recovery. Older items will stay local","邮件已发":"Email sent","邮件待发":"Email pending","监督器":"Supervisor","状态未知":"Unknown status","本轮未报错":"No errors this round","仅表示检查结果":"Check results only","近期队列事件":"Recent events","使用偏好复核":"Preference review","偏好复核":"Preferences","哪些":"Which","还要保留":"should stay","同一场景中，至少两次独立比较都选择了同一个":"At least two independent comparisons in this context favored the same","另一个从未被选中。请先检查它在其他场景的用途":"The alternative was never selected. Check its use elsewhere","本页离线生成。选择会导出一份决定文件，导入原账本并通过复核后才生效":"Generated offline. Choices apply only after importing and reviewing the decision file","暂不处理":"Skip","对比记录":"Comparisons","保留，维持当前设置":"Keep current settings","仅在此场景降优先级，缺少其他匹配时仍可用":"Lower priority here, keep as fallback","在":"In","的所有场景停用，可恢复":"disable for all contexts, reversible","从":"From","移除":"remove","导出决定":"Export decision","确认从":"Confirm removal from","移除后所有场景都不再匹配它。保留本地安装文件与历史记录":"Removal excludes it in all contexts. Local files and history stay intact","输入":"Enter","名称":"name","导出移除申请":"Export removal request","如何处理":"Action","个独立任务选择了":"independent tasks chose","这组比较中没有选过":"Never chosen in these comparisons","喜欢":"Liked","选择了其他候选":"Picked another option","次记录":"records","其他匹配场景":"Other matching contexts","未登记":"Not listed","其他场景中曾获喜欢":"Liked in other contexts","已请求下载决定文件，尚未更改路由":"Decision downloaded. Routing unchanged","个独立任务":"independent tasks","查看并选择":"Review","暂无待复核建议":"No pending suggestions","请逐字输入":"Enter exactly","导入时还需单独确认":"Confirm separately during import","本机巡检记录":"Local checks","本机巡检快照":"Local check snapshot","生成时间":"Generated","触发规则":"Trigger","字符":"characters","指令":"Instructions","队列、执行和通知状态":"Queue, runs and notifications","本机宿主的定时设置与指令":"Local host schedule and instructions","用量记录":"Usage history","领取到完成的耗时":"Claim to completion","已记录 Token":"Tokens recorded","按 Token 显示":"Token usage","每小时已记录 Token":"Tokens per hour","父任务":"Parent task","全部":"All","正在运行":"Running","正在加载":"Loading","本地工作区":"Local workspace","本地工作空间":"Local workspace","独立需求":"Individual requests","独立任务":"Standalone task","未分组":"Ungrouped","本机快照":"Local snapshot","等待执行":"Queued","等待中":"Waiting","任务队列":"Queue","无":"None","已暂停":"Paused","任务名称（可选）":"Task title (optional)","自然语言需求 · 由Codex拆分":"Request · split by Codex","取消原因（会保留记录，依赖项继续阻塞）":"Reason for cancellation (saved, dependent tasks stay blocked)","处理中":"Processing","待确认":"Pending","个阶段":"stages","确认":"Confirm","执行":"Run","任务状态":"Task status","导入失败":"Import failed","提示":"Notice","运行诊断":"Diagnostics","产品交付":"Delivery","暂无数据":"No data","等待确认":"Needs input","待验收":"Pending review","已结束 / 已拆分":"Closed / split","时间":"Time","问题":"Question","队列":"Queue","待执行":"Queued","未开始":"Not started","产品能力":"Capabilities","已通过":"Passed","已实现，等待验收":"Pending acceptance","收件箱":"Inbox","新建任务":"New task","本地":"Local","任务执行":"Task execution","领取":"Claim","继续":"Continue","独立工作":"Independent work","任务已完成":"Task complete","尚无执行结果；排队和拆分不算完成。":"No result yet. Queued and split work is still pending.","为什么日报在等，趋势图能先做？":"Why can the chart start before the daily report?","营业日还需要店长确认。小时汇总已经就绪，可以先画客流趋势。打开":"The store manager needs to confirm the cutoff. Hourly counts are ready, so the chart can start. Open ","正在执行的任务请在当前Codex聊天停止；待核对/失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑。":"Stop active runs in the current Codex chat. Check artifacts before resuming a failed run."},key='always-on.locale',local=location.protocol==='file:',cache=new WeakMap()
 let en=english
 const chars=/[\u3400-\u9fff]/,names=Object.keys(dict).sort((a,b)=>b.length-a.length)
 const pattern=new RegExp(names.map(a=>a.replace(/[.*+?^$()|[\]\\]/g,'\\$&')).join('|'),'g')
 function tr(s){
  if(!s||!chars.test(s))return s
  if(Object.hasOwn(dict,s.trim()))return s.replace(s.trim(),()=>dict[s.trim()])
  let result=s.replace(/(\d+) 个(等待答复|待审核|异常|单独挂起|待复核|待核对|失败|等待额度)(阶段|任务)/g,(_,n,l,k)=>n+' '+dict[k].toLowerCase()+(n==='1'?'':'s')+' ('+dict[l].toLowerCase()+')').replace(pattern,m=>dict[m])
  if(chars.test(result))return s
  return result.replace(/every(\d+)seconds/g,'every $1 seconds').replace(/。/g,'. ').replace(/，/g,', ').replace(/；/g,'. ').replace(/：/g,': ').replaceAll('？','?').replaceAll('（',' (').replaceAll('）',')').replaceAll('、',', ').replace(/\b1 (items|tasks|projects|times|groups|records|events|parent requests)\b/g,(_,w)=>'1 '+w.slice(0,-1)).replace('1 time','once').replace('currentCodexchat. Review/Failed jobs require an artifact check before resuming','Stop active runs in the current Codex chat. Check artifacts before resuming a failed run').replace('Stop active runs in the Stop active','Stop active').replace('Unknown Token','Token count unknown').replace('. including ','. Including ').replace('Harness, Keep','Harness. Keep').replace(/(\d+) mo\b/g,(_,n)=>['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][n]||n).replace(/\s+([.,:!?])/g,'$1')
 }
 function change(el,field){
  const s=field?el.getAttribute(field):el.data
  if(!s)return
  let map=cache.get(el)
  if(!map){if(!chars.test(s))return;map=new Map;cache.set(el,map)}
  const prev=map.get(field),orig=prev?.shown===s?prev.orig:s
  let shown=en?tr(orig):orig
  map.set(field,{orig,shown})
  if(shown!==s){if(field)el.setAttribute(field,shown);else el.data=shown}
 }
 const excluded='[data-project]:not([data-project=""]),script,style,textarea,code,[data-literal],[contenteditable],.task .title,.key,pre:not(.message),.literal,.crumb,svg a[data-task] text:nth-of-type(2),svg a[data-task] text:nth-of-type(3)'
 function apply(root){
  if(!root||!root.isConnected)return
  if(root.nodeType===3){if(root.parentElement&&!root.parentElement.closest(excluded))change(root,'');return}
  if(root.nodeType!==1||root.closest(excluded))return
  if(root.tagName==='OPTION'&&!root.hasAttribute('value'))root.value=root.text
  for(const k of ['placeholder','aria-label','title','alt'])if(root.hasAttribute(k))change(root,k)
  for(const ch of root.childNodes)apply(ch)
 }
 const watch=new MutationObserver(ms=>{for(let m of ms){if(m.type==='childList'){for(const a of m.addedNodes)apply(a)}else apply(m.target)}})
 
    const locale={get english(){return en},tr:s=>en?tr(s):s}
    watch.observe(pane,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder','alt']})
    panel.translate=value=>{
      en=value;pane.lang=en?'en':'zh-CN';window.aoLocale=locale;apply(pane)
    }
    panel.translate(english)
    })()
    
;
const token=panel.token;
;
(()=>{
const by=id=>findId(id), esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const date=t=>t?new Date(t).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}):'暂无记录'
const state={queued:'排队',running:'执行中',held:'单独挂起',needs_review:'待审核',done:'完成',implemented:'开发已实现',failed:'失败',cancelled:'已取消',waiting_quota:'等待额度',waiting_user:'等待答复',planned:'计划',claimed:'已领取',archived:'归档'}
const label=x=>state[x]||x
let group='',filter='blocked', chosen='', current, signature='',manual=false
function tab(){
 if(['#activity','#list','#scrum','#map','#lineage','#github'].includes(location.hash)){location.replace('/projects'+location.hash);return}
 if(location.hash==='#claude')history.replaceState(null,'','#diagnosis')
 const id=location.hash.slice(1), mode=['delivery','development','diagnosis'].includes(id)?id:(id?'development':'diagnosis')
 pane.classList.toggle('diagnostic-mode',mode==='diagnosis')
 for(const a of pane.querySelectorAll('.desk-tabs a')){
   a.classList.toggle('on',a.hash==='#'+mode)
 }
 for(const panel of ['delivery','development','diagnosis'])by(panel).hidden=panel!==mode
 if(mode==='delivery'&&typeof setBoardView==='function')setBoardView(pane.dataset.view||'overview')
}
panel.tab=tab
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
panel.showDiagnosis=paint
})()

;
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
 if(x.freshness==='fresh' && x.interrupted)lines.push(t('上次巡检发现中断，请查看最新任务记录。','The last check detected an interruption. See the latest run history.'))
 if(x.freshness==='fresh' && x.recovery_pending)lines.push(t('上次巡检有待核对的中断任务 · ','Interrupted tasks awaiting review at last check · ')+x.recovery_pending)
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
let snapshot=null,category='',signature='';const $=id=>findId(id);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const lanes=[['accepted','已完成并验收','现有交付已通过对应验收','#47745a'],['partial','已有部分能力','列出能用的部分和剩余缺口','#c49a55'],['unshipped','尚未交付','没有已交付能力，保留后续任务','#9a9d90']];
const runNames={running:'执行中',waiting_quota:'等额度',queued:'等待推进',done:'已验收',needs_review:'待核对',failed:'失败待处理',waiting_user:'等你的选择',held:'暂缓',cancelled:'已取消'};
function link(text,url){const a=el('a',text);a.href=url;return a}function when(t){return t?new Date(t).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}):'未知'}
function stats(board){$('stats').replaceChildren();for(const [key,label,description,color] of lanes){const b=el('button',undefined,'stat'+(category===key?' active':''));b.style.setProperty('--accent',color);b.append(el('b',board.counts[key]),el('span',label),el('small',description));b.onclick=()=>{category=category===key?'':key;render()};$('stats').append(b)}const b=el('button',undefined,'stat');b.append(el('b',board.running),el('span','当前执行中的工作'),el('small','含追加任务 · 与交付状态独立'));b.onclick=()=>navigate('/manage');$('stats').append(b)}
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
panel.showDiagnosis?.(snapshot);$("dxError").textContent="";render();showDispatch(snapshot);$('sync').textContent='上次刷新 '+when(new Date().toISOString())+' · 页面每5秒更新 · '+(snapshot.paused?'队列已暂停':'自动检查周期另行显示在任务台');$('error').textContent='';const h=await fetch('/api/automation-health').then(r=>r.json());if(h.local_inspection){$('health').replaceChildren(...describeLocal(h));return;}$('health').replaceChildren(...['配置：'+h.configuration_status+' · '+(h.interval_minutes?h.interval_minutes+'分钟':'周期未知'),'最近调度尝试：'+when(h.last_scheduler_attempt?.at),'最近执行端巡检：'+when(h.last_agent_checkin),'最近失败：'+(h.last_native_failure?.error_code||'未取得')+' · '+when(h.last_native_failure?.at)].map(v=>el('p',v)))}catch(e){$("dxError").textContent="刷新异常，请检查连接。"+e.message;$('error').textContent=e.message+'；保留已显示内容，可进入任务列表核查。'}}
$('search').oninput=render;$('area').onchange=render;$('reset').onclick=()=>{category='';$('search').value='';$('area').value='';render()};refresh();setInterval(()=>{if(pane.isConnected&&!document.hidden)refresh()},5000);

function showDispatch(s){
 const note=pane.querySelector('#development-list>p')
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
   const pill=findId(dev[1])?.querySelector('li:nth-child('+Number(dev[2])+') .pill')
   if(pill)pill.textContent=badge+(deps.length?' · 等待 '+deps.join('、'):'')
  }
  const cancelled=(t.blocking_ancestors||[]).filter(x=>x.status==='cancelled')
  if(['held','needs_review','failed'].includes(t.status)||cancelled.length)lines.push(badge+' · '+t.title+cancelled.map(x=>'（'+(deps.includes(x.id)?'直接':'间接')+'前置已取消 · '+(rows.find(y=>y.id===x.id)?.title||x.id)+'）').join(''))
 }
 note.style.whiteSpace='pre-line'
 note.textContent=[s.paused?'全局暂停':s.drain_only?'只收尾':current.length?'执行中 · '+current.map(t=>t.title||t.id).join('、'):s.diagnostics?.ready?.length||s.diagnostics?.development?.length?'有可领取工作，请核对派单回执。':rows.some(t=>t.status==='queued')?'排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段。':rows.some(t=>t.status==='waiting_quota')?'等待额度复查。':'无待执行项',...lines].join('\n')
}

;
// Shared dependency canvas for both the project and delivery views.
function mountGraph(snapshot,focusUid=''){
 const $=id=>findId(id)
 let mapScale=1,mapMode=innerWidth>=960&&snapshot.product_board.cards.length<=20?'fit':'readable'
 function svg(tag,attrs,text){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs||{}))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n}
function drawDependencyMap(){const cards=snapshot.product_board.cards,ids=new Set(cards.map(c=>c.id)),tasks=new Map(snapshot.tasks.map(t=>[t.id,t])),levels=new Map(),visiting=new Set();let cycle=false;
 function depsFor(id){try{const raw=tasks.get(id)?.depends_on||[];const list=typeof raw==='string'?JSON.parse(raw):raw;return Array.isArray(list)?list:[]}catch{return []}}
 function depth(id){if(levels.has(id))return levels.get(id);if(visiting.has(id)){cycle=true;return 0}visiting.add(id);let deps=depsFor(id).filter(id=>ids.has(id));const d=deps.length?1+Math.max(...deps.map(depth)):0;visiting.delete(id);levels.set(id,d);return d}
 cards.forEach(c=>depth(c.id));const groups=new Map();for(const c of cards){const d=levels.get(c.id);if(!groups.has(d))groups.set(d,[]);groups.get(d).push(c)}const maxLevel=Math.max(0,...levels.values()),rows=Math.max(1,...[...groups.values()].map(g=>g.length)),width=maxLevel*300+300,height=rows*134+26,positions=new Map();for(const [level,items] of groups)items.forEach((c,row)=>positions.set(c.id,{x:24+level*300,y:20+row*134}));
 const drawing=svg('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'全部产品任务依赖图'}),defs=svg('defs'),marker=svg('marker',{id:'dependency-arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:5,markerHeight:5,orient:'auto-start-reverse'});marker.append(svg('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'#58928b'}));defs.append(marker);drawing.append(defs);
 for(const c of cards){let deps=depsFor(c.id);for(const dep of deps){if(!positions.has(dep))continue;const a=positions.get(dep),b=positions.get(c.id),x=a.x+252,y=a.y+55;drawing.append(svg('path',{d:`M${x},${y} C${x+30},${y} ${b.x-30},${b.y+55} ${b.x},${b.y+55}`,fill:'none',stroke:'#72a59f','stroke-width':1.5,'marker-end':'url(#dependency-arrow)',opacity:.9}))}}
 for(const c of cards){
 const p=positions.get(c.id),x=p.x,y=p.y
 const st=c.execution_status,caption=c.statusText||({cancelled:'已取消',waiting_quota:'等待额度',held:'已挂起',waiting_user:'等答复',needs_review:'待复核',running:'执行中',failed:'异常',planned:'已拆分'}[st])||(c.category==='accepted'?'已完成并验收':c.category==='partial'?'部分实现':'待开始')
 const [bg,border,ink]=st==='cancelled'?['#f8f9fb','#cbd6dd','#607182']:st==='running'?['#e6f0ff','#79a9f4','#1c55bd']:c.category==='accepted'?['#e4f6ed','#86c8af','#076a51']:c.category==='partial'||['held','waiting_user','needs_review','failed','waiting_quota','review'].includes(st)?['#fff3dc','#edbd6d','#97510c']:['#fff','#c8d6de','#526977']
 const a=svg('a',{href:'/manage#'+encodeURIComponent(c.id),'data-task':c.id,'aria-label':c.code+' '+c.title+' '+caption})
 function put(dx,dy,text,size,color,bold=500){a.append(svg('text',{x:x+dx,y:y+dy,fill:color,'font-size':size,'font-weight':bold},text))}
 a.append(svg('title',{},c.code+' · '+c.title+' · '+caption+'\n已有：'+c.ready.join('；')+'\n缺口：'+c.missing.join('；')),svg('rect',{x,y,width:252,height:110,rx:12,fill:bg,stroke:border,'stroke-width':1.45}))
 put(15,23,Array.from(String(c.code)).slice(0,26).join(''),12,ink,650)
 const lines=['']
 for(const token of c.title.match(/[A-Za-z0-9'-]+|./gu)||[]){
  let n=lines.length-1,trial=lines[n]+token
  if(Array.from(trial).reduce((sum,v)=>sum+(v.charCodeAt(0)>255?1:.54),0)>14&&lines[n])lines.push(token.trimStart())
  else lines[n]=trial
 }
 for(let i=0;i<2;i++){put(15,49+i*19,(lines[i]||'')+(i===1&&lines.length>2?'…':''),14.4,'#143648',650);const label=a.lastChild;label.setAttribute('data-literal','');if((lines[i]||'').length>26){label.setAttribute('textLength','217');label.setAttribute('lengthAdjust','spacingAndGlyphs')}}
 a.append(svg('circle',{cx:x+19,cy:y+89,r:3.6,fill:ink}));put(29,93,caption,12,ink,600)
 const count=depsFor(c.id).length
 if(count)put(160,93,'前置 '+count,11.5,'#536575')
 if(c.id===focusUid){a.querySelector('rect').setAttribute('stroke','#00796e');a.querySelector('rect').setAttribute('stroke-width','3')}
 drawing.append(a)
 }
 const viewport=$('mapViewport');viewport.replaceChildren(drawing);const fit=Math.min(1.15,(viewport.clientWidth-18)/width,Math.max(310,window.innerHeight*.64-25)/height);if(mapMode==='fit')mapScale=fit;drawing.setAttribute('width',width*mapScale);drawing.setAttribute('height',height*mapScale);viewport.style.height=Math.min(Math.max(260,height*mapScale+24),Math.max(320,Math.min(600,window.innerHeight*.64)))+'px';$('mapFit').classList.toggle('active',mapMode==='fit');$('mapReadable').classList.toggle('active',mapMode==='readable');$('mapInfo').textContent=cards.length+' 个任务 · '+(cycle?'检测到依赖环，请核对':'箭头表示前置依赖')+' · 点击任务看详情 · '+(mapMode==='fit'?'全图概览':'可滚动阅读')+' · 缩放 '+Math.round(mapScale*100)+'%';if(focusUid&&positions.has(focusUid)){const p=positions.get(focusUid);viewport.scrollLeft=(p.x+126)*mapScale-viewport.clientWidth/2;viewport.scrollTop=(p.y+56)*mapScale-viewport.clientHeight/2;focusUid=''}
}
$('mapZoomIn').onclick=()=>{mapMode='custom';mapScale=Math.min(2.5,(mapScale||1)*1.2);drawDependencyMap()};$('mapZoomOut').onclick=()=>{mapMode='custom';mapScale=Math.max(.25,(mapScale||1)/1.2);drawDependencyMap()};$('mapFit').onclick=()=>{mapMode='fit';drawDependencyMap()};$('mapReadable').onclick=()=>{mapMode='readable';mapScale=1;drawDependencyMap()};
 const view=$('mapViewport')
 let pan=null
 view.onpointerdown=e=>{if(e.pointerType!=='mouse'||e.button!==0||e.target.closest('a'))return;pan=[e.clientX,e.clientY,view.scrollLeft,view.scrollTop];view.setPointerCapture(e.pointerId)}
 view.onpointermove=e=>{if(!pan)return;view.scrollLeft=pan[2]+pan[0]-e.clientX;view.scrollTop=pan[3]+pan[1]-e.clientY}
 view.onpointerup=view.onpointercancel=view.onlostpointercapture=()=>{pan=null}
 drawDependencyMap()
 panel.resize=()=>{if(view.isConnected&&view.clientWidth&&mapMode==='fit')drawDependencyMap()}
}

;
let boardView='overview',viewsSignature=''
function setBoardView(view){
 if(view==='scrum'){navigate('/projects#scrum');return}
 boardView=view;pane.dataset.view=view
 for(const id of ['overview','scrum','map'])$('view-'+id).classList.toggle('active',id===view)
 $('roadmap').hidden=view!=='overview'
 $('mapPanel').hidden=view!=='map'
 pane.querySelector('.board-controls').hidden=view==='map'
 viewsSignature='';renderViews()
}
function renderViews(){
 if(boardView!=='map'||!snapshot?.product_board)return
 const sig=JSON.stringify([snapshot.product_board.cards,snapshot.tasks.map(t=>[t.id,t.depends_on])])
 if(sig===viewsSignature)return
 viewsSignature=sig;mountGraph(snapshot)
}
for(const v of ['overview','scrum','map'])$('view-'+v).onclick=()=>setBoardView(v)
setBoardView('overview')

;panel.enter=()=>{panel.tab();refresh()}

});

factories.set('records',function(panel,pane){
const findId=id=>pane.querySelector('#'+CSS.escape(id))

;(()=>{
const dict={"项目看板":"Project board","活动":"Activity","需求列表":"Requests","关系图":"Dependencies","任务管理":"Task manager","执行记录":"Run history","重新载入":"Reload","全局依赖图":"Dependency map","适合全图":"Fit all","可读尺寸":"Actual size","缩小":"Zoom out","放大":"Zoom in","绿色已完成":"Green · done","蓝色执行中":"Blue · running","橙色待处理":"Amber · attention","灰色待开始":"Gray · pending","把任务排好，关掉网页。需要你做决定时，再回到原任务":"Queue your work, close the tab and come back when a decision is needed","为什么两项排队，只有一项能做":"Why can only one of two jobs start","取消订单导入后，销售统计还要等数据。整理客户名单只需要通讯录，可以先做。打开":"Without the import, sales must wait. Contact cleanup can use the address book. Open","看箭头，到":" and follow the arrows to the ","四列看板":"four-column board","核对具体状态":" to check each task","在全新目录试运行":"Try it in a clean directory","解压后在项目目录启动服务。不要在当前实例的端口重复启动":"Extract the archive and start the service in the project directory. Use an available port","另开一个终端，在相同目录验证任务顺序。演示将英文转换为大写，不调用模型":"In a second terminal, test the job order. The demo converts English text to uppercase without using a model","接入执行器和通知":"Runners and notifications","为可信任务配置外部":"Connect trusted tasks to an external","保持本机服务运行。默认本地收件，微信、飞书、邮件需要分别授权。详细配置见发布包":"Keep the service running. Local inbox by default. Authorize WeChat, Feishu and email separately. See the package","和":"and","目录":"directory","首页本地预览":"Local preview","源码限非商业使用":"Noncommercial use only","待开始":"To do","进行中":"Running","待复核":"In review","完成":"Done","已取消":"Cancelled","挂起":"On hold","已拆分":"Split","等答复":"Needs input","异常":"Error","等额度":"Quota wait","月":"mo","活跃天数":"Active days","活动记录":"Events","已记录":"Recorded","未知":"Unknown","进行中的任务":"In progress","年度活动":"Year in review","按活动次数显示":"Event count","按":"By","显示":"view","少":"Less","多":"More","次活动":"events","次":"times","每小时已记录":"Hourly usage","每小时活动次数":"Hourly events","时":"h","按浏览器本地时间统计队列领取、完成与异常事件":"Claims, completions and errors are grouped by browser time","已授权会话按累计用量去重，统计单次":"Deduplicated authorized session usage, per call","含缓存输入":"Includes cached input","当前无法读取已授权会话用量":"Session usage unavailable","用量来自本地执行记录":"Usage from local runs","无用量时显示未知":"Missing usage is marked unknown","等待前置":"Blocked","前置记录缺失":"Missing prerequisite","无前置":"No prerequisites","关闭":"Close","队列原题":"Original title","登记的父项":"Parent request","直接子项":"Direct children","上游待处理":"Pending upstream","直接前置":"Prerequisites","后续需求":"Downstream","没有登记后续依赖":"No dependent tasks","开发阶段":"Development stages","已实现":"Implemented","阶段进度单列，整项仍按验收状态展示":"Stage progress is separate from final acceptance","在全局依赖图中定位":"Locate on map","打开任务管理":"Open task manager","依赖图":"Map","个大需求":"groups","个子需求":"tasks","等待与复核":"Waiting & review","已结束":"Closed","前置":"Requires","暂无任务":"No tasks","还没有需求":"No requests yet","安排第一项任务":"Add your first task","全部项目":"All projects","查找需求、描述或编号":"Search requests, details or ID","搜索需求":"Search requests","状态":"Status","全部状态":"All statuses","全部展开":"Expand all","全部收起":"Collapse all","个项目":"projects","另有":"plus","条项目总项":"parent requests","共":"Total","条队列记录":"queue entries","个分组":"groups","项任务":"tasks","项总需求":"parent requests","已完成":"Completed","没有符合条件的记录":"No matching entries","按前置关系从左向右排列。项目总项单独统计":"Left to right by dependency. Parent requests counted separately","条前置关系在当前范围外，可切换到全部项目或打开详情":"dependencies outside this view. Open details or select all projects","需求关系图":"Dependencies","执行活动":"Activity","看板":"board","首页":"Home","正在读取":"Loading","本机更新":"Local update","读取失败，请重新载入":"Unable to load. Please reload","全部产品任务依赖图":"Product dependencies","等待额度":"Quota wait","已挂起":"On hold","执行中":"Running","已完成并验收":"Accepted","部分实现":"Partial","已有":"Available","缺口":"Gaps","项":"items","个任务":"tasks","检测到依赖环，请核对":"Dependency cycle detected","箭头表示前置依赖":"Arrows lead to dependent tasks","点击任务看详情":"Select a task for details","全图概览":"Fit all","可滚动阅读":"Scroll to explore","缩放":"Zoom","任务工作台":"Task workspace","工作区":"Workspace","上下文":"Context","需求":"Request","任务":"Task","检查点":"Checkpoint","交付":"Delivery","自动执行按宿主实际配置执行，需应用与额度可用":"Automatic runs require an available host, app and quota","安排任务":"Add task","正在连接本地队列":"Connecting to the local queue","调度与执行状态":"Scheduler and workers","正在读取桌面调度日志":"Reading desktop log","搜索任务名称或原始需求":"Search by title or original request","搜索任务":"Find tasks","筛选状态":"Filter by status","待处理":"Pending","全部记录":"All entries","待核对":"Review","依赖阻塞":"Blocked","暂停队列":"Pause queue","刷新":"Refresh","导出清单":"Export list","导入":"Import","任务详情":"Task details","安排一个目标":"Set a goal","处理方式":"Type","自然语言需求":"Natural language request","由":"via","拆分":"breakdown","明确单项任务":"Single task","任务名称（可选":"Task title (optional","你的需求":"Your request","说清想解决的问题、已有资料和希望拿到的产出即可":"Describe the goal, available materials and desired outcome","取消":"Cancel","保存到队列":"Add to queue","补充你的选择":"Your decision","你的答复":"Your reply","提交答复":"Submit reply","开发中":"In development","数据验收待完成":"Pending data validation","开发完成":"Development complete","等待全量验收":"Pending full review","排队中":"Queued","非完成":"Incomplete","等待上游":"Waiting on upstream","等待你的选择":"Needs input","执行失败":"Failed","已暂缓":"Deferred","已归档":"Archived","队列已暂停":"Queue paused","保存失败":"Save failed","编辑任务":"Edit task","待选择":"Needs input","阻塞":"Blocked","恢复队列":"Resume queue","这个筛选下没有任务":"No tasks match this filter","从一个目标开始":"Start with a goal","点击“安排任务”，直接描述你希望完成的事情":"Select Add task and describe the outcome","所属目标":"Goal","最近更新":"Last updated","已领取":"Claimed","个":"items","目标拆解":"Breakdown","项完成":"done","已拆分表示计划已保存，只有逐项验收后的任务才计入完成":"Split means the plan is saved. Completion requires individual acceptance","前置任务":"Prerequisites","已取消，影响":"Cancelled, affects","直接":"direct","间接":"indirect","上游":"upstream","尚未满足":"not met","最早再次检查":"Next check","尚无可靠额度重置时间；等待执行端核实":"Waiting for the runner to confirm quota reset","需要你的选择":"Your decision is needed","其他答复":"Other answer","邮件已发送，也可在这里作答":"An email was sent. You can reply here too","邮件发送状态待核对，不会重复催问":"Delivery unconfirmed. No repeat request","问题已保存，可直接在此选择":"Question saved. Choose an answer here","最近检查点":"Latest checkpoint","阶段已记录":"Stage saved","副作用状态":"Side effects","原输入与产物哈希已保存":"Input and artifact hashes saved","执行记录与交付":"Runs and deliverables","尚无执行结果；排队和拆分不算完成":"No result yet. Queued and split work is still pending","打开任务":"Open task","打开交付文档":"Open deliverable","已锁定，禁止重复派发":"Locked to prevent duplicate dispatch","原始需求与验收标准":"Original request and acceptance criteria","评价这次交付":"Rate delivery","分环节复盘":"Review stages","编辑":"Edit","复制为新需求":"Duplicate request","副本":"Copy","暂缓":"Defer","恢复排队":"Requeue","取消任务":"Cancel task","取消原因（会保留记录，依赖项继续阻塞":"Reason for cancellation (saved, dependent tasks stay blocked","上移":"Move up","下移":"Move down","归档":"Archive","正在执行的任务请在当前":"Stop active runs in the current","聊天停止；待核对":"chat. Review","失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑":"Failed jobs require an artifact check before resuming","未取得记录":"No records","定时配置":"Scheduled check","分钟":"min","最近桌面调度尝试":"Latest desktop dispatch attempt","最近成功写下的执行端巡检":"Last recorded worker check","最近桌面失败":"Latest desktop error","未取得失败记录":"No errors found","调度触发":"Scheduler wake","模型成功执行":"Successful model call","工作任务完成；模型被额度拦截时，下面的原生日志仍可读取，不依赖模型调用":"Task completion. Logs are available even when model quota is exhausted","最近额度查询":"Last quota check","小时窗口已用":"hour window used","最近调度与失败明细":"Recent dispatches and errors","桌面已尝试触发":"Desktop trigger attempted","本地连接失败":"Local connection failed","查看":"View","已连接":"Connected","更新":"Updated","页面每":"Page refreshes every","秒刷新，自动执行周期另行配置":"seconds. The run schedule is separate","连接中断，编辑内容保留；稍后重试":"Disconnected. Edits preserved. Retrying shortly","需要":"Required","字段":"field","已作为新需求导入":"Imported as new requests","项；未覆盖原执行状态":"items. Existing states preserved","本机私有":"Private · local","回放只展示记录，不执行命令":"Read-only replay. Commands will not run","搜索项目、任务或编号":"Search project, task or ID","正在读取本地记录":"Loading local history","已锁定":"Locked","阶段通过":"Stage passed","已采集":"Captured","待结算":"Pending settlement","工具归档":"Tool archive","条记录":"records","未记录":"Not recorded","历史":"History","暂无执行记录":"No runs yet","任务尚未开始，或此前没有保存执行日志":"No task has started or earlier logs were unavailable","未归属项目":"Unassigned","模型未知":"Unknown model","版本未知":"Unknown version","强度未知":"Unknown effort","耗时未知":"Duration unknown","秒":"s","执行编号":"Run ID","输入与输出":"Input and output","过程回放":"Replay","文件与工具":"Files and tools","对比":"Compare","关联需求":"Related request","输入与":"Input and","快照":"snapshot","任务结果":"Result","非模型原文":"Summary","模型可见输出":"Visible model output","失败原因":"Failure","验收依据":"Acceptance evidence","用量明细":"Usage details","未采集到可见过程，无法回放":"No visible steps recorded","模型调用":"Model calls","用量":"Usage","定位到模型调用":"Jump to call","第":"Step","上一步":"Back","下一步":"Next","文件变更":"File changes","可复用工具":"Reusable tools","个版本":"versions","查看版本和来源":"Versions and sources","同一任务至少需要两条记录才能对比":"Two runs of the same task are required to compare","变更":"Changes","无法读取记录，请检查本机服务":"History unavailable. Check the local service","任务看板":"Task board","本地工作台":"Local workspace","跟踪任务、核对阻塞原因，查看开发与交付进度":"Track work, blockers, development and delivery","任务列表与编辑":"Manage tasks","看板视图":"Board views","开发清单":"Development list","正在读取队列":"Reading queue","产品交付总览":"Delivery overview","能力总览":"Capabilities","任务变化时唤醒，空闲最多等待":"Changes wake the queue. Idle wait up to","秒；页面每":"seconds. Refresh every","秒刷新":"s refresh","能力清单":"Capabilities","卡片直接列出已有能力和缺口；“部分实现”不等于整项已完成":"Each card shows available features and gaps. Partial work still needs acceptance","搜索能力":"Search capabilities","搜索能力或任务":"Search capabilities or tasks","按工作方向筛选":"Filter by area","全部方向":"All areas","重置筛选":"Reset filters","所有任务，一张图":"All tasks in one view","绿色：整项已验收":"Green · accepted","金色：已有部分能力":"Gold · partial","灰色：尚未交付":"Gray · pending","调度与执行记录":"Scheduler and run history","开发实现不自动改变任务验收状态":"Implementation and acceptance are tracked separately","现有交付已通过对应验收":"Accepted against the criteria","已有部分能力":"Partly available","列出能用的部分和剩余缺口":"Available features and gaps","尚未交付":"Not delivered","没有已交付能力，保留后续任务":"No deliveries yet. Follow-up tasks retained","等待推进":"Pending","已验收":"Accepted","失败待处理":"Failure pending","等你的选择":"Needs input","当前执行中的工作":"Current work","含追加任务":"Includes extra tasks","与交付状态独立":"Independent of delivery","资料核验":"Evidence review","个会话":"sessions","历史记录":"History","条":"records","已收到的候选批次":"Candidate batches","批":"batches","查看执行记录":"View run history","候选仍需验收":"Candidates need review","更新时间":"Updated","项产品能力":"capabilities","不含父需求与追加工作":"Excludes parent requests and extra work","已有交付":"Delivered","已经具备":"Available","还差什么":"Remaining","查看交付与执行详情":"Delivery and run details","阶段交付":"Stage delivery","任务记录":"Task history","打开反馈页":"Open feedback","当前筛选下没有任务":"No tasks match","追加工作":"Extra work","独立统计":"Counted separately","上次刷新":"Last refresh","秒更新":"s refresh","自动检查周期另行显示在任务台":"Check schedule in the task manager","配置":"Configuration","周期未知":"Unknown interval","最近调度尝试":"Last dispatch attempt","最近执行端巡检":"Latest worker check","最近失败":"Last failure","未取得":"Unavailable","刷新异常，请检查连接":"Refresh failed. Check connection","保留已显示内容，可进入任务列表核查":"Showing saved data. Open the list to verify","排队":"Queued","待审":"Review","等待":"Waiting","前置已取消":"Prerequisite cancelled","全局暂停":"Paused","只收尾":"Draining","有可领取工作，请核对派单回执":"Work ready. Check dispatch receipts","排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段":"No eligible tasks yet. Check dependencies and stages","等待额度复查":"Waiting for quota check","无待执行项":"No jobs pending","暂无记录":"No records","单独挂起":"On hold","待审核":"Pending review","开发已实现":"Implemented","失败":"Failed","等待答复":"Awaiting reply","计划":"Plan","诊断数据不可用，请打开任务管理核对":"Diagnostics unavailable. Check the task manager","子任务完成":"subtasks complete","个阶段已实现":"stages implemented","整项未验收":"Not accepted","最早复查":"Earliest check","受阻任务":"Blocked tasks","需处理":"Action needed","可领取":"Ready","等待时间":"Waiting for time","全部任务":"All tasks","开发有产物":"Stage delivered","上次执行结果待核实":"Check last result","前置挂起":"Prerequisite on hold","开发阶段待处理":"Stages pending","等待前置完成":"Waiting on prerequisites","父任务不可用":"Parent unavailable","找不到前置":"Missing prerequisite","循环依赖":"Cycle","已预留":"Reserved","未到执行时间":"Not due yet","需检查执行器":"Check runner","开发有产物，仍需整体验收":"Stage delivered. Final acceptance pending","整项任务":"Whole task","仅收尾，不再领取":"Finishing active work only","正在执行":"Running","个整项可领取":"tasks ready","整项待验收":"Acceptance pending","个开发阶段可领取":"stages ready","当前没有可领取的任务":"No tasks ready","当前没有排队任务":"Queue empty","阶段":"Stage","此分类暂无记录":"No records in this group","到时先探测额度，实际恢复后才能接续":"Check quota before resuming","先核对旧执行记录和父任务。更换模型不能解除挂起或审核":"Check the previous run and parent. Switching models does not clear holds or reviews","先核对被取消的前置是否已有替代交付，再决定是否调整依赖":"Check for a replacement deliverable before changing dependencies","核对挂起原因和已有检查点，确认后再恢复":"Check the hold reason and checkpoints before resuming","查看执行结果和回执，由负责人决定是否通过":"Review the result and receipt before accepting","先复核链首的挂起任务。所有必需前置完成后，调度器才会重新判断领取条件":"Review the first hold in the chain. Eligibility is rechecked once prerequisites finish","查看前置状态、执行时间和领取条件":"Check prerequisites, timing and eligibility","阶段状态与整项验收分开记录":"Stage and task statuses are tracked separately","打开任务查看原始要求与交付记录":"Open task to view requirements and deliveries","更新于":"Updated","所属任务":"Parent task","阻塞路径":"Blocking path","从前置到当前任务，每个原因展示一条最短路径":"Shortest path per cause, from prerequisite to task","独立开发阶段":"Independent development","执行结果摘录":"Latest result","打开任务详情":"Task details","个整项排队":"tasks queued","项受阻":"blocked","其中":"including","项涉及前置取消，另有":"with cancelled prerequisites and","项涉及前置挂起":"with held prerequisites","需处理含":"Action needed includes","最近诊断":"Last check","队列已变化，以下按当前依赖重算":"Queue changed. Dependencies recalculated","已有候选，等待领取":"Ready for pickup","连续空闲":"Idle streak","开发清单导入失败":"List import failed","开发与验收":"Development and acceptance","项排队中":"queued","项已有开发阶段交付。阶段实现只记录开发进度，整项仍须满足验收前置":"have stage results. Final acceptance still requires all prerequisites","查看这":"View these","已有开发交付":"Stage delivered","等整体验收":"Pending final review","按共同原因分组":"By cause","挂起、待审与异常":"Holds, reviews and issues","等待领取":"Ready for pickup","当前执行":"Running now","任务总表":"Task list","调度与通知":"Dispatch and notifications","本地调度心跳":"Local heartbeat","最近有更新":"Recently updated","需检查":"Check needed","开发清单诊断":"List diagnostics","导入异常":"Import error","暂无提醒":"No alerts","派单记录":"Dispatch history","待投递":"Pending delivery","传输待核对":"Check delivery","暂无待投递":"Nothing pending","条为外部执行结果待核对":"external results to verify","含历史记录":"Includes history","微信与邮件":"WeChat and email","微信受阻":"WeChat blocked","邮件汇总":"Email digest","微信异常":"WeChat error","微信历史回执":"WeChat receipts","无法读取":"Unavailable","转发器超时":"Relay timed out","仅本地保留":"Kept locally","已纳入汇总":"Included in digest","请在微信向原机器人发送「收到测试」，以新回执确认恢复。历史保留项不会补发":"Send the test response in WeChat to confirm recovery. Older items will stay local","邮件已发":"Email sent","邮件待发":"Email pending","监督器":"Supervisor","状态未知":"Unknown status","本轮未报错":"No errors this round","仅表示检查结果":"Check results only","近期队列事件":"Recent events","使用偏好复核":"Preference review","偏好复核":"Preferences","哪些":"Which","还要保留":"should stay","同一场景中，至少两次独立比较都选择了同一个":"At least two independent comparisons in this context favored the same","另一个从未被选中。请先检查它在其他场景的用途":"The alternative was never selected. Check its use elsewhere","本页离线生成。选择会导出一份决定文件，导入原账本并通过复核后才生效":"Generated offline. Choices apply only after importing and reviewing the decision file","暂不处理":"Skip","对比记录":"Comparisons","保留，维持当前设置":"Keep current settings","仅在此场景降优先级，缺少其他匹配时仍可用":"Lower priority here, keep as fallback","在":"In","的所有场景停用，可恢复":"disable for all contexts, reversible","从":"From","移除":"remove","导出决定":"Export decision","确认从":"Confirm removal from","移除后所有场景都不再匹配它。保留本地安装文件与历史记录":"Removal excludes it in all contexts. Local files and history stay intact","输入":"Enter","名称":"name","导出移除申请":"Export removal request","如何处理":"Action","个独立任务选择了":"independent tasks chose","这组比较中没有选过":"Never chosen in these comparisons","喜欢":"Liked","选择了其他候选":"Picked another option","次记录":"records","其他匹配场景":"Other matching contexts","未登记":"Not listed","其他场景中曾获喜欢":"Liked in other contexts","已请求下载决定文件，尚未更改路由":"Decision downloaded. Routing unchanged","个独立任务":"independent tasks","查看并选择":"Review","暂无待复核建议":"No pending suggestions","请逐字输入":"Enter exactly","导入时还需单独确认":"Confirm separately during import","本机巡检记录":"Local checks","本机巡检快照":"Local check snapshot","生成时间":"Generated","触发规则":"Trigger","字符":"characters","指令":"Instructions","队列、执行和通知状态":"Queue, runs and notifications","本机宿主的定时设置与指令":"Local host schedule and instructions","用量记录":"Usage history","领取到完成的耗时":"Claim to completion","已记录 Token":"Tokens recorded","按 Token 显示":"Token usage","每小时已记录 Token":"Tokens per hour","父任务":"Parent task","全部":"All","正在运行":"Running","正在加载":"Loading","本地工作区":"Local workspace","本地工作空间":"Local workspace","独立需求":"Individual requests","独立任务":"Standalone task","未分组":"Ungrouped","本机快照":"Local snapshot","等待执行":"Queued","等待中":"Waiting","任务队列":"Queue","无":"None","已暂停":"Paused","任务名称（可选）":"Task title (optional)","自然语言需求 · 由Codex拆分":"Request · split by Codex","取消原因（会保留记录，依赖项继续阻塞）":"Reason for cancellation (saved, dependent tasks stay blocked)","处理中":"Processing","待确认":"Pending","个阶段":"stages","确认":"Confirm","执行":"Run","任务状态":"Task status","导入失败":"Import failed","提示":"Notice","运行诊断":"Diagnostics","产品交付":"Delivery","暂无数据":"No data","等待确认":"Needs input","待验收":"Pending review","已结束 / 已拆分":"Closed / split","时间":"Time","问题":"Question","队列":"Queue","待执行":"Queued","未开始":"Not started","产品能力":"Capabilities","已通过":"Passed","已实现，等待验收":"Pending acceptance","收件箱":"Inbox","新建任务":"New task","本地":"Local","任务执行":"Task execution","领取":"Claim","继续":"Continue","独立工作":"Independent work","任务已完成":"Task complete","尚无执行结果；排队和拆分不算完成。":"No result yet. Queued and split work is still pending.","为什么日报在等，趋势图能先做？":"Why can the chart start before the daily report?","营业日还需要店长确认。小时汇总已经就绪，可以先画客流趋势。打开":"The store manager needs to confirm the cutoff. Hourly counts are ready, so the chart can start. Open ","正在执行的任务请在当前Codex聊天停止；待核对/失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑。":"Stop active runs in the current Codex chat. Check artifacts before resuming a failed run."},key='always-on.locale',local=location.protocol==='file:',cache=new WeakMap()
 let en=english
 const chars=/[\u3400-\u9fff]/,names=Object.keys(dict).sort((a,b)=>b.length-a.length)
 const pattern=new RegExp(names.map(a=>a.replace(/[.*+?^$()|[\]\\]/g,'\\$&')).join('|'),'g')
 function tr(s){
  if(!s||!chars.test(s))return s
  if(Object.hasOwn(dict,s.trim()))return s.replace(s.trim(),()=>dict[s.trim()])
  let result=s.replace(/(\d+) 个(等待答复|待审核|异常|单独挂起|待复核|待核对|失败|等待额度)(阶段|任务)/g,(_,n,l,k)=>n+' '+dict[k].toLowerCase()+(n==='1'?'':'s')+' ('+dict[l].toLowerCase()+')').replace(pattern,m=>dict[m])
  if(chars.test(result))return s
  return result.replace(/every(\d+)seconds/g,'every $1 seconds').replace(/。/g,'. ').replace(/，/g,', ').replace(/；/g,'. ').replace(/：/g,': ').replaceAll('？','?').replaceAll('（',' (').replaceAll('）',')').replaceAll('、',', ').replace(/\b1 (items|tasks|projects|times|groups|records|events|parent requests)\b/g,(_,w)=>'1 '+w.slice(0,-1)).replace('1 time','once').replace('currentCodexchat. Review/Failed jobs require an artifact check before resuming','Stop active runs in the current Codex chat. Check artifacts before resuming a failed run').replace('Stop active runs in the Stop active','Stop active').replace('Unknown Token','Token count unknown').replace('. including ','. Including ').replace('Harness, Keep','Harness. Keep').replace(/(\d+) mo\b/g,(_,n)=>['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][n]||n).replace(/\s+([.,:!?])/g,'$1')
 }
 function change(el,field){
  const s=field?el.getAttribute(field):el.data
  if(!s)return
  let map=cache.get(el)
  if(!map){if(!chars.test(s))return;map=new Map;cache.set(el,map)}
  const prev=map.get(field),orig=prev?.shown===s?prev.orig:s
  let shown=en?tr(orig):orig
  map.set(field,{orig,shown})
  if(shown!==s){if(field)el.setAttribute(field,shown);else el.data=shown}
 }
 const excluded='[data-project]:not([data-project=""]),script,style,textarea,code,[data-literal],[contenteditable],.task .title,.key,pre:not(.message),.literal,.crumb,svg a[data-task] text:nth-of-type(2),svg a[data-task] text:nth-of-type(3)'
 function apply(root){
  if(!root||!root.isConnected)return
  if(root.nodeType===3){if(root.parentElement&&!root.parentElement.closest(excluded))change(root,'');return}
  if(root.nodeType!==1||root.closest(excluded))return
  if(root.tagName==='OPTION'&&!root.hasAttribute('value'))root.value=root.text
  for(const k of ['placeholder','aria-label','title','alt'])if(root.hasAttribute(k))change(root,k)
  for(const ch of root.childNodes)apply(ch)
 }
 const watch=new MutationObserver(ms=>{for(let m of ms){if(m.type==='childList'){for(const a of m.addedNodes)apply(a)}else apply(m.target)}})
 
    const locale={get english(){return en},tr:s=>en?tr(s):s}
    watch.observe(pane,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder','alt']})
    panel.translate=value=>{
      en=value;pane.lang=en?'en':'zh-CN';window.aoLocale=locale;apply(pane)
    }
    panel.translate(english)
    })()
    
;

const $=id=>findId(id),add=(p,t,v,c)=>{let e=document.createElement(t);e.textContent=v??'';if(c)e.className=c;p.append(e);return e},btn=(p,v,f,c)=>{let b=add(p,'button',v,c);b.onclick=f;return b}
let rows=[],task='',idx=0,tab=0,other=1
const label={waiting_user:'等答复',queued:'排队中',cancelled:'已取消',held:'已挂起',failed:'失败',planned:'已拆分',running:'执行中 · 已锁定',review:'待复核',needs_review:'待核对',done:'已完成',implemented:'阶段通过',waiting_quota:'等待额度',observed:'已采集',awaiting_commit:'待结算'}
const time=r=>new Date(r.at*1000).toLocaleString('zh-CN',{hour12:false}),title=r=>r.title||(r.agent==='工具归档'?('工具归档 · '+(r.project||r.task)):r.requirement||r.task)
function menu(){
 const m=$('list');m.replaceChildren();let n=0
 for(let k of new Set(rows.map(r=>r.task))){
 let a=rows.filter(r=>r.task===k),r=a[0];if(![k,...a.map(v=>[v.project,title(v),v.id,v.model])].join(' ').toLowerCase().includes($('search').value.toLowerCase()))continue
 let b=btn(m,String(title(r)).slice(0,54),()=>{history.replaceState(null,'','#'+encodeURIComponent(k));task=k;idx=0;tab=r.agent==='工具归档'?2:0;other=1;show()},k===task?'sel':'');add(b,'small',(label[r.state]||r.state)+' · '+a.length+' 条记录');n++}
 $('count').textContent=n+' 项任务'
}
function field(p,k,v){add(p,'h3',k);add(p,'pre',typeof v==='object'&&v?JSON.stringify(v,null,2):v??'未记录')}
function show(){
 menu();const root=$('body');root.replaceChildren();const a=rows.filter(r=>r.task===task).sort((x,y)=>Number(x.agent.startsWith('历史'))-Number(y.agent.startsWith('历史')));if(!a.length){add(root,'h2','暂无执行记录');add(root,'p','任务尚未开始，或此前没有保存执行日志。');return}
 const r=a[idx]||a[0];add(root,'small',(r.project||'未归属项目')+'  /  '+task);add(root,'h2',title(r))
 const sel=(p,i,f)=>{let s=add(p,'select');a.forEach((v,j)=>{let o=add(s,'option',time(v)+' · '+v.agent+' · '+(label[v.state]||v.state));o.value=j});s.value=i;s.onchange=()=>f(+s.value)}
 sel(root,idx,i=>{idx=i;other=i?0:1;show()})
 if(r.agent!=='工具归档')add(root,'div',[label[r.state]||r.state,r.model||'模型未知',r.version||'版本未知',r.effort||'强度未知',(r.tokens??'未知')+' tokens',r.seconds==null?'耗时未知':r.seconds+' 秒'].join('   ·   '),'status')
 add(root,'small','执行编号 '+r.id)
 const tabs=add(root,'div','','row');tabs.id='tabs';['输入与输出','过程回放','文件与工具','对比'].forEach((t,i)=>btn(tabs,t,()=>{tab=i;show()},tab===i?'sel':''))
 const panel=add(root,'div')
 function summary(p,v){field(p,'关联需求',v.requirement);field(p,'输入与 Prompt',v.prompt);field(p,v.agent.includes('快照')||v.agent.includes(' / ')?'任务结果 · 非模型原文':'模型可见输出',v.output);if(v.error)field(p,'失败原因',v.error);field(p,'验收依据',v.acceptance);if(v.usage)field(p,'用量明细',v.usage)}
 if(!tab)summary(panel,r)
 if(tab===1){let events=r.events||[],i=0;if(!events.length){add(panel,'p','未采集到可见过程，无法回放。');return}const bar=add(panel,'div','','row'),frame=add(panel,'div');function play(n){i=Math.max(0,Math.min(n,events.length-1));frame.replaceChildren();field(frame,(i+1)+' / '+events.length+'   '+events[i].kind,events[i])}let calls=events.map((e,j)=>[e,j]).filter(([e])=>e.kind==='模型调用 · 用量');if(calls.length){const jump=add(bar,'select');add(jump,'option','定位到模型调用');calls.forEach(([e,j],n)=>{add(jump,'option','第 '+(n+1)+' 次 · '+(e.data.usage?.total_tokens??'未知')+' tokens').value=j});jump.onchange=()=>{if(jump.selectedIndex)play(+jump.value)}}btn(bar,'← 上一步',()=>play(i-1));btn(bar,'下一步 →',()=>play(i+1));play(0);events.forEach((v,j)=>btn(panel,(j+1)+' '+(v.data?.type||v.kind),()=>play(j)))}
 if(tab===2){field(panel,'文件变更',r.files?.length?r.files:null);add(panel,'h3','可复用工具 · '+(r.tools||[]).length+' 个版本');for(const tool of r.tools||[]){let box=add(panel,'section','','tool');add(box,'b',tool.file);add(box,'div',tool.purpose);let det=add(box,'details');add(det,'summary','查看版本和来源');add(det,'pre',JSON.stringify(tool,null,2))}}
 if(tab===3){if(a.length<2){add(panel,'p','同一任务至少需要两条记录才能对比。');return}sel(panel,other,i=>{other=i;show()});const grid=add(panel,'div','','grid');for(let v of [r,a[other]]){let p=add(grid,'div');add(p,'h3',time(v)+' · '+(v.model||v.agent)+' · '+(v.tokens??'?')+' tokens');summary(p,v);field(p,'变更',v.files)}}
}
async function load(){try{rows=await (await fetch('/journal',{cache:'no-store'})).json();task=decodeURIComponent(location.hash.slice(1))||rows[0]?.task||'';idx=0;tab=rows.find(r=>r.task===task)?.agent==='工具归档'?2:0;show()}catch(e){$('body').textContent='无法读取记录，请检查本机服务。'}}
panel.enter=load;$('refresh').onclick=load;$('search').oninput=menu;load()

});

factories.set('projects',function(panel,pane){
const findId=id=>pane.querySelector('#'+CSS.escape(id))

;(()=>{
const dict={"项目看板":"Project board","活动":"Activity","需求列表":"Requests","关系图":"Dependencies","任务管理":"Task manager","执行记录":"Run history","重新载入":"Reload","全局依赖图":"Dependency map","适合全图":"Fit all","可读尺寸":"Actual size","缩小":"Zoom out","放大":"Zoom in","绿色已完成":"Green · done","蓝色执行中":"Blue · running","橙色待处理":"Amber · attention","灰色待开始":"Gray · pending","把任务排好，关掉网页。需要你做决定时，再回到原任务":"Queue your work, close the tab and come back when a decision is needed","为什么两项排队，只有一项能做":"Why can only one of two jobs start","取消订单导入后，销售统计还要等数据。整理客户名单只需要通讯录，可以先做。打开":"Without the import, sales must wait. Contact cleanup can use the address book. Open","看箭头，到":" and follow the arrows to the ","四列看板":"four-column board","核对具体状态":" to check each task","在全新目录试运行":"Try it in a clean directory","解压后在项目目录启动服务。不要在当前实例的端口重复启动":"Extract the archive and start the service in the project directory. Use an available port","另开一个终端，在相同目录验证任务顺序。演示将英文转换为大写，不调用模型":"In a second terminal, test the job order. The demo converts English text to uppercase without using a model","接入执行器和通知":"Runners and notifications","为可信任务配置外部":"Connect trusted tasks to an external","保持本机服务运行。默认本地收件，微信、飞书、邮件需要分别授权。详细配置见发布包":"Keep the service running. Local inbox by default. Authorize WeChat, Feishu and email separately. See the package","和":"and","目录":"directory","首页本地预览":"Local preview","源码限非商业使用":"Noncommercial use only","待开始":"To do","进行中":"Running","待复核":"In review","完成":"Done","已取消":"Cancelled","挂起":"On hold","已拆分":"Split","等答复":"Needs input","异常":"Error","等额度":"Quota wait","月":"mo","活跃天数":"Active days","活动记录":"Events","已记录":"Recorded","未知":"Unknown","进行中的任务":"In progress","年度活动":"Year in review","按活动次数显示":"Event count","按":"By","显示":"view","少":"Less","多":"More","次活动":"events","次":"times","每小时已记录":"Hourly usage","每小时活动次数":"Hourly events","时":"h","按浏览器本地时间统计队列领取、完成与异常事件":"Claims, completions and errors are grouped by browser time","已授权会话按累计用量去重，统计单次":"Deduplicated authorized session usage, per call","含缓存输入":"Includes cached input","当前无法读取已授权会话用量":"Session usage unavailable","用量来自本地执行记录":"Usage from local runs","无用量时显示未知":"Missing usage is marked unknown","等待前置":"Blocked","前置记录缺失":"Missing prerequisite","无前置":"No prerequisites","关闭":"Close","队列原题":"Original title","登记的父项":"Parent request","直接子项":"Direct children","上游待处理":"Pending upstream","直接前置":"Prerequisites","后续需求":"Downstream","没有登记后续依赖":"No dependent tasks","开发阶段":"Development stages","已实现":"Implemented","阶段进度单列，整项仍按验收状态展示":"Stage progress is separate from final acceptance","在全局依赖图中定位":"Locate on map","打开任务管理":"Open task manager","依赖图":"Map","个大需求":"groups","个子需求":"tasks","等待与复核":"Waiting & review","已结束":"Closed","前置":"Requires","暂无任务":"No tasks","还没有需求":"No requests yet","安排第一项任务":"Add your first task","全部项目":"All projects","查找需求、描述或编号":"Search requests, details or ID","搜索需求":"Search requests","状态":"Status","全部状态":"All statuses","全部展开":"Expand all","全部收起":"Collapse all","个项目":"projects","另有":"plus","条项目总项":"parent requests","共":"Total","条队列记录":"queue entries","个分组":"groups","项任务":"tasks","项总需求":"parent requests","已完成":"Completed","没有符合条件的记录":"No matching entries","按前置关系从左向右排列。项目总项单独统计":"Left to right by dependency. Parent requests counted separately","条前置关系在当前范围外，可切换到全部项目或打开详情":"dependencies outside this view. Open details or select all projects","需求关系图":"Dependencies","执行活动":"Activity","看板":"board","首页":"Home","正在读取":"Loading","本机更新":"Local update","读取失败，请重新载入":"Unable to load. Please reload","全部产品任务依赖图":"Product dependencies","等待额度":"Quota wait","已挂起":"On hold","执行中":"Running","已完成并验收":"Accepted","部分实现":"Partial","已有":"Available","缺口":"Gaps","项":"items","个任务":"tasks","检测到依赖环，请核对":"Dependency cycle detected","箭头表示前置依赖":"Arrows lead to dependent tasks","点击任务看详情":"Select a task for details","全图概览":"Fit all","可滚动阅读":"Scroll to explore","缩放":"Zoom","任务工作台":"Task workspace","工作区":"Workspace","上下文":"Context","需求":"Request","任务":"Task","检查点":"Checkpoint","交付":"Delivery","自动执行按宿主实际配置执行，需应用与额度可用":"Automatic runs require an available host, app and quota","安排任务":"Add task","正在连接本地队列":"Connecting to the local queue","调度与执行状态":"Scheduler and workers","正在读取桌面调度日志":"Reading desktop log","搜索任务名称或原始需求":"Search by title or original request","搜索任务":"Find tasks","筛选状态":"Filter by status","待处理":"Pending","全部记录":"All entries","待核对":"Review","依赖阻塞":"Blocked","暂停队列":"Pause queue","刷新":"Refresh","导出清单":"Export list","导入":"Import","任务详情":"Task details","安排一个目标":"Set a goal","处理方式":"Type","自然语言需求":"Natural language request","由":"via","拆分":"breakdown","明确单项任务":"Single task","任务名称（可选":"Task title (optional","你的需求":"Your request","说清想解决的问题、已有资料和希望拿到的产出即可":"Describe the goal, available materials and desired outcome","取消":"Cancel","保存到队列":"Add to queue","补充你的选择":"Your decision","你的答复":"Your reply","提交答复":"Submit reply","开发中":"In development","数据验收待完成":"Pending data validation","开发完成":"Development complete","等待全量验收":"Pending full review","排队中":"Queued","非完成":"Incomplete","等待上游":"Waiting on upstream","等待你的选择":"Needs input","执行失败":"Failed","已暂缓":"Deferred","已归档":"Archived","队列已暂停":"Queue paused","保存失败":"Save failed","编辑任务":"Edit task","待选择":"Needs input","阻塞":"Blocked","恢复队列":"Resume queue","这个筛选下没有任务":"No tasks match this filter","从一个目标开始":"Start with a goal","点击“安排任务”，直接描述你希望完成的事情":"Select Add task and describe the outcome","所属目标":"Goal","最近更新":"Last updated","已领取":"Claimed","个":"items","目标拆解":"Breakdown","项完成":"done","已拆分表示计划已保存，只有逐项验收后的任务才计入完成":"Split means the plan is saved. Completion requires individual acceptance","前置任务":"Prerequisites","已取消，影响":"Cancelled, affects","直接":"direct","间接":"indirect","上游":"upstream","尚未满足":"not met","最早再次检查":"Next check","尚无可靠额度重置时间；等待执行端核实":"Waiting for the runner to confirm quota reset","需要你的选择":"Your decision is needed","其他答复":"Other answer","邮件已发送，也可在这里作答":"An email was sent. You can reply here too","邮件发送状态待核对，不会重复催问":"Delivery unconfirmed. No repeat request","问题已保存，可直接在此选择":"Question saved. Choose an answer here","最近检查点":"Latest checkpoint","阶段已记录":"Stage saved","副作用状态":"Side effects","原输入与产物哈希已保存":"Input and artifact hashes saved","执行记录与交付":"Runs and deliverables","尚无执行结果；排队和拆分不算完成":"No result yet. Queued and split work is still pending","打开任务":"Open task","打开交付文档":"Open deliverable","已锁定，禁止重复派发":"Locked to prevent duplicate dispatch","原始需求与验收标准":"Original request and acceptance criteria","评价这次交付":"Rate delivery","分环节复盘":"Review stages","编辑":"Edit","复制为新需求":"Duplicate request","副本":"Copy","暂缓":"Defer","恢复排队":"Requeue","取消任务":"Cancel task","取消原因（会保留记录，依赖项继续阻塞":"Reason for cancellation (saved, dependent tasks stay blocked","上移":"Move up","下移":"Move down","归档":"Archive","正在执行的任务请在当前":"Stop active runs in the current","聊天停止；待核对":"chat. Review","失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑":"Failed jobs require an artifact check before resuming","未取得记录":"No records","定时配置":"Scheduled check","分钟":"min","最近桌面调度尝试":"Latest desktop dispatch attempt","最近成功写下的执行端巡检":"Last recorded worker check","最近桌面失败":"Latest desktop error","未取得失败记录":"No errors found","调度触发":"Scheduler wake","模型成功执行":"Successful model call","工作任务完成；模型被额度拦截时，下面的原生日志仍可读取，不依赖模型调用":"Task completion. Logs are available even when model quota is exhausted","最近额度查询":"Last quota check","小时窗口已用":"hour window used","最近调度与失败明细":"Recent dispatches and errors","桌面已尝试触发":"Desktop trigger attempted","本地连接失败":"Local connection failed","查看":"View","已连接":"Connected","更新":"Updated","页面每":"Page refreshes every","秒刷新，自动执行周期另行配置":"seconds. The run schedule is separate","连接中断，编辑内容保留；稍后重试":"Disconnected. Edits preserved. Retrying shortly","需要":"Required","字段":"field","已作为新需求导入":"Imported as new requests","项；未覆盖原执行状态":"items. Existing states preserved","本机私有":"Private · local","回放只展示记录，不执行命令":"Read-only replay. Commands will not run","搜索项目、任务或编号":"Search project, task or ID","正在读取本地记录":"Loading local history","已锁定":"Locked","阶段通过":"Stage passed","已采集":"Captured","待结算":"Pending settlement","工具归档":"Tool archive","条记录":"records","未记录":"Not recorded","历史":"History","暂无执行记录":"No runs yet","任务尚未开始，或此前没有保存执行日志":"No task has started or earlier logs were unavailable","未归属项目":"Unassigned","模型未知":"Unknown model","版本未知":"Unknown version","强度未知":"Unknown effort","耗时未知":"Duration unknown","秒":"s","执行编号":"Run ID","输入与输出":"Input and output","过程回放":"Replay","文件与工具":"Files and tools","对比":"Compare","关联需求":"Related request","输入与":"Input and","快照":"snapshot","任务结果":"Result","非模型原文":"Summary","模型可见输出":"Visible model output","失败原因":"Failure","验收依据":"Acceptance evidence","用量明细":"Usage details","未采集到可见过程，无法回放":"No visible steps recorded","模型调用":"Model calls","用量":"Usage","定位到模型调用":"Jump to call","第":"Step","上一步":"Back","下一步":"Next","文件变更":"File changes","可复用工具":"Reusable tools","个版本":"versions","查看版本和来源":"Versions and sources","同一任务至少需要两条记录才能对比":"Two runs of the same task are required to compare","变更":"Changes","无法读取记录，请检查本机服务":"History unavailable. Check the local service","任务看板":"Task board","本地工作台":"Local workspace","跟踪任务、核对阻塞原因，查看开发与交付进度":"Track work, blockers, development and delivery","任务列表与编辑":"Manage tasks","看板视图":"Board views","开发清单":"Development list","正在读取队列":"Reading queue","产品交付总览":"Delivery overview","能力总览":"Capabilities","任务变化时唤醒，空闲最多等待":"Changes wake the queue. Idle wait up to","秒；页面每":"seconds. Refresh every","秒刷新":"s refresh","能力清单":"Capabilities","卡片直接列出已有能力和缺口；“部分实现”不等于整项已完成":"Each card shows available features and gaps. Partial work still needs acceptance","搜索能力":"Search capabilities","搜索能力或任务":"Search capabilities or tasks","按工作方向筛选":"Filter by area","全部方向":"All areas","重置筛选":"Reset filters","所有任务，一张图":"All tasks in one view","绿色：整项已验收":"Green · accepted","金色：已有部分能力":"Gold · partial","灰色：尚未交付":"Gray · pending","调度与执行记录":"Scheduler and run history","开发实现不自动改变任务验收状态":"Implementation and acceptance are tracked separately","现有交付已通过对应验收":"Accepted against the criteria","已有部分能力":"Partly available","列出能用的部分和剩余缺口":"Available features and gaps","尚未交付":"Not delivered","没有已交付能力，保留后续任务":"No deliveries yet. Follow-up tasks retained","等待推进":"Pending","已验收":"Accepted","失败待处理":"Failure pending","等你的选择":"Needs input","当前执行中的工作":"Current work","含追加任务":"Includes extra tasks","与交付状态独立":"Independent of delivery","资料核验":"Evidence review","个会话":"sessions","历史记录":"History","条":"records","已收到的候选批次":"Candidate batches","批":"batches","查看执行记录":"View run history","候选仍需验收":"Candidates need review","更新时间":"Updated","项产品能力":"capabilities","不含父需求与追加工作":"Excludes parent requests and extra work","已有交付":"Delivered","已经具备":"Available","还差什么":"Remaining","查看交付与执行详情":"Delivery and run details","阶段交付":"Stage delivery","任务记录":"Task history","打开反馈页":"Open feedback","当前筛选下没有任务":"No tasks match","追加工作":"Extra work","独立统计":"Counted separately","上次刷新":"Last refresh","秒更新":"s refresh","自动检查周期另行显示在任务台":"Check schedule in the task manager","配置":"Configuration","周期未知":"Unknown interval","最近调度尝试":"Last dispatch attempt","最近执行端巡检":"Latest worker check","最近失败":"Last failure","未取得":"Unavailable","刷新异常，请检查连接":"Refresh failed. Check connection","保留已显示内容，可进入任务列表核查":"Showing saved data. Open the list to verify","排队":"Queued","待审":"Review","等待":"Waiting","前置已取消":"Prerequisite cancelled","全局暂停":"Paused","只收尾":"Draining","有可领取工作，请核对派单回执":"Work ready. Check dispatch receipts","排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段":"No eligible tasks yet. Check dependencies and stages","等待额度复查":"Waiting for quota check","无待执行项":"No jobs pending","暂无记录":"No records","单独挂起":"On hold","待审核":"Pending review","开发已实现":"Implemented","失败":"Failed","等待答复":"Awaiting reply","计划":"Plan","诊断数据不可用，请打开任务管理核对":"Diagnostics unavailable. Check the task manager","子任务完成":"subtasks complete","个阶段已实现":"stages implemented","整项未验收":"Not accepted","最早复查":"Earliest check","受阻任务":"Blocked tasks","需处理":"Action needed","可领取":"Ready","等待时间":"Waiting for time","全部任务":"All tasks","开发有产物":"Stage delivered","上次执行结果待核实":"Check last result","前置挂起":"Prerequisite on hold","开发阶段待处理":"Stages pending","等待前置完成":"Waiting on prerequisites","父任务不可用":"Parent unavailable","找不到前置":"Missing prerequisite","循环依赖":"Cycle","已预留":"Reserved","未到执行时间":"Not due yet","需检查执行器":"Check runner","开发有产物，仍需整体验收":"Stage delivered. Final acceptance pending","整项任务":"Whole task","仅收尾，不再领取":"Finishing active work only","正在执行":"Running","个整项可领取":"tasks ready","整项待验收":"Acceptance pending","个开发阶段可领取":"stages ready","当前没有可领取的任务":"No tasks ready","当前没有排队任务":"Queue empty","阶段":"Stage","此分类暂无记录":"No records in this group","到时先探测额度，实际恢复后才能接续":"Check quota before resuming","先核对旧执行记录和父任务。更换模型不能解除挂起或审核":"Check the previous run and parent. Switching models does not clear holds or reviews","先核对被取消的前置是否已有替代交付，再决定是否调整依赖":"Check for a replacement deliverable before changing dependencies","核对挂起原因和已有检查点，确认后再恢复":"Check the hold reason and checkpoints before resuming","查看执行结果和回执，由负责人决定是否通过":"Review the result and receipt before accepting","先复核链首的挂起任务。所有必需前置完成后，调度器才会重新判断领取条件":"Review the first hold in the chain. Eligibility is rechecked once prerequisites finish","查看前置状态、执行时间和领取条件":"Check prerequisites, timing and eligibility","阶段状态与整项验收分开记录":"Stage and task statuses are tracked separately","打开任务查看原始要求与交付记录":"Open task to view requirements and deliveries","更新于":"Updated","所属任务":"Parent task","阻塞路径":"Blocking path","从前置到当前任务，每个原因展示一条最短路径":"Shortest path per cause, from prerequisite to task","独立开发阶段":"Independent development","执行结果摘录":"Latest result","打开任务详情":"Task details","个整项排队":"tasks queued","项受阻":"blocked","其中":"including","项涉及前置取消，另有":"with cancelled prerequisites and","项涉及前置挂起":"with held prerequisites","需处理含":"Action needed includes","最近诊断":"Last check","队列已变化，以下按当前依赖重算":"Queue changed. Dependencies recalculated","已有候选，等待领取":"Ready for pickup","连续空闲":"Idle streak","开发清单导入失败":"List import failed","开发与验收":"Development and acceptance","项排队中":"queued","项已有开发阶段交付。阶段实现只记录开发进度，整项仍须满足验收前置":"have stage results. Final acceptance still requires all prerequisites","查看这":"View these","已有开发交付":"Stage delivered","等整体验收":"Pending final review","按共同原因分组":"By cause","挂起、待审与异常":"Holds, reviews and issues","等待领取":"Ready for pickup","当前执行":"Running now","任务总表":"Task list","调度与通知":"Dispatch and notifications","本地调度心跳":"Local heartbeat","最近有更新":"Recently updated","需检查":"Check needed","开发清单诊断":"List diagnostics","导入异常":"Import error","暂无提醒":"No alerts","派单记录":"Dispatch history","待投递":"Pending delivery","传输待核对":"Check delivery","暂无待投递":"Nothing pending","条为外部执行结果待核对":"external results to verify","含历史记录":"Includes history","微信与邮件":"WeChat and email","微信受阻":"WeChat blocked","邮件汇总":"Email digest","微信异常":"WeChat error","微信历史回执":"WeChat receipts","无法读取":"Unavailable","转发器超时":"Relay timed out","仅本地保留":"Kept locally","已纳入汇总":"Included in digest","请在微信向原机器人发送「收到测试」，以新回执确认恢复。历史保留项不会补发":"Send the test response in WeChat to confirm recovery. Older items will stay local","邮件已发":"Email sent","邮件待发":"Email pending","监督器":"Supervisor","状态未知":"Unknown status","本轮未报错":"No errors this round","仅表示检查结果":"Check results only","近期队列事件":"Recent events","使用偏好复核":"Preference review","偏好复核":"Preferences","哪些":"Which","还要保留":"should stay","同一场景中，至少两次独立比较都选择了同一个":"At least two independent comparisons in this context favored the same","另一个从未被选中。请先检查它在其他场景的用途":"The alternative was never selected. Check its use elsewhere","本页离线生成。选择会导出一份决定文件，导入原账本并通过复核后才生效":"Generated offline. Choices apply only after importing and reviewing the decision file","暂不处理":"Skip","对比记录":"Comparisons","保留，维持当前设置":"Keep current settings","仅在此场景降优先级，缺少其他匹配时仍可用":"Lower priority here, keep as fallback","在":"In","的所有场景停用，可恢复":"disable for all contexts, reversible","从":"From","移除":"remove","导出决定":"Export decision","确认从":"Confirm removal from","移除后所有场景都不再匹配它。保留本地安装文件与历史记录":"Removal excludes it in all contexts. Local files and history stay intact","输入":"Enter","名称":"name","导出移除申请":"Export removal request","如何处理":"Action","个独立任务选择了":"independent tasks chose","这组比较中没有选过":"Never chosen in these comparisons","喜欢":"Liked","选择了其他候选":"Picked another option","次记录":"records","其他匹配场景":"Other matching contexts","未登记":"Not listed","其他场景中曾获喜欢":"Liked in other contexts","已请求下载决定文件，尚未更改路由":"Decision downloaded. Routing unchanged","个独立任务":"independent tasks","查看并选择":"Review","暂无待复核建议":"No pending suggestions","请逐字输入":"Enter exactly","导入时还需单独确认":"Confirm separately during import","本机巡检记录":"Local checks","本机巡检快照":"Local check snapshot","生成时间":"Generated","触发规则":"Trigger","字符":"characters","指令":"Instructions","队列、执行和通知状态":"Queue, runs and notifications","本机宿主的定时设置与指令":"Local host schedule and instructions","用量记录":"Usage history","领取到完成的耗时":"Claim to completion","已记录 Token":"Tokens recorded","按 Token 显示":"Token usage","每小时已记录 Token":"Tokens per hour","父任务":"Parent task","全部":"All","正在运行":"Running","正在加载":"Loading","本地工作区":"Local workspace","本地工作空间":"Local workspace","独立需求":"Individual requests","独立任务":"Standalone task","未分组":"Ungrouped","本机快照":"Local snapshot","等待执行":"Queued","等待中":"Waiting","任务队列":"Queue","无":"None","已暂停":"Paused","任务名称（可选）":"Task title (optional)","自然语言需求 · 由Codex拆分":"Request · split by Codex","取消原因（会保留记录，依赖项继续阻塞）":"Reason for cancellation (saved, dependent tasks stay blocked)","处理中":"Processing","待确认":"Pending","个阶段":"stages","确认":"Confirm","执行":"Run","任务状态":"Task status","导入失败":"Import failed","提示":"Notice","运行诊断":"Diagnostics","产品交付":"Delivery","暂无数据":"No data","等待确认":"Needs input","待验收":"Pending review","已结束 / 已拆分":"Closed / split","时间":"Time","问题":"Question","队列":"Queue","待执行":"Queued","未开始":"Not started","产品能力":"Capabilities","已通过":"Passed","已实现，等待验收":"Pending acceptance","收件箱":"Inbox","新建任务":"New task","本地":"Local","任务执行":"Task execution","领取":"Claim","继续":"Continue","独立工作":"Independent work","任务已完成":"Task complete","尚无执行结果；排队和拆分不算完成。":"No result yet. Queued and split work is still pending.","为什么日报在等，趋势图能先做？":"Why can the chart start before the daily report?","营业日还需要店长确认。小时汇总已经就绪，可以先画客流趋势。打开":"The store manager needs to confirm the cutoff. Hourly counts are ready, so the chart can start. Open ","正在执行的任务请在当前Codex聊天停止；待核对/失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑。":"Stop active runs in the current Codex chat. Check artifacts before resuming a failed run."},key='always-on.locale',local=location.protocol==='file:',cache=new WeakMap()
 let en=english
 const chars=/[\u3400-\u9fff]/,names=Object.keys(dict).sort((a,b)=>b.length-a.length)
 const pattern=new RegExp(names.map(a=>a.replace(/[.*+?^$()|[\]\\]/g,'\\$&')).join('|'),'g')
 function tr(s){
  if(!s||!chars.test(s))return s
  if(Object.hasOwn(dict,s.trim()))return s.replace(s.trim(),()=>dict[s.trim()])
  let result=s.replace(/(\d+) 个(等待答复|待审核|异常|单独挂起|待复核|待核对|失败|等待额度)(阶段|任务)/g,(_,n,l,k)=>n+' '+dict[k].toLowerCase()+(n==='1'?'':'s')+' ('+dict[l].toLowerCase()+')').replace(pattern,m=>dict[m])
  if(chars.test(result))return s
  return result.replace(/every(\d+)seconds/g,'every $1 seconds').replace(/。/g,'. ').replace(/，/g,', ').replace(/；/g,'. ').replace(/：/g,': ').replaceAll('？','?').replaceAll('（',' (').replaceAll('）',')').replaceAll('、',', ').replace(/\b1 (items|tasks|projects|times|groups|records|events|parent requests)\b/g,(_,w)=>'1 '+w.slice(0,-1)).replace('1 time','once').replace('currentCodexchat. Review/Failed jobs require an artifact check before resuming','Stop active runs in the current Codex chat. Check artifacts before resuming a failed run').replace('Stop active runs in the Stop active','Stop active').replace('Unknown Token','Token count unknown').replace('. including ','. Including ').replace('Harness, Keep','Harness. Keep').replace(/(\d+) mo\b/g,(_,n)=>['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][n]||n).replace(/\s+([.,:!?])/g,'$1')
 }
 function change(el,field){
  const s=field?el.getAttribute(field):el.data
  if(!s)return
  let map=cache.get(el)
  if(!map){if(!chars.test(s))return;map=new Map;cache.set(el,map)}
  const prev=map.get(field),orig=prev?.shown===s?prev.orig:s
  let shown=en?tr(orig):orig
  map.set(field,{orig,shown})
  if(shown!==s){if(field)el.setAttribute(field,shown);else el.data=shown}
 }
 const excluded='[data-project]:not([data-project=""]),script,style,textarea,code,[data-literal],[contenteditable],.task .title,.key,pre:not(.message),.literal,.crumb,svg a[data-task] text:nth-of-type(2),svg a[data-task] text:nth-of-type(3)'
 function apply(root){
  if(!root||!root.isConnected)return
  if(root.nodeType===3){if(root.parentElement&&!root.parentElement.closest(excluded))change(root,'');return}
  if(root.nodeType!==1||root.closest(excluded))return
  if(root.tagName==='OPTION'&&!root.hasAttribute('value'))root.value=root.text
  for(const k of ['placeholder','aria-label','title','alt'])if(root.hasAttribute(k))change(root,k)
  for(const ch of root.childNodes)apply(ch)
 }
 const watch=new MutationObserver(ms=>{for(let m of ms){if(m.type==='childList'){for(const a of m.addedNodes)apply(a)}else apply(m.target)}})
 
    const locale={get english(){return en},tr:s=>en?tr(s):s}
    watch.observe(pane,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder','alt']})
    panel.translate=value=>{
      en=value;pane.lang=en?'en':'zh-CN';window.aoLocale=locale;apply(pane)
    }
    panel.translate(english)
    })()
    
;
// Shared dependency canvas for both the project and delivery views.
function mountGraph(snapshot,focusUid=''){
 const $=id=>findId(id)
 let mapScale=1,mapMode=innerWidth>=960&&snapshot.product_board.cards.length<=20?'fit':'readable'
 function svg(tag,attrs,text){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs||{}))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n}
function drawDependencyMap(){const cards=snapshot.product_board.cards,ids=new Set(cards.map(c=>c.id)),tasks=new Map(snapshot.tasks.map(t=>[t.id,t])),levels=new Map(),visiting=new Set();let cycle=false;
 function depsFor(id){try{const raw=tasks.get(id)?.depends_on||[];const list=typeof raw==='string'?JSON.parse(raw):raw;return Array.isArray(list)?list:[]}catch{return []}}
 function depth(id){if(levels.has(id))return levels.get(id);if(visiting.has(id)){cycle=true;return 0}visiting.add(id);let deps=depsFor(id).filter(id=>ids.has(id));const d=deps.length?1+Math.max(...deps.map(depth)):0;visiting.delete(id);levels.set(id,d);return d}
 cards.forEach(c=>depth(c.id));const groups=new Map();for(const c of cards){const d=levels.get(c.id);if(!groups.has(d))groups.set(d,[]);groups.get(d).push(c)}const maxLevel=Math.max(0,...levels.values()),rows=Math.max(1,...[...groups.values()].map(g=>g.length)),width=maxLevel*300+300,height=rows*134+26,positions=new Map();for(const [level,items] of groups)items.forEach((c,row)=>positions.set(c.id,{x:24+level*300,y:20+row*134}));
 const drawing=svg('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'全部产品任务依赖图'}),defs=svg('defs'),marker=svg('marker',{id:'dependency-arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:5,markerHeight:5,orient:'auto-start-reverse'});marker.append(svg('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'#58928b'}));defs.append(marker);drawing.append(defs);
 for(const c of cards){let deps=depsFor(c.id);for(const dep of deps){if(!positions.has(dep))continue;const a=positions.get(dep),b=positions.get(c.id),x=a.x+252,y=a.y+55;drawing.append(svg('path',{d:`M${x},${y} C${x+30},${y} ${b.x-30},${b.y+55} ${b.x},${b.y+55}`,fill:'none',stroke:'#72a59f','stroke-width':1.5,'marker-end':'url(#dependency-arrow)',opacity:.9}))}}
 for(const c of cards){
 const p=positions.get(c.id),x=p.x,y=p.y
 const st=c.execution_status,caption=c.statusText||({cancelled:'已取消',waiting_quota:'等待额度',held:'已挂起',waiting_user:'等答复',needs_review:'待复核',running:'执行中',failed:'异常',planned:'已拆分'}[st])||(c.category==='accepted'?'已完成并验收':c.category==='partial'?'部分实现':'待开始')
 const [bg,border,ink]=st==='cancelled'?['#f8f9fb','#cbd6dd','#607182']:st==='running'?['#e6f0ff','#79a9f4','#1c55bd']:c.category==='accepted'?['#e4f6ed','#86c8af','#076a51']:c.category==='partial'||['held','waiting_user','needs_review','failed','waiting_quota','review'].includes(st)?['#fff3dc','#edbd6d','#97510c']:['#fff','#c8d6de','#526977']
 const a=svg('a',{href:'/manage#'+encodeURIComponent(c.id),'data-task':c.id,'aria-label':c.code+' '+c.title+' '+caption})
 function put(dx,dy,text,size,color,bold=500){a.append(svg('text',{x:x+dx,y:y+dy,fill:color,'font-size':size,'font-weight':bold},text))}
 a.append(svg('title',{},c.code+' · '+c.title+' · '+caption+'\n已有：'+c.ready.join('；')+'\n缺口：'+c.missing.join('；')),svg('rect',{x,y,width:252,height:110,rx:12,fill:bg,stroke:border,'stroke-width':1.45}))
 put(15,23,Array.from(String(c.code)).slice(0,26).join(''),12,ink,650)
 const lines=['']
 for(const token of c.title.match(/[A-Za-z0-9'-]+|./gu)||[]){
  let n=lines.length-1,trial=lines[n]+token
  if(Array.from(trial).reduce((sum,v)=>sum+(v.charCodeAt(0)>255?1:.54),0)>14&&lines[n])lines.push(token.trimStart())
  else lines[n]=trial
 }
 for(let i=0;i<2;i++){put(15,49+i*19,(lines[i]||'')+(i===1&&lines.length>2?'…':''),14.4,'#143648',650);const label=a.lastChild;label.setAttribute('data-literal','');if((lines[i]||'').length>26){label.setAttribute('textLength','217');label.setAttribute('lengthAdjust','spacingAndGlyphs')}}
 a.append(svg('circle',{cx:x+19,cy:y+89,r:3.6,fill:ink}));put(29,93,caption,12,ink,600)
 const count=depsFor(c.id).length
 if(count)put(160,93,'前置 '+count,11.5,'#536575')
 if(c.id===focusUid){a.querySelector('rect').setAttribute('stroke','#00796e');a.querySelector('rect').setAttribute('stroke-width','3')}
 drawing.append(a)
 }
 const viewport=$('mapViewport');viewport.replaceChildren(drawing);const fit=Math.min(1.15,(viewport.clientWidth-18)/width,Math.max(310,window.innerHeight*.64-25)/height);if(mapMode==='fit')mapScale=fit;drawing.setAttribute('width',width*mapScale);drawing.setAttribute('height',height*mapScale);viewport.style.height=Math.min(Math.max(260,height*mapScale+24),Math.max(320,Math.min(600,window.innerHeight*.64)))+'px';$('mapFit').classList.toggle('active',mapMode==='fit');$('mapReadable').classList.toggle('active',mapMode==='readable');$('mapInfo').textContent=cards.length+' 个任务 · '+(cycle?'检测到依赖环，请核对':'箭头表示前置依赖')+' · 点击任务看详情 · '+(mapMode==='fit'?'全图概览':'可滚动阅读')+' · 缩放 '+Math.round(mapScale*100)+'%';if(focusUid&&positions.has(focusUid)){const p=positions.get(focusUid);viewport.scrollLeft=(p.x+126)*mapScale-viewport.clientWidth/2;viewport.scrollTop=(p.y+56)*mapScale-viewport.clientHeight/2;focusUid=''}
}
$('mapZoomIn').onclick=()=>{mapMode='custom';mapScale=Math.min(2.5,(mapScale||1)*1.2);drawDependencyMap()};$('mapZoomOut').onclick=()=>{mapMode='custom';mapScale=Math.max(.25,(mapScale||1)/1.2);drawDependencyMap()};$('mapFit').onclick=()=>{mapMode='fit';drawDependencyMap()};$('mapReadable').onclick=()=>{mapMode='readable';mapScale=1;drawDependencyMap()};
 const view=$('mapViewport')
 let pan=null
 view.onpointerdown=e=>{if(e.pointerType!=='mouse'||e.button!==0||e.target.closest('a'))return;pan=[e.clientX,e.clientY,view.scrollLeft,view.scrollTop];view.setPointerCapture(e.pointerId)}
 view.onpointermove=e=>{if(!pan)return;view.scrollLeft=pan[2]+pan[0]-e.clientX;view.scrollTop=pan[3]+pan[1]-e.clientY}
 view.onpointerup=view.onpointercancel=view.onlostpointercapture=()=>{pan=null}
 drawDependencyMap()
 panel.resize=()=>{if(view.isConnected&&view.clientWidth&&mapMode==='fit')drawDependencyMap()}
}

;

const $=s=>pane.querySelector(s),esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'), data={tasks:[],events:[]},day=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-'),num=n=>n.toLocaleString('en-US');
const palette=['#eaf0f4','#c0e9df','#77d0b9','#29a98d','#087565'],states={queued:'待开始',running:'进行中',review:'待复核',done:'完成',cancelled:'已取消',held:'挂起',planned:'已拆分',needs_review:'待复核',waiting_user:'等答复',failed:'异常',waiting_quota:'等额度'};
const lanes=['queued','running','review','done'],lane=t=>['review','held','needs_review','waiting_user','failed','waiting_quota'].includes(t.state)?'review':['cancelled','planned'].includes(t.state)?'done':['queued','running','done'].includes(t.state)?t.state:'review';
let metric='count',chosen=day(new Date()),filter='',query='';
function activity(){
 let grouped={},today=new Date();today.setHours(0,0,0,0);let start=new Date(today);start.setDate(start.getDate()-364-((start.getDay()+6)%7));
 for(let e of data.events){let d=new Date(e.at*1000);if(d<start||d>Date.now())continue;let r=grouped[day(d)]??={count:0,tokens:0,known:0,hours:Array(24).fill(0),hourTokens:Array(24).fill(null)};r.count++;r.hours[d.getHours()]++;if(Number.isFinite(e.tokens)){r.tokens+=e.tokens;r.hourTokens[d.getHours()]+=e.tokens;r.known++}}
 let rows=Object.values(grouped),total=rows.reduce((a,b)=>a+b.tokens,0),peak=Math.max(1,...rows.map(x=>x[metric])),scale=n=>n?Math.min(4,Math.ceil(4*Math.sqrt(n/peak))):0;
 let heat='',m=-1;for(let d=new Date(start);d<=today;d.setDate(d.getDate()+1)){
 if(d.getDay()==1){heat+='<small>'+(m!==d.getMonth()?d.getMonth()+1+'月':'')+'</small>';m=d.getMonth()}
 let k=day(d),r=grouped[k];heat+='<button data-day="'+k+'" aria-label="'+k+'" style="--color:'+palette[scale(r?.[metric])]+'"></button>'}
 let stats=[['活跃天数',rows.length],['活动记录',num(rows.reduce((a,b)=>a+b.count,0))],['已记录 Token',rows.some(x=>x.known)?num(total):'未知'],['进行中的任务',data.tasks.filter(t=>t.state=='running').length]];
 $('#area').innerHTML='<div class="stats">'+stats.map(([k,v])=>'<div class="stat"><span class="hint">'+k+'</span><b>'+v+'</b></div>').join('')+'</div><section><div class="row"><h2>年度活动</h2><span class="space"></span><button id="metric">'+(metric==='count'?'按活动次数显示 ▾':'按 Token 显示 ▾')+'</button></div><div class="scroll"><div id="heat">'+heat+'</div></div><div class="row"><div id="tip"></div><span class="space"></span><div class="legend">少 '+palette.map(c=>'<i style="--color:'+c+'"></i>').join('')+' 多</div></div></section><section><div class="row"><h2 id="daytitle"></h2><span class="space"></span><input type="date" id="date" min="'+day(start)+'" max="'+day(today)+'"></div><div class="scroll"><div id="hours"></div></div></section>';
 function show(k){let r=grouped[k];$('#tip').textContent=k+'　'+(r?.count||0)+' 次活动　'+(r?.known?num(r.tokens):'未知')+' Token';}
 function pick(k){
  if(!k)return
  chosen=k;show(k);$('#date').value=k
  const usage=metric==='tokens',unit=usage?' Token':' 次'
  $('#daytitle').textContent=k+(usage?'　每小时已记录 Token':'　每小时活动次数')
  const hours=grouped[k]?.[usage?'hourTokens':'hours']||Array(24).fill(usage?null:0)
  $('#hours').innerHTML=hours.map((v,i)=>{
    const value=v==null?'未知':num(v)+unit
    const label=v===null?'–':v>9999?num(Math.round(v/1000))+'k':v||''
    return '<div title="'+i+' 时 · '+value+'"><small>'+label+'</small><i style="height:'+Math.round(92*v/Math.max(...hours,1))+'px"></i><small>'+String(i).padStart(2,'0')+'</small></div>'
  }).join('')
  pane.querySelectorAll('[data-day]').forEach(b=>b.setAttribute('aria-current',b.dataset.day==k))}
 $('#metric').onclick=()=>{metric=metric=='count'?'tokens':'count';activity()};$('#date').onchange=e=>pick(e.target.value);pane.querySelectorAll('[data-day]').forEach(b=>{b.onmouseenter=b.onfocus=()=>show(b.dataset.day);b.onmouseleave=()=>show(chosen);b.onclick=()=>pick(b.dataset.day)});pick(chosen);
 $('#foot').textContent='按浏览器本地时间统计队列领取、完成与异常事件。'+(data.mode==='session'?'已授权会话按累计用量去重，统计单次 Token，含缓存输入。':data.mode==='unavailable'?'当前无法读取已授权会话用量。':'用量来自本地执行记录。')+' 无用量时显示未知。'
}
const A=data.tasks, get=id=>A.find(t=>t.id==id),kids=t=>A.filter(a=>a.parent==t.id),next=t=>A.filter(a=>a.pre.includes(t.id)),prev=t=>t.pre.map(get).filter(Boolean);
const uniq=a=>[...new Set(a)],projects=()=>uniq(A.map(t=>t.project)),grouped=a=>uniq(a.filter(t=>!t.root).map(t=>t.group)),pk=t=>esc(t.code),blocked=t=>t.state=='queued'&&t.pre.some(i=>get(i)?.state!='done'),label=t=>blocked(t)?'等待前置':states[t.state]||t.state,pill=t=>'<span class="pill '+(blocked(t)?'blocked':esc(t.state))+'">'+esc(label(t))+'</span>',key=t=>'<span class="key">'+pk(t)+'</span>',short=t=>t.root?t.project:t.title;
let project='', focusUid='', mode='activity', request=0
const box=document.createElement('dialog');box.className='drawer';pane.append(box);box.onclick=e=>{if(e.target==box)box.close()};
function dep(t){return '<button class="dep" data-ao-inspect="'+t.id+'">'+pk(t)+' · <span data-literal>'+esc(short(t))+'</span>　'+esc(label(t))+'</button>'}
function deps(t){return t.pre.length?t.pre.map(i=>get(i)?dep(get(i)):'前置记录缺失').join(''):'<small>无前置</small>'}
function trace(t,fn){let seen=new Set([t.id]),todo=[t],r=[];while(todo.length){for(let n of fn(todo.shift()))if(!seen.has(n.id)){seen.add(n.id);r.push(n);todo.push(n)}}return r}
function inspect(id){
 const t=get(id);if(!t)return;let source=get(t.parent),wait=trace(t,prev).filter(a=>a.state!='done'&&a.state!='queued');
 box.innerHTML='<div class="row">'+key(t)+pill(t)+'<span class="space"></span><button data-close-drawer="">关闭 ×</button></div><h2><span data-literal>'+esc(t.title)+'</span></h2><div class="crumb"><span data-literal>'+esc(t.project+' / '+t.group)+'</span></div><p><span data-literal>'+esc(t.desc)+'</span></p>'+
 (t.original&&t.original!=t.title?'<div class="sub">队列原题　<span data-literal>'+esc(t.original)+'</span></div>':'')+
 (source?'<h3>登记的父项</h3>'+dep(source):'')+
 (kids(t).length?'<h3>直接子项 · '+kids(t).length+'</h3>'+kids(t).map(dep).join(''):'')+
 (blocked(t)&&wait.length?'<h3>上游待处理</h3>'+wait.map(dep).join(''):'')+
 '<h3>直接前置 · '+t.pre.length+'</h3>'+deps(t)+'<h3>后续需求 · '+next(t).length+'</h3>'+(next(t).map(dep).join('')||'<small>没有登记后续依赖</small>')+
 (t.phases?.length?'<h3>开发阶段 · '+t.phases.length+'</h3>'+t.phases.map(p=>'<p><span data-literal>'+esc(p.title)+'</span>　<span class="pill">'+esc(p.state=='implemented'?'已实现':states[p.state]||p.state)+'</span></p>').join('')+'<small>阶段进度单列，整项仍按验收状态展示。</small>':'')+
 '<div class="summaryline"><button id="locate">在全局依赖图中定位</button>　<a id="manageTask">打开任务管理 ↗</a></div>'
 $('#manageTask').href='/manage#'+encodeURIComponent(t.uid)
 $('#locate').onclick=()=>showGraph(t.id)
 if(!box.open)box.showModal()
}
function showGraph(id){box.close();focusUid=get(id).uid;project=get(id).project;filter=query='';if(location.hash==='#lineage')renderTasks();else navigate('/projects#lineage')}
function options(a,v){return a.map(([k,t])=>'<option value="'+esc(k)+'" '+(k==v?'selected':'')+'>'+esc(t)+'</option>').join('')}
function match(t){return (!project||t.project===project)&&(!filter||filter=='blocked'&&blocked(t)||filter==t.state)&&[t.title,t.code,'#'+t.id,t.desc,t.original,t.group,t.project].join(' ').toLowerCase().includes(query.trim().toLowerCase())}
function titleRow(t){return '<div class="leaf">'+key(t)+'<div class="txt"><button class="link" data-ao-inspect="'+t.id+'"><span data-literal>'+esc(t.title)+'</span></button><div class="sub"><span data-literal>'+esc(t.desc)+'</span></div></div>'+pill(t)+'<div class="deps">'+deps(t)+'</div><button class="link go" data-ao-graph="'+t.id+'">依赖图 ↗</button></div>'}
function treeList(a){
 const filtered=query||filter;
 return uniq(a.map(t=>t.project)).map((p,i)=>{
 let all=A.filter(t=>t.project==p),r=all.find(t=>t.root),set=a.filter(t=>t.project==p),leaves=all.filter(t=>!t.root),groups=grouped(set),n=leaves.filter(t=>t.state=='done').length;
 return '<details class="unit" '+(!i||filtered?'open':'')+'><summary><b>'+esc(p)+'</b><span class="sub">'+grouped(all).length+' 个大需求　·　'+leaves.length+' 个子需求</span><span class="space"></span><div class="progressrail"><i style="width:'+100*n/Math.max(1,leaves.length)+'%"></i></div><span class="smooth">完成 '+n+' / '+leaves.length+'</span><button class="link" data-ao-graph="'+(r||set[0]).id+'">依赖图 ↗</button></summary>'+
 (r&&set.includes(r)?'<div class="row" style="padding:12px 20px">'+key(r)+pill(r)+'<button class="link" data-ao-inspect="'+r.id+'">'+esc(r.title)+'</button><span class="sub">'+esc(r.desc)+'</span></div>':'')+
 groups.map((g,j)=>{let m=set.filter(t=>t.group==g&&!t.root),count=leaves.filter(t=>t.group==g).length;
 return '<details class="folder" '+(!j||filtered?'open':'')+'><summary><b>'+esc(g)+'</b><span class="count">'+(m.length==count?count:m.length+' / '+count)+' 个子需求</span><span class="space"></span><span class="sub">'+(m.filter(blocked).length?'等待前置 '+m.filter(blocked).length+'　':'')+'完成 '+m.filter(t=>t.state=='done').length+'</span></summary>'+m.map(titleRow).join('')+'</details>'}).join('')+'</details>'
 }).join('')
}
function scrum(a){
 return '<div class="columns">'+lanes.map((k,j)=>{let items=a.filter(t=>lane(t)==k);if(k==='done')items.sort((a,b)=>Number(a.root)-Number(b.root));
 return '<div class="lane" data-lane="'+k+'"><h2>'+['待开始','进行中','等待与复核','已结束 / 已拆分'][j]+'<span>'+items.length+'</span></h2>'+items.map(t=>'<article data-ao-inspect="'+t.id+'" draggable="'+false+'" data-id="'+t.id+'"><div class="row">'+key(t)+'<span class="space"></span>'+pill(t)+'</div><p><button class="link" data-ao-inspect="'+t.id+'"><span data-literal>'+esc(t.title)+'</span></button></p><div class="sub"><span data-literal>'+esc(t.desc)+'</span></div><small><span data-literal>'+esc((project?'':t.project+' / ')+t.group)+'</span></small><div class="row summaryline"><button class="link" data-ao-graph="'+t.id+'">'+(t.pre.length?'前置 '+esc(t.pre.map(i=>get(i)?.code||'?').join('、')):'无前置')+' ↗</button></div>'+'</article>').join('')+(items.length?'':'<div class="empty">暂无任务</div>')+'</div>'}).join('')+'</div>'
}
function renderTasks(){
 const graph=mode==='lineage'
 if(!A.length){$('#area').innerHTML='<section>还没有需求。<a href="/manage">安排第一项任务 ↗</a></section>';return}
 if(project&&!projects().includes(project))project=''
 $('#area').innerHTML='<div class="toolbar"><div class="branches">'+['',...projects()].map(p=>'<button data-project="'+esc(p)+'" class="'+(project===p?'active':'')+'">'+esc(p||'全部项目')+(p?' <span class="count">'+A.filter(t=>t.project===p&&!t.root).length+'</span>':'')+'</button>').join('')+'</div><div class="row filters"><input type="search" id="query" placeholder="查找需求、描述或编号" aria-label="搜索需求"><select aria-label="状态" id="filter">'+options([['','全部状态'],['blocked','等待前置'],...uniq(A.map(t=>t.state)).map(k=>[k,states[k]||k])],filter)+'</select><span class="space"></span>'+(mode==='list'?'<button id="expand">全部展开</button><button id="collapse">全部收起</button>':'')+'</div></div><p id="total"></p><div id="results"></div>'
 function draw(){
   let arr=A.filter(match),roots=arr.filter(t=>t.root).length,gs=new Set(arr.filter(t=>!t.root).map(t=>JSON.stringify([t.project,t.group])))
   $('#total').textContent=uniq(arr.map(t=>t.project)).length+' 个项目　·　'+gs.size+' 个大需求　·　'+(arr.length-roots)+' 个子需求'+(roots?'　｜　另有 '+roots+' 条项目总项':'')+'　　共 '+arr.length+' 条队列记录'
   const work=arr.filter(t=>!t.root),ok=work.filter(t=>t.state==='done').length
   if(work.length){
     const pct=Math.round(ok/work.length*100)
     $('#total').innerHTML='<span>'+esc(project||'全部项目')+'　·　'+gs.size+' 个分组　·　'+work.length+' 项任务'+(roots?'　·　另有 '+roots+' 项总需求':'')+'</span><span class="progress6"><i style="width:'+pct+'%"></i></span><b>已完成 '+ok+' / '+work.length+'</b>'
   }
   if(!arr.length){$('#results').innerHTML='<div class="empty">没有符合条件的记录</div>';return}
   if(!graph){$('#results').innerHTML=mode==='list'?treeList(arr):scrum(arr);return}
   $('#results').innerHTML=findId('mapTemplate').innerHTML
   const list=arr.filter(t=>!t.root||t.uid===focusUid),items=list.length?list:arr
   const cards=items.map(t=>({id:t.uid,title:t.mapTitle,code:t.code,category:t.category,ready:t.ready,missing:t.missing,statusText:label(t),execution_status:t.state}))
   const tasks=items.map(t=>({id:t.uid,depends_on:JSON.stringify(t.pre.map(i=>get(i)?.uid).filter(Boolean))}))
   const ids=new Set(items.map(t=>t.uid))
   let outside=items.reduce((n,t)=>n+t.pre.filter(i=>!ids.has(get(i)?.uid)).length,0)
   mountGraph({product_board:{cards},tasks},focusUid)
   $('#mapViewport').onclick=e=>{
     const link=e.target.closest('a[data-task]')
     if(!link||e.ctrlKey||e.metaKey||e.shiftKey)return
     const item=items.find(t=>t.uid===link.dataset.task)
     if(item){e.preventDefault();inspect(item.id)}
   }
   $('#foot').textContent='按前置关系从左向右排列。项目总项单独统计。'+(outside?outside+' 条前置关系在当前范围外，可切换到全部项目或打开详情。':'')
 }
 pane.querySelectorAll('[data-project]').forEach(b=>b.onclick=()=>{project=b.dataset.project;focusUid='';renderTasks()})
 if($('#expand'))for(let s of ['expand','collapse'])$('#'+s).onclick=()=>pane.querySelectorAll('#results details').forEach(d=>d.open=s==='expand')
 $('#query').value=query;$('#query').oninput=e=>{query=e.target.value;draw()};$('#filter').onchange=e=>{filter=e.target.value;draw()};draw()
}
async function render(){
 const id=++request
 let route=location.hash.slice(1).split('?')[0]||(location.pathname==='/github'?'github':'activity')
 mode=({map:'lineage',combined:'lineage',graph:'lineage'})[route]||route
 const titles={lineage:'需求关系图',activity:'执行活动',list:'需求列表',scrum:'Scrum 看板',github:'GitHub 首页'}
 if(!Object.hasOwn(titles,mode))mode='activity'
 if(box.open)box.close()
 pane.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.getAttribute('href')==='#'+mode))
 $('#title').textContent=titles[mode]
 $('#foot').textContent='';$('#area').textContent='正在读取…'
 $('#reload').hidden=mode==='github';$('#source').hidden=mode==='github'
 if(mode==='github'){$('#area').replaceChildren($('#guide').content.cloneNode(true));return}
 try{
 const response=await fetch('/api/projects'+(mode==='activity'?'?activity=1':''),{cache:'no-store'})
 if(!response.ok)throw Error()
 const fresh=await response.json()
 if(id!==request)return
 A.splice(0,A.length,...fresh.tasks);data.events=fresh.events||[];data.mode=fresh.mode
 if(mode==='lineage'){
   const key=new URLSearchParams(location.hash.split('?')[1]).get('focus')
   const item=key&&A.find(t=>t.uid===key||t.code===key)
   if(item){project=item.project;focusUid=item.uid;filter=query='';history.replaceState(null,'','#lineage')}
 }
 $('#source').textContent='本机更新 · '+new Date().toLocaleTimeString()
 if(mode==='activity')activity();else renderTasks()
 }catch(e){if(id===request){$('#area').textContent='读取失败，请重新载入。';console.error(e)}}
}
$('#reload').onclick=render;panel.enter=render;panel.leave=()=>{request++};render()

        pane.addEventListener('click',event=>{
          const hit=event.target.closest('[data-close-drawer],[data-open-flat],[data-ao-graph],[data-ao-inspect]')
          if(!hit||event.defaultPrevented)return
          if(hit.hasAttribute('data-close-drawer'))box.close()
          else if(hit.hasAttribute('data-open-flat'))openFlatName(hit)
          else if(hit.dataset.aoGraph){event.preventDefault();showGraph(Number(hit.dataset.aoGraph))}
          else if(hit.dataset.aoInspect&&(!event.target.closest('button')||hit.matches('button'))){
            event.preventDefault();inspect(Number(hit.dataset.aoInspect))
          }
        })
        
});

factories.set('context',function(panel,pane){
const findId=id=>pane.querySelector('#'+CSS.escape(id))

;(()=>{
const dict={"项目看板":"Project board","活动":"Activity","需求列表":"Requests","关系图":"Dependencies","任务管理":"Task manager","执行记录":"Run history","重新载入":"Reload","全局依赖图":"Dependency map","适合全图":"Fit all","可读尺寸":"Actual size","缩小":"Zoom out","放大":"Zoom in","绿色已完成":"Green · done","蓝色执行中":"Blue · running","橙色待处理":"Amber · attention","灰色待开始":"Gray · pending","把任务排好，关掉网页。需要你做决定时，再回到原任务":"Queue your work, close the tab and come back when a decision is needed","为什么两项排队，只有一项能做":"Why can only one of two jobs start","取消订单导入后，销售统计还要等数据。整理客户名单只需要通讯录，可以先做。打开":"Without the import, sales must wait. Contact cleanup can use the address book. Open","看箭头，到":" and follow the arrows to the ","四列看板":"four-column board","核对具体状态":" to check each task","在全新目录试运行":"Try it in a clean directory","解压后在项目目录启动服务。不要在当前实例的端口重复启动":"Extract the archive and start the service in the project directory. Use an available port","另开一个终端，在相同目录验证任务顺序。演示将英文转换为大写，不调用模型":"In a second terminal, test the job order. The demo converts English text to uppercase without using a model","接入执行器和通知":"Runners and notifications","为可信任务配置外部":"Connect trusted tasks to an external","保持本机服务运行。默认本地收件，微信、飞书、邮件需要分别授权。详细配置见发布包":"Keep the service running. Local inbox by default. Authorize WeChat, Feishu and email separately. See the package","和":"and","目录":"directory","首页本地预览":"Local preview","源码限非商业使用":"Noncommercial use only","待开始":"To do","进行中":"Running","待复核":"In review","完成":"Done","已取消":"Cancelled","挂起":"On hold","已拆分":"Split","等答复":"Needs input","异常":"Error","等额度":"Quota wait","月":"mo","活跃天数":"Active days","活动记录":"Events","已记录":"Recorded","未知":"Unknown","进行中的任务":"In progress","年度活动":"Year in review","按活动次数显示":"Event count","按":"By","显示":"view","少":"Less","多":"More","次活动":"events","次":"times","每小时已记录":"Hourly usage","每小时活动次数":"Hourly events","时":"h","按浏览器本地时间统计队列领取、完成与异常事件":"Claims, completions and errors are grouped by browser time","已授权会话按累计用量去重，统计单次":"Deduplicated authorized session usage, per call","含缓存输入":"Includes cached input","当前无法读取已授权会话用量":"Session usage unavailable","用量来自本地执行记录":"Usage from local runs","无用量时显示未知":"Missing usage is marked unknown","等待前置":"Blocked","前置记录缺失":"Missing prerequisite","无前置":"No prerequisites","关闭":"Close","队列原题":"Original title","登记的父项":"Parent request","直接子项":"Direct children","上游待处理":"Pending upstream","直接前置":"Prerequisites","后续需求":"Downstream","没有登记后续依赖":"No dependent tasks","开发阶段":"Development stages","已实现":"Implemented","阶段进度单列，整项仍按验收状态展示":"Stage progress is separate from final acceptance","在全局依赖图中定位":"Locate on map","打开任务管理":"Open task manager","依赖图":"Map","个大需求":"groups","个子需求":"tasks","等待与复核":"Waiting & review","已结束":"Closed","前置":"Requires","暂无任务":"No tasks","还没有需求":"No requests yet","安排第一项任务":"Add your first task","全部项目":"All projects","查找需求、描述或编号":"Search requests, details or ID","搜索需求":"Search requests","状态":"Status","全部状态":"All statuses","全部展开":"Expand all","全部收起":"Collapse all","个项目":"projects","另有":"plus","条项目总项":"parent requests","共":"Total","条队列记录":"queue entries","个分组":"groups","项任务":"tasks","项总需求":"parent requests","已完成":"Completed","没有符合条件的记录":"No matching entries","按前置关系从左向右排列。项目总项单独统计":"Left to right by dependency. Parent requests counted separately","条前置关系在当前范围外，可切换到全部项目或打开详情":"dependencies outside this view. Open details or select all projects","需求关系图":"Dependencies","执行活动":"Activity","看板":"board","首页":"Home","正在读取":"Loading","本机更新":"Local update","读取失败，请重新载入":"Unable to load. Please reload","全部产品任务依赖图":"Product dependencies","等待额度":"Quota wait","已挂起":"On hold","执行中":"Running","已完成并验收":"Accepted","部分实现":"Partial","已有":"Available","缺口":"Gaps","项":"items","个任务":"tasks","检测到依赖环，请核对":"Dependency cycle detected","箭头表示前置依赖":"Arrows lead to dependent tasks","点击任务看详情":"Select a task for details","全图概览":"Fit all","可滚动阅读":"Scroll to explore","缩放":"Zoom","任务工作台":"Task workspace","工作区":"Workspace","上下文":"Context","需求":"Request","任务":"Task","检查点":"Checkpoint","交付":"Delivery","自动执行按宿主实际配置执行，需应用与额度可用":"Automatic runs require an available host, app and quota","安排任务":"Add task","正在连接本地队列":"Connecting to the local queue","调度与执行状态":"Scheduler and workers","正在读取桌面调度日志":"Reading desktop log","搜索任务名称或原始需求":"Search by title or original request","搜索任务":"Find tasks","筛选状态":"Filter by status","待处理":"Pending","全部记录":"All entries","待核对":"Review","依赖阻塞":"Blocked","暂停队列":"Pause queue","刷新":"Refresh","导出清单":"Export list","导入":"Import","任务详情":"Task details","安排一个目标":"Set a goal","处理方式":"Type","自然语言需求":"Natural language request","由":"via","拆分":"breakdown","明确单项任务":"Single task","任务名称（可选":"Task title (optional","你的需求":"Your request","说清想解决的问题、已有资料和希望拿到的产出即可":"Describe the goal, available materials and desired outcome","取消":"Cancel","保存到队列":"Add to queue","补充你的选择":"Your decision","你的答复":"Your reply","提交答复":"Submit reply","开发中":"In development","数据验收待完成":"Pending data validation","开发完成":"Development complete","等待全量验收":"Pending full review","排队中":"Queued","非完成":"Incomplete","等待上游":"Waiting on upstream","等待你的选择":"Needs input","执行失败":"Failed","已暂缓":"Deferred","已归档":"Archived","队列已暂停":"Queue paused","保存失败":"Save failed","编辑任务":"Edit task","待选择":"Needs input","阻塞":"Blocked","恢复队列":"Resume queue","这个筛选下没有任务":"No tasks match this filter","从一个目标开始":"Start with a goal","点击“安排任务”，直接描述你希望完成的事情":"Select Add task and describe the outcome","所属目标":"Goal","最近更新":"Last updated","已领取":"Claimed","个":"items","目标拆解":"Breakdown","项完成":"done","已拆分表示计划已保存，只有逐项验收后的任务才计入完成":"Split means the plan is saved. Completion requires individual acceptance","前置任务":"Prerequisites","已取消，影响":"Cancelled, affects","直接":"direct","间接":"indirect","上游":"upstream","尚未满足":"not met","最早再次检查":"Next check","尚无可靠额度重置时间；等待执行端核实":"Waiting for the runner to confirm quota reset","需要你的选择":"Your decision is needed","其他答复":"Other answer","邮件已发送，也可在这里作答":"An email was sent. You can reply here too","邮件发送状态待核对，不会重复催问":"Delivery unconfirmed. No repeat request","问题已保存，可直接在此选择":"Question saved. Choose an answer here","最近检查点":"Latest checkpoint","阶段已记录":"Stage saved","副作用状态":"Side effects","原输入与产物哈希已保存":"Input and artifact hashes saved","执行记录与交付":"Runs and deliverables","尚无执行结果；排队和拆分不算完成":"No result yet. Queued and split work is still pending","打开任务":"Open task","打开交付文档":"Open deliverable","已锁定，禁止重复派发":"Locked to prevent duplicate dispatch","原始需求与验收标准":"Original request and acceptance criteria","评价这次交付":"Rate delivery","分环节复盘":"Review stages","编辑":"Edit","复制为新需求":"Duplicate request","副本":"Copy","暂缓":"Defer","恢复排队":"Requeue","取消任务":"Cancel task","取消原因（会保留记录，依赖项继续阻塞":"Reason for cancellation (saved, dependent tasks stay blocked","上移":"Move up","下移":"Move down","归档":"Archive","正在执行的任务请在当前":"Stop active runs in the current","聊天停止；待核对":"chat. Review","失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑":"Failed jobs require an artifact check before resuming","未取得记录":"No records","定时配置":"Scheduled check","分钟":"min","最近桌面调度尝试":"Latest desktop dispatch attempt","最近成功写下的执行端巡检":"Last recorded worker check","最近桌面失败":"Latest desktop error","未取得失败记录":"No errors found","调度触发":"Scheduler wake","模型成功执行":"Successful model call","工作任务完成；模型被额度拦截时，下面的原生日志仍可读取，不依赖模型调用":"Task completion. Logs are available even when model quota is exhausted","最近额度查询":"Last quota check","小时窗口已用":"hour window used","最近调度与失败明细":"Recent dispatches and errors","桌面已尝试触发":"Desktop trigger attempted","本地连接失败":"Local connection failed","查看":"View","已连接":"Connected","更新":"Updated","页面每":"Page refreshes every","秒刷新，自动执行周期另行配置":"seconds. The run schedule is separate","连接中断，编辑内容保留；稍后重试":"Disconnected. Edits preserved. Retrying shortly","需要":"Required","字段":"field","已作为新需求导入":"Imported as new requests","项；未覆盖原执行状态":"items. Existing states preserved","本机私有":"Private · local","回放只展示记录，不执行命令":"Read-only replay. Commands will not run","搜索项目、任务或编号":"Search project, task or ID","正在读取本地记录":"Loading local history","已锁定":"Locked","阶段通过":"Stage passed","已采集":"Captured","待结算":"Pending settlement","工具归档":"Tool archive","条记录":"records","未记录":"Not recorded","历史":"History","暂无执行记录":"No runs yet","任务尚未开始，或此前没有保存执行日志":"No task has started or earlier logs were unavailable","未归属项目":"Unassigned","模型未知":"Unknown model","版本未知":"Unknown version","强度未知":"Unknown effort","耗时未知":"Duration unknown","秒":"s","执行编号":"Run ID","输入与输出":"Input and output","过程回放":"Replay","文件与工具":"Files and tools","对比":"Compare","关联需求":"Related request","输入与":"Input and","快照":"snapshot","任务结果":"Result","非模型原文":"Summary","模型可见输出":"Visible model output","失败原因":"Failure","验收依据":"Acceptance evidence","用量明细":"Usage details","未采集到可见过程，无法回放":"No visible steps recorded","模型调用":"Model calls","用量":"Usage","定位到模型调用":"Jump to call","第":"Step","上一步":"Back","下一步":"Next","文件变更":"File changes","可复用工具":"Reusable tools","个版本":"versions","查看版本和来源":"Versions and sources","同一任务至少需要两条记录才能对比":"Two runs of the same task are required to compare","变更":"Changes","无法读取记录，请检查本机服务":"History unavailable. Check the local service","任务看板":"Task board","本地工作台":"Local workspace","跟踪任务、核对阻塞原因，查看开发与交付进度":"Track work, blockers, development and delivery","任务列表与编辑":"Manage tasks","看板视图":"Board views","开发清单":"Development list","正在读取队列":"Reading queue","产品交付总览":"Delivery overview","能力总览":"Capabilities","任务变化时唤醒，空闲最多等待":"Changes wake the queue. Idle wait up to","秒；页面每":"seconds. Refresh every","秒刷新":"s refresh","能力清单":"Capabilities","卡片直接列出已有能力和缺口；“部分实现”不等于整项已完成":"Each card shows available features and gaps. Partial work still needs acceptance","搜索能力":"Search capabilities","搜索能力或任务":"Search capabilities or tasks","按工作方向筛选":"Filter by area","全部方向":"All areas","重置筛选":"Reset filters","所有任务，一张图":"All tasks in one view","绿色：整项已验收":"Green · accepted","金色：已有部分能力":"Gold · partial","灰色：尚未交付":"Gray · pending","调度与执行记录":"Scheduler and run history","开发实现不自动改变任务验收状态":"Implementation and acceptance are tracked separately","现有交付已通过对应验收":"Accepted against the criteria","已有部分能力":"Partly available","列出能用的部分和剩余缺口":"Available features and gaps","尚未交付":"Not delivered","没有已交付能力，保留后续任务":"No deliveries yet. Follow-up tasks retained","等待推进":"Pending","已验收":"Accepted","失败待处理":"Failure pending","等你的选择":"Needs input","当前执行中的工作":"Current work","含追加任务":"Includes extra tasks","与交付状态独立":"Independent of delivery","资料核验":"Evidence review","个会话":"sessions","历史记录":"History","条":"records","已收到的候选批次":"Candidate batches","批":"batches","查看执行记录":"View run history","候选仍需验收":"Candidates need review","更新时间":"Updated","项产品能力":"capabilities","不含父需求与追加工作":"Excludes parent requests and extra work","已有交付":"Delivered","已经具备":"Available","还差什么":"Remaining","查看交付与执行详情":"Delivery and run details","阶段交付":"Stage delivery","任务记录":"Task history","打开反馈页":"Open feedback","当前筛选下没有任务":"No tasks match","追加工作":"Extra work","独立统计":"Counted separately","上次刷新":"Last refresh","秒更新":"s refresh","自动检查周期另行显示在任务台":"Check schedule in the task manager","配置":"Configuration","周期未知":"Unknown interval","最近调度尝试":"Last dispatch attempt","最近执行端巡检":"Latest worker check","最近失败":"Last failure","未取得":"Unavailable","刷新异常，请检查连接":"Refresh failed. Check connection","保留已显示内容，可进入任务列表核查":"Showing saved data. Open the list to verify","排队":"Queued","待审":"Review","等待":"Waiting","前置已取消":"Prerequisite cancelled","全局暂停":"Paused","只收尾":"Draining","有可领取工作，请核对派单回执":"Work ready. Check dispatch receipts","排队任务暂未满足领取条件，查看运行诊断中的前置和开发阶段":"No eligible tasks yet. Check dependencies and stages","等待额度复查":"Waiting for quota check","无待执行项":"No jobs pending","暂无记录":"No records","单独挂起":"On hold","待审核":"Pending review","开发已实现":"Implemented","失败":"Failed","等待答复":"Awaiting reply","计划":"Plan","诊断数据不可用，请打开任务管理核对":"Diagnostics unavailable. Check the task manager","子任务完成":"subtasks complete","个阶段已实现":"stages implemented","整项未验收":"Not accepted","最早复查":"Earliest check","受阻任务":"Blocked tasks","需处理":"Action needed","可领取":"Ready","等待时间":"Waiting for time","全部任务":"All tasks","开发有产物":"Stage delivered","上次执行结果待核实":"Check last result","前置挂起":"Prerequisite on hold","开发阶段待处理":"Stages pending","等待前置完成":"Waiting on prerequisites","父任务不可用":"Parent unavailable","找不到前置":"Missing prerequisite","循环依赖":"Cycle","已预留":"Reserved","未到执行时间":"Not due yet","需检查执行器":"Check runner","开发有产物，仍需整体验收":"Stage delivered. Final acceptance pending","整项任务":"Whole task","仅收尾，不再领取":"Finishing active work only","正在执行":"Running","个整项可领取":"tasks ready","整项待验收":"Acceptance pending","个开发阶段可领取":"stages ready","当前没有可领取的任务":"No tasks ready","当前没有排队任务":"Queue empty","阶段":"Stage","此分类暂无记录":"No records in this group","到时先探测额度，实际恢复后才能接续":"Check quota before resuming","先核对旧执行记录和父任务。更换模型不能解除挂起或审核":"Check the previous run and parent. Switching models does not clear holds or reviews","先核对被取消的前置是否已有替代交付，再决定是否调整依赖":"Check for a replacement deliverable before changing dependencies","核对挂起原因和已有检查点，确认后再恢复":"Check the hold reason and checkpoints before resuming","查看执行结果和回执，由负责人决定是否通过":"Review the result and receipt before accepting","先复核链首的挂起任务。所有必需前置完成后，调度器才会重新判断领取条件":"Review the first hold in the chain. Eligibility is rechecked once prerequisites finish","查看前置状态、执行时间和领取条件":"Check prerequisites, timing and eligibility","阶段状态与整项验收分开记录":"Stage and task statuses are tracked separately","打开任务查看原始要求与交付记录":"Open task to view requirements and deliveries","更新于":"Updated","所属任务":"Parent task","阻塞路径":"Blocking path","从前置到当前任务，每个原因展示一条最短路径":"Shortest path per cause, from prerequisite to task","独立开发阶段":"Independent development","执行结果摘录":"Latest result","打开任务详情":"Task details","个整项排队":"tasks queued","项受阻":"blocked","其中":"including","项涉及前置取消，另有":"with cancelled prerequisites and","项涉及前置挂起":"with held prerequisites","需处理含":"Action needed includes","最近诊断":"Last check","队列已变化，以下按当前依赖重算":"Queue changed. Dependencies recalculated","已有候选，等待领取":"Ready for pickup","连续空闲":"Idle streak","开发清单导入失败":"List import failed","开发与验收":"Development and acceptance","项排队中":"queued","项已有开发阶段交付。阶段实现只记录开发进度，整项仍须满足验收前置":"have stage results. Final acceptance still requires all prerequisites","查看这":"View these","已有开发交付":"Stage delivered","等整体验收":"Pending final review","按共同原因分组":"By cause","挂起、待审与异常":"Holds, reviews and issues","等待领取":"Ready for pickup","当前执行":"Running now","任务总表":"Task list","调度与通知":"Dispatch and notifications","本地调度心跳":"Local heartbeat","最近有更新":"Recently updated","需检查":"Check needed","开发清单诊断":"List diagnostics","导入异常":"Import error","暂无提醒":"No alerts","派单记录":"Dispatch history","待投递":"Pending delivery","传输待核对":"Check delivery","暂无待投递":"Nothing pending","条为外部执行结果待核对":"external results to verify","含历史记录":"Includes history","微信与邮件":"WeChat and email","微信受阻":"WeChat blocked","邮件汇总":"Email digest","微信异常":"WeChat error","微信历史回执":"WeChat receipts","无法读取":"Unavailable","转发器超时":"Relay timed out","仅本地保留":"Kept locally","已纳入汇总":"Included in digest","请在微信向原机器人发送「收到测试」，以新回执确认恢复。历史保留项不会补发":"Send the test response in WeChat to confirm recovery. Older items will stay local","邮件已发":"Email sent","邮件待发":"Email pending","监督器":"Supervisor","状态未知":"Unknown status","本轮未报错":"No errors this round","仅表示检查结果":"Check results only","近期队列事件":"Recent events","使用偏好复核":"Preference review","偏好复核":"Preferences","哪些":"Which","还要保留":"should stay","同一场景中，至少两次独立比较都选择了同一个":"At least two independent comparisons in this context favored the same","另一个从未被选中。请先检查它在其他场景的用途":"The alternative was never selected. Check its use elsewhere","本页离线生成。选择会导出一份决定文件，导入原账本并通过复核后才生效":"Generated offline. Choices apply only after importing and reviewing the decision file","暂不处理":"Skip","对比记录":"Comparisons","保留，维持当前设置":"Keep current settings","仅在此场景降优先级，缺少其他匹配时仍可用":"Lower priority here, keep as fallback","在":"In","的所有场景停用，可恢复":"disable for all contexts, reversible","从":"From","移除":"remove","导出决定":"Export decision","确认从":"Confirm removal from","移除后所有场景都不再匹配它。保留本地安装文件与历史记录":"Removal excludes it in all contexts. Local files and history stay intact","输入":"Enter","名称":"name","导出移除申请":"Export removal request","如何处理":"Action","个独立任务选择了":"independent tasks chose","这组比较中没有选过":"Never chosen in these comparisons","喜欢":"Liked","选择了其他候选":"Picked another option","次记录":"records","其他匹配场景":"Other matching contexts","未登记":"Not listed","其他场景中曾获喜欢":"Liked in other contexts","已请求下载决定文件，尚未更改路由":"Decision downloaded. Routing unchanged","个独立任务":"independent tasks","查看并选择":"Review","暂无待复核建议":"No pending suggestions","请逐字输入":"Enter exactly","导入时还需单独确认":"Confirm separately during import","本机巡检记录":"Local checks","本机巡检快照":"Local check snapshot","生成时间":"Generated","触发规则":"Trigger","字符":"characters","指令":"Instructions","队列、执行和通知状态":"Queue, runs and notifications","本机宿主的定时设置与指令":"Local host schedule and instructions","用量记录":"Usage history","领取到完成的耗时":"Claim to completion","已记录 Token":"Tokens recorded","按 Token 显示":"Token usage","每小时已记录 Token":"Tokens per hour","父任务":"Parent task","全部":"All","正在运行":"Running","正在加载":"Loading","本地工作区":"Local workspace","本地工作空间":"Local workspace","独立需求":"Individual requests","独立任务":"Standalone task","未分组":"Ungrouped","本机快照":"Local snapshot","等待执行":"Queued","等待中":"Waiting","任务队列":"Queue","无":"None","已暂停":"Paused","任务名称（可选）":"Task title (optional)","自然语言需求 · 由Codex拆分":"Request · split by Codex","取消原因（会保留记录，依赖项继续阻塞）":"Reason for cancellation (saved, dependent tasks stay blocked)","处理中":"Processing","待确认":"Pending","个阶段":"stages","确认":"Confirm","执行":"Run","任务状态":"Task status","导入失败":"Import failed","提示":"Notice","运行诊断":"Diagnostics","产品交付":"Delivery","暂无数据":"No data","等待确认":"Needs input","待验收":"Pending review","已结束 / 已拆分":"Closed / split","时间":"Time","问题":"Question","队列":"Queue","待执行":"Queued","未开始":"Not started","产品能力":"Capabilities","已通过":"Passed","已实现，等待验收":"Pending acceptance","收件箱":"Inbox","新建任务":"New task","本地":"Local","任务执行":"Task execution","领取":"Claim","继续":"Continue","独立工作":"Independent work","任务已完成":"Task complete","尚无执行结果；排队和拆分不算完成。":"No result yet. Queued and split work is still pending.","为什么日报在等，趋势图能先做？":"Why can the chart start before the daily report?","营业日还需要店长确认。小时汇总已经就绪，可以先画客流趋势。打开":"The store manager needs to confirm the cutoff. Hourly counts are ready, so the chart can start. Open ","正在执行的任务请在当前Codex聊天停止；待核对/失败任务由执行端检查实际产物后显式接续，这里不提供盲目重跑。":"Stop active runs in the current Codex chat. Check artifacts before resuming a failed run."},key='always-on.locale',local=location.protocol==='file:',cache=new WeakMap()
 let en=english
 const chars=/[\u3400-\u9fff]/,names=Object.keys(dict).sort((a,b)=>b.length-a.length)
 const pattern=new RegExp(names.map(a=>a.replace(/[.*+?^$()|[\]\\]/g,'\\$&')).join('|'),'g')
 function tr(s){
  if(!s||!chars.test(s))return s
  if(Object.hasOwn(dict,s.trim()))return s.replace(s.trim(),()=>dict[s.trim()])
  let result=s.replace(/(\d+) 个(等待答复|待审核|异常|单独挂起|待复核|待核对|失败|等待额度)(阶段|任务)/g,(_,n,l,k)=>n+' '+dict[k].toLowerCase()+(n==='1'?'':'s')+' ('+dict[l].toLowerCase()+')').replace(pattern,m=>dict[m])
  if(chars.test(result))return s
  return result.replace(/every(\d+)seconds/g,'every $1 seconds').replace(/。/g,'. ').replace(/，/g,', ').replace(/；/g,'. ').replace(/：/g,': ').replaceAll('？','?').replaceAll('（',' (').replaceAll('）',')').replaceAll('、',', ').replace(/\b1 (items|tasks|projects|times|groups|records|events|parent requests)\b/g,(_,w)=>'1 '+w.slice(0,-1)).replace('1 time','once').replace('currentCodexchat. Review/Failed jobs require an artifact check before resuming','Stop active runs in the current Codex chat. Check artifacts before resuming a failed run').replace('Stop active runs in the Stop active','Stop active').replace('Unknown Token','Token count unknown').replace('. including ','. Including ').replace('Harness, Keep','Harness. Keep').replace(/(\d+) mo\b/g,(_,n)=>['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][n]||n).replace(/\s+([.,:!?])/g,'$1')
 }
 function change(el,field){
  const s=field?el.getAttribute(field):el.data
  if(!s)return
  let map=cache.get(el)
  if(!map){if(!chars.test(s))return;map=new Map;cache.set(el,map)}
  const prev=map.get(field),orig=prev?.shown===s?prev.orig:s
  let shown=en?tr(orig):orig
  map.set(field,{orig,shown})
  if(shown!==s){if(field)el.setAttribute(field,shown);else el.data=shown}
 }
 const excluded='[data-project]:not([data-project=""]),script,style,textarea,code,[data-literal],[contenteditable],.task .title,.key,pre:not(.message),.literal,.crumb,svg a[data-task] text:nth-of-type(2),svg a[data-task] text:nth-of-type(3)'
 function apply(root){
  if(!root||!root.isConnected)return
  if(root.nodeType===3){if(root.parentElement&&!root.parentElement.closest(excluded))change(root,'');return}
  if(root.nodeType!==1||root.closest(excluded))return
  if(root.tagName==='OPTION'&&!root.hasAttribute('value'))root.value=root.text
  for(const k of ['placeholder','aria-label','title','alt'])if(root.hasAttribute(k))change(root,k)
  for(const ch of root.childNodes)apply(ch)
 }
 const watch=new MutationObserver(ms=>{for(let m of ms){if(m.type==='childList'){for(const a of m.addedNodes)apply(a)}else apply(m.target)}})
 
    const locale={get english(){return en},tr:s=>en?tr(s):s}
    watch.observe(pane,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder','alt']})
    panel.translate=value=>{
      en=value;pane.lang=en?'en':'zh-CN';window.aoLocale=locale;apply(pane)
    }
    panel.translate(english)
    })()
    
;

const report=JSON.parse(pane.querySelector('[data-report]').textContent);
pane.querySelector('#meta').textContent='生成时间 '+report.observed_at+'　·　触发规则 '+report.automation.rrule+'　·　快照 '+report.packet_chars+' 字符　·　指令 '+report.automation.prompt_chars+' 字符';
for (const [key,title] of [['wake_packet','队列、执行和通知状态'],['automation','本机宿主的定时设置与指令'],['usage','用量记录'],['durations','领取到完成的耗时']]){
const item=document.createElement('details'),head=document.createElement('summary'),body=document.createElement('pre');
head.textContent=title;body.textContent=JSON.stringify(report[key],null,2);item.append(head,body);pane.querySelector('main').append(item)}

});

const byID = key => document.getElementById(key)
const stage = byID('ao-stage'), inset=byID('ao-inner'), tabs=byID('ao-tabs')
const menu=byID('ao-menu'), more=byID('ao-more'), language=byID('ao-language')
const baseLanguage=document.documentElement.lang
const key="always-on.locale.zh-CN"
let english=baseLanguage==='en'
try{english=(localStorage.getItem(key)||baseLanguage)==='en'}catch{}
const t=(zh,en)=>english?en:zh
const links=[
  ['activity','/projects#activity','活动','Activity'],
  ['list','/projects#list','需求列表','Requests'],
  ['lineage','/projects#lineage','关系图','Dependencies'],
  ['scrum','/projects#scrum','Scrum','Scrum'],
  ['manage','/manage','任务管理','Task manager'],
  ['records','/records','执行记录','Run history','M4 4h16v16H4z M8 9h8M8 14h5'],
  ['board','/','任务看板','Overview','M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'],
  ['context','/context','上下文','Context','M6 3h9l4 4v14H6zM14 3v5h5M9 12h6M9 16h4']
].filter(([id])=>id!=='context'||document.documentElement.dataset.context==='yes')
const paths={'/':'board','/projects':'projects','/github':'projects','/manage':'manage','/records':'records','/context':'context'}
const cache = new Map(), pending = new Map()
let active=null, serial=0, lastURL='', lastHash=''
const langIcon='<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.65" fill="none"><circle cx="12" cy="12" r="9.6"/><ellipse cx="12" cy="12" rx="4.5" ry="9.6"/><path d="M2 12h20"/></svg>'
for(const [id,path,zh,en,icon] of links){
  const a=document.createElement('a')
  a.href=path;a.dataset.section=id
  if(icon)a.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><path d="'+icon+'"/></svg>'
  a.append(document.createElement('span'))
  ;(icon?menu:tabs).append(a)
}
function resizeBar(){
  const small=innerWidth<=(english?870:725)
  inset.classList.toggle('compact',small)
  for(const [id,,zh,en] of links.slice(0,5)){
    const el=tabs.querySelector('[data-section="'+id+'"]')
    el.setAttribute('aria-label',t(zh,en))
    const short={lineage:'Map',manage:'Tasks'}
    el.firstElementChild.textContent=english&&innerWidth<=460&&short[id]?short[id]:t(zh,en)
  }
  const a=tabs.querySelector('[aria-current]')
  if(a)tabs.scrollLeft=Math.max(0,a.offsetLeft-tabs.offsetLeft-(tabs.clientWidth-a.offsetWidth)/2)
}
function highlight(){
  let id=paths[location.pathname]
  if(id==='projects'){
    const hash=location.hash.slice(1).split('?')[0]
    id=['map','combined','graph'].includes(hash)?'lineage': ['list','scrum','lineage'].includes(hash)?hash:'activity'
  }
  for(const a of inset.querySelectorAll('[data-section]')){
    if(a.dataset.section===id)a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  more.classList.toggle('current',!!menu.querySelector('[aria-current]'))
  const l=links.find(r=>r[0]===id)
  document.title=(l?t(l[2],l[3]):'Workspace')+' · Always On'
  resizeBar()
}
function labels(){
  document.documentElement.lang=english?'en':'zh-CN'
  tabs.setAttribute('aria-label',t('工作台导航','Workspace'))
  byID('ao-home').setAttribute('aria-label',t('Always On · 返回活动','Always On · Activity'))
  more.setAttribute('aria-label',t('更多工具','More tools'))
  language.innerHTML=langIcon+t('English','中文')
  language.setAttribute('aria-label',t('切换到英文','Switch to Chinese'))
  for(const [id,path,zh,en] of links)inset.querySelector('[data-section="'+id+'"] span').textContent=t(zh,en)
  if(active)active.translate(english)
  highlight()
}
function showMenu(open){
  menu.hidden=!open
  more.setAttribute('aria-expanded',String(open))
}
more.onclick=()=>showMenu(menu.hidden)
document.addEventListener('pointerdown',e=>{if(!menu.contains(e.target)&&!more.contains(e.target))showMenu(false)})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){showMenu(false);more.focus()}})
language.onclick=()=>{english=!english;try{localStorage.setItem(key,english?'en':'zh-CN')}catch{}labels()}
window.addEventListener('storage',e=>{if(e.key===key&&e.newValue){english=e.newValue==='en';labels()}})
window.addEventListener('resize',()=>{resizeBar();active?.resize?.()})
function navigate(path,replace=false){
  const target=new URL(path,location.href)
  if(target.origin!==location.origin||!Object.hasOwn(paths,target.pathname)||target.search)return
  showMenu(false)
  if(location.href===target.href){scrollTo(0,0);return}
  history[replace?'replaceState':'pushState'](null,'',target)
  route()
}
document.addEventListener('click',event=>{
  if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return
  const a=event.target.closest('a[href]')
  if(!a||a.hasAttribute('download'))return
  const url=new URL(a.getAttribute('href'),location.href)
  if(url.origin!==location.origin||url.search||!Object.hasOwn(paths,url.pathname))return
  event.preventDefault()
  navigate(url)
})
const initial=byID('ao-content')
async function loadView(id,path){
  if(cache.has(id))return cache.get(id)
  if(!pending.has(id))pending.set(id,(async()=>{
    let template=initial
    if(template.dataset.view!==id){
      const result=await fetch(path,{cache:'no-store',mode:'same-origin',redirect:'error'})
      if(!result.ok)throw Error(String(result.status))
      // Only inert markup is imported. Never run scripts from a response.
      const parsed=new DOMParser().parseFromString(await result.text(),'text/html')
      template=parsed.getElementById('ao-content')
    }
    if(template?.dataset.view!==id)throw Error('View unavailable')
    const root=document.createElement('div')
    root.className='ao-page';root.dataset.view=id
    root.append(document.importNode(template.content,true))
    const panel={id,root,token:template.dataset.key,translate:()=>{},mounted:false,scroll:0}
    cache.set(id,panel)
    return panel
  })().finally(()=>pending.delete(id)))
  return pending.get(id)
}
async function route(force=false){
  if(!force&&location.href===lastURL)return
  const epoch=++serial,path=location.pathname
  lastURL=location.href
  if(path==='/'&&/^#(activity|list|scrum|map|lineage|github)(\?|$)/.test(location.hash))return navigate('/projects'+location.hash,true)
  const id=paths[path]
  stage.setAttribute('aria-busy','true')
  byID('ao-error').hidden=true
  try{
    const view=await loadView(id,path)
    if(epoch!==serial)return
    const changed=view!==active
    if(changed){
      if(active){
        active.scroll=scrollY
        active.suspended=[...active.root.querySelectorAll('dialog[open]')]
        for(const d of active.suspended)d.close()
        active.leave?.()
      }
      stage.replaceChildren(view.root)
      active=view
    }
    if(!view.mounted){
      factories.get(id)(view,view.root)
      view.mounted=true
    }else{
      view.enter?.(changed)
      if(changed&&view.suspended?.length&&(!location.hash||location.hash===view.hash)){
        for(const d of view.suspended)if(d.isConnected&&!d.open)d.showModal()
      }
    }
    view.hash=location.hash
    lastURL=location.href
    view.translate(english)
    highlight()
    if(changed||lastHash!==location.hash)scrollTo(0,changed&&view.id==='manage'&&!location.hash?view.scroll:0)
    lastHash=location.hash
    if(changed){
      const title=stage.querySelector('h1')
      title?.setAttribute('tabindex','-1')
      if(document.activeElement===document.body)title?.focus({preventScroll:true})
    }
  }catch(err){
    if(epoch!==serial)return
    const box=byID('ao-error')
    box.textContent=t('这个栏目暂时无法载入。','This view is unavailable. ')
    const retry=document.createElement('button')
    retry.textContent=t('重新加载','Retry')
    retry.onclick=()=>{if(!cache.get(id)?.mounted)cache.delete(id);route(true)}
    box.append(retry);box.hidden=false
    console.error(err)
  }finally{if(epoch===serial)stage.removeAttribute('aria-busy')}
}
window.addEventListener('popstate',()=>route())
window.addEventListener('hashchange',()=>route())
history.scrollRestoration='manual'
labels()
route()
