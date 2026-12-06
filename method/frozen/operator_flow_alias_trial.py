import re
from operator_flow_blind_v2 import clauses, fields, identifier, token

def rewrite(q):
    if not q or not clauses(q):return q
    words=[m for m in token.finditer(q)];parts=[];depth=0;prev=None;masked=list(q)
    for m in words:
        w=m[0];u=w.upper()
        if w[0] in ('"',"'") or w.startswith(('//','/*')):
            masked[m.start():m.end()]=' '*(m.end()-m.start());continue
        if not depth and u in {'MATCH','WITH','RETURN','WHERE','UNWIND','LIMIT','SKIP','ORDER','OPTIONAL'} and prev not in {'.',':'} and not(u=='WITH' and prev in {'STARTS','ENDS'}):parts.append((u,m.start(),m.end()))
        if w in ('(','[','{'):depth+=1
        if w in (')',']','}'):depth-=1
        prev=u
    mask=''.join(masked)
    for i,(w,a,b) in enumerate(parts[:-1]):
        if w!='WITH':continue
        j=i+1
        while j<len(parts) and parts[j][0]=='WHERE':j+=1
        if j>=len(parts) or parts[j][0] not in ('WITH','RETURN'):continue
        end=parts[i+1][1];stop=parts[j+1][1] if j+1<len(parts) else len(q)
        fs=fields(mask[b:end].strip())
        # Require an explicit projection of identifiers and exactly one property; this operator does not group or aggregate.
        if any(not re.fullmatch(identifier,f) and not re.fullmatch(rf'{identifier}\.{identifier}(?:\s+AS\s+{identifier})?',f,re.I) for f in fs):continue
        pp=[f for f in fs if '.' in f]
        if len(pp)!=1:continue
        match=re.fullmatch(rf'({identifier})\.({identifier})(?:\s+AS\s+({identifier}))?',pp[0],re.I)
        obj,prop,alias=match.groups()
        if obj in fs or (alias and (alias==obj or alias in fs)):continue
        if not re.search(rf'[\[(]\s*{re.escape(obj)}\s*:',mask[:a]):continue
        pattern=rf'(?<![\w.]){re.escape(obj)}\.{re.escape(prop)}(?!\w)'
        refs=list(re.finditer(pattern,mask[end:stop]))
        if not refs:continue
        if re.search(rf'(?<![\w.]){re.escape(obj)}\b',re.sub(pattern,' ',mask[end:stop])):continue
        if not alias:
            alias='__scope_value'
            if re.search(r'\b__scope_value\b',mask,re.I):continue
        edits=[(end+m.start(),end+m.end(),alias) for m in refs]
        if match[3] is None:
            site=re.search(pattern,mask[b:end]);edits.append((b+site.end(),b+site.end(),' AS '+alias))
        for l,r,v in sorted(edits,reverse=True):q=q[:l]+v+q[r:]
        return q
    return q
