// Shared dependency canvas for both the project and delivery views.
function mountGraph(snapshot,focusUid=''){
 const $=id=>document.getElementById(id)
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
 window.onresize=()=>{if(view.isConnected&&view.clientWidth&&mapMode==='fit')drawDependencyMap()}
}
