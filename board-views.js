let boardView='overview',viewsSignature=''
function setBoardView(view){
 if(view==='scrum'){location.assign('/projects#scrum');return}
 boardView=view;document.body.dataset.view=view
 for(const id of ['overview','scrum','map'])$('view-'+id).classList.toggle('active',id===view)
 $('roadmap').hidden=view!=='overview'
 $('mapPanel').hidden=view!=='map'
 document.querySelector('.board-controls').hidden=view==='map'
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
