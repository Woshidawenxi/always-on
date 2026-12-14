"""Deterministic route from the host's matching evidence. No execution or cleanup."""
def route(scene, matches, requested=()):
    if not isinstance(scene,str) or not scene.strip():raise ValueError('scene required')
    registry={}
    for m in matches:
        key=m['id']
        if not key or key in registry:raise ValueError('ambiguous skill id')
        registry[key]=m
    ids=list(dict.fromkeys(requested))
    if any(i not in registry for i in ids):raise ValueError('missing requested skill')
    candidates=[]
    for key in ids or sorted(registry):
        m=registry[key]
        why=m.get('scenes',{}).get(scene)
        if ids or why:
            candidates.append(dict(id=key,version=m['version'],reason=why or '用户指定',explicit=bool(ids)))
    return dict(scene=scene,candidates=candidates,mode='compare' if len(candidates)>1 else 'direct' if candidates else 'none')
