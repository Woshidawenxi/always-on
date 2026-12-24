"""freeze selections and collect independent text completions."""
import base64
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, separators=(',', ':')).encode('utf8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def required(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('nonempty text required')
    return value


@dataclass(frozen=True)
class Comparison:
    context: bytes
    skills: tuple
    mode: str

    def requests(self):
        """New payload per candidate. A host must use a tool-free text backend."""
        for raw in self.skills:
            skill = json.loads(raw)
            yield dict(context=json.loads(self.context), skill=skill,
                       context_id=digest(self.context),
                       request_id=digest(self.context + raw + self.mode.encode()),
                       mode=self.mode, tools=[],
                       instruction=('只输出方案，禁止执行或声称已执行任何操作。'
                                    if self.mode == 'plan' else '仅输出文本答案，不调用工具。'))

    def run(self, complete_text):
        results = []
        for request in self.requests():
            row = dict(request_id=request['request_id'], **request['skill'])
            try:
                answer = required(complete_text(request))
            except Exception as exc:
                row.update(status='failed', error=type(exc).__name__)
            else:
                row.update(status='generated', text=answer)
            results.append(row)
        ctx = json.loads(self.context)
        return dict(task_id=ctx['task_id'], scene=ctx['scene'], mode=self.mode,
                    context_id=digest(self.context), results=results)


def freeze(selection, *, task_id, task, conversation, attachments, permissions,
           external_effects=None):
    """Attachments are explicit user-selected local files. Unknown effects default to plan."""
    candidates = selection['candidates']
    if selection['mode'] != 'compare' or len(candidates) < 2:
        raise ValueError('comparison required')
    if not isinstance(conversation, list) or not isinstance(permissions, dict):
        raise ValueError('expected ordered messages and permission map')
    skills = []
    seen = set()
    for c in candidates:
        key = required(c['id'])
        version = c['version']
        if key in seen or (type(version) is not int and not
                           (isinstance(version, str) and version.strip())):
            raise ValueError('unique, versioned candidates required')
        seen.add(key)
        skills.append(encode(dict(id=key, version=version, reason=c['reason'])))
    files = []
    for file in attachments:
        path = Path(file)
        data = path.read_bytes()
        files.append(dict(name=path.name, sha256=digest(data),
                          content_b64=base64.b64encode(data).decode('ascii')))
    ctx = encode(dict(task_id=required(task_id), task=required(task),
                      scene=required(selection['scene']), conversation=conversation,
                      attachments=files, permissions=permissions))
    return Comparison(ctx, tuple(skills), 'answer' if external_effects is False else 'plan')
