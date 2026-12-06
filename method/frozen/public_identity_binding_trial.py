import re
from collections import defaultdict
from entity_anchor_screen import inspect
from operator_flow_blind_v2 import token

def bind(q,question,candidates):
    if not q:return q
    _,hits=inspect(question,candidates,q)
    changes=defaultdict(set)
    for h in hits:
        c=h['candidate'];name=c['name'];value=h['value'];eid=c['eid'];field=h['property']
        if not isinstance(eid,str) or not re.fullmatch(r'[A-Za-z0-9_#.-]+',eid):continue
        if not any(w[:1].isupper() and len(w)>1 for w in name.split()):continue
        if not (value==name or value.isascii() and value.isdigit() and name.split()[-1]==value):continue
        rest=question.lower().replace(name.lower(),' ')
        if re.search(r'(?<!\w)'+re.escape(value.lower())+r'(?!\w)',rest) or re.search(r'\b'+re.escape(field.replace('_',' '))+r'\b',rest):continue
        clause=h['clause'];start=clause.find(field)
        if start<0:continue
        new=clause[:start]+'eid'+clause[start+len(field):]
        new=re.sub(r"""(['"])([^"']*)\1$""",lambda m:"'"+eid+"'",new)
        changes[clause].add(new)
    if not changes or any(len(s)!=1 for s in changes.values()):return q
    matches=list(token.finditer(q));starts={m.start() for m in matches};ends={m.end() for m in matches};edits=[]
    for clause,outs in changes.items():
        for m in re.finditer(r'(?<![\w.])'+re.escape(clause),q):
            if m.start() in starts and m.end() in ends:edits.append((m.start(),m.end(),next(iter(outs))))
    edits.sort()
    if any(a[1]>b[0] for a,b in zip(edits,edits[1:])):return q
    for start,end,text in reversed(edits):q=q[:start]+text+q[end:]
    return q
