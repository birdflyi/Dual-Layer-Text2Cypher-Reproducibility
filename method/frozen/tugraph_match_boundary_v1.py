"""Lower one clause boundary in the pinned TuGraph dialect; preserve every live variable and row."""
import re
from operator_flow_blind_v2 import token,identifier,clauses
def lower(query):
    if not query:return query
    cs=clauses(query)
    if not cs or cs[0][0]!='MATCH':return query
    # One input node; conservative property-map syntax, no paths or extra bindings before the split.
    node=re.fullmatch(r'\(\s*('+identifier+r')\s*:\s*'+identifier+r'\s*(?:\{[^{}()[\]]*\})?\s*\)',cs[0][1])
    if not node:return query
    ix=2 if len(cs)>1 and cs[1][0]=='WHERE' else 1
    if ix>=len(cs) or cs[ix][0] not in ('OPTIONAL','MATCH'):return query
    if cs[ix][0]=='OPTIONAL' and (ix+1>=len(cs) or cs[ix+1][0]!='MATCH'):return query
    depth=0;prev='';first=True
    for m in token.finditer(query):
        s=m[0];u=s.upper()
        if s.startswith(('//','/*')):return query
        if not depth and u in ('OPTIONAL','MATCH') and prev not in {':','.'}:
            if not first:return query[:m.start()]+'WITH '+node[1]+' '+query[m.start():]
            first=False
        if s in ('(','[','{'):depth+=1
        if s in (')',']','}'):depth-=1
        prev=u
    return query
