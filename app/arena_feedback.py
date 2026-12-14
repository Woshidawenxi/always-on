"""Standalone local comparison. Only valid, viewed outputs count."""
import json
from pathlib import Path
from arena_compare import required, digest, encode


def feedback(batch, shown, likes, skip=False):
    ids = [required(r['request_id']) for r in batch['results']]
    if len(set(ids)) != len(ids) or type(skip) is not bool:
        raise ValueError('invalid comparison')
    valid = {r['request_id'] for r in batch['results'] if r['status']=='generated' and required(r['text'])}
    seen, chosen = set(shown), set(likes)
    if not chosen <= seen <= valid or bool(chosen)==skip:
        raise ValueError('choose shown answers or skip')
    rows=[]
    for r in batch['results']:
        key=r['request_id']
        state=('failed' if key not in valid else 'unseen' if key not in seen else
               'skipped' if skip else 'liked' if key in chosen else 'not_selected')
        rows.append(dict(id=r['id'],version=r['version'],request_id=key,outcome=state))
    return dict(task_id=batch['task_id'],context_id=batch['context_id'],scene=batch['scene'],
                comparison_id=digest(encode(batch)),skip=skip,results=rows)


def validate(batch, record):
    rows=record['results']
    computed=feedback(batch,[r['request_id'] for r in rows if r['outcome'] in ('liked','not_selected','skipped')],
                      [r['request_id'] for r in rows if r['outcome']=='liked'],record['skip'])
    if computed!=record:raise ValueError('invalid feedback')
    return computed


def render(batch, path):
    initial=feedback(batch,[],[],True)
    payload=json.dumps([batch,initial],ensure_ascii=False).replace('<',r'\u003c')
    Path(path).write_text(PAGE.replace('BATCH_DATA',payload),'utf8')


PAGE="""<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>always-on · 答案对比</title><style>
body{max-width:1140px;margin:7vh auto;padding:0 5%;font:17px/1.65 system-ui;color:#122f38;background:#f5f8fa}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));gap:20px}
article{background:white;border:2px solid #dae3e7;border-radius:18px;padding:24px;overflow-wrap:anywhere}
article:has([aria-pressed=true]){border-color:#097263}p{white-space:pre-wrap;font-size:20px}small{color:#476775}
button{background:white;border:1px solid #8ca1aa;padding:10px 22px;font:inherit;border-radius:25px;cursor:pointer}
button[aria-pressed=true],#save{background:#086659;color:white}button:disabled{opacity:.45;cursor:default}
footer{padding:24px 0;display:flex;gap:14px;align-items:center;flex-wrap:wrap}</style>
<small>always-on　 /　同题对比</small><h1></h1>可以喜欢一个或多个答案，也可以跳过。本页只在本地保存反馈文件。<br><br>
<main></main><footer><button id=save disabled>保存选择</button><button id=skip>跳过本题</button><span role=status></span></footer>
<script>
const [batch,record]=BATCH_DATA, shown=new Set(), liked=new Set(), save=document.querySelector('#save'),note=document.querySelector('[role=status]')
document.querySelector('h1').textContent=batch.scene+' · 你更喜欢哪份答案？'
const obs=new IntersectionObserver(entries=>{for(const e of entries)if(e.isIntersecting&&e.intersectionRatio>0&&!document.hidden)shown.add(+e.target.dataset.i)})
batch.results.forEach((r,i)=>{
 const card=document.createElement('article');document.querySelector('main').append(card)
 function add(tag,text){const el=document.createElement(tag);el.textContent=text;card.append(el);return el}
 add('small',r.id+'  ·  v'+r.version)
 if(r.status!=='generated'){add('p','生成失败，不参与选择');return}
 const answer=add('p',r.text);answer.dataset.i=i;obs.observe(answer)
 const b=add('button','♡ 喜欢');b.setAttribute('aria-pressed',false)
 b.onclick=()=>{shown.add(i);if(liked.has(i))liked.delete(i);else liked.add(i)
 b.setAttribute('aria-pressed',liked.has(i));b.textContent=liked.has(i)?'♥ 已喜欢':'♡ 喜欢'
 save.disabled=!liked.size;note.textContent='已选 '+liked.size+' 份'}
})
function exportChoice(skip){
 if(!skip&&!liked.size)return
 record.skip=skip
 record.results.forEach((r,i)=>{if(r.outcome!=='failed')r.outcome=!shown.has(i)?'unseen':skip?'skipped':liked.has(i)?'liked':'not_selected'})
 const a=document.createElement('a');a.download='arena-'+record.comparison_id+'.json'
 a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 note.textContent=skip?'已请求下载跳过记录':'已请求下载选择记录'
}
save.onclick=()=>exportChoice(false);document.querySelector('#skip').onclick=()=>exportChoice(true)
</script></html>"""

if __name__=='__main__':
    import sys
    data=json.loads(Path(sys.argv[1]).read_bytes())
    render(data.get('fixture',data),sys.argv[2])
