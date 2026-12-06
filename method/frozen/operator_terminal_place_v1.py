"""Replace a single premature top-level projection by WITH if its output is explicitly named and consumed by WITH."""
from operator_flow_blind_v2 import clauses,token,fields,identifier
import re
def repair(q):
    parsed=clauses(q)
    if not parsed:return q
    types=[k for k,_ in parsed];indices=[i for i,k in enumerate(types) if k=='RETURN']
    if len(indices)!=2:return q
    first,last=indices
    if types[first+1:first+2]!=['WITH'] or any(k not in ('ORDER','SKIP','LIMIT') for k in types[last+1:]):return q
    exposed=set()
    for expr in fields(re.sub(r'^DISTINCT\s+','',parsed[first][1],flags=re.I)):
        if re.fullmatch(identifier,expr):name=expr
        else:
            m=re.fullmatch(r'.+\s+AS\s+('+identifier+')',expr,re.I|re.S)
            if not m:return q
            name=m[1]
        if name in exposed:return q
        exposed.add(name)
    # Transparent following projection: no new expression, variable or scope guesses.
    carried=fields(re.sub(r'^DISTINCT\s+','',parsed[first+1][1],flags=re.I))
    if not all(v in exposed for v in carried):return q
    depth=0;prev=None;sites=[]
    for m in token.finditer(q):
        s=m[0]
        if s[0] in ('"',"'") or s.startswith(('//','/*')):continue
        if s==';' and q[m.end():].strip():return q
        if not depth and s.upper()=='RETURN' and prev not in {'.',':'}:sites.append(m)
        if s in ('(','[','{'):depth+=1
        if s in (')',']','}'):depth-=1
        prev=s.upper()
    if len(sites)!=2:return q
    a=sites[0];return q[:a.start()]+'WITH'+q[a.end():]
