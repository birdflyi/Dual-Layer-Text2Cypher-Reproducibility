import re

identifier=r'[A-Za-z_]\w*'

token=re.compile(r"""'(?:\\.|''|[^'\\])*'|"(?:\\.|""|[^"\\])*"|\x60(?:\x60\x60|[^\x60])*\x60|//[^\n]*|/\*[\s\S]*?\*/|[A-Za-z_]\w*|[^\s]""")

keys={'MATCH','WITH','RETURN','WHERE','UNWIND','SKIP','LIMIT','ORDER','OPTIONAL'}

options=re.I|re.S

def clauses(q):
    if not q:return None
    spans=[];depth=[];masked=list(q);prev=None
    for m in token.finditer(q):
        s=m[0]
        if s[0] in ('"',"'") or s.startswith(('//','/*')):
            masked[m.start():m.end()]=' '*(m.end()-m.start());continue
        if s[0]=='\x60' or s.upper() in {'CALL','UNION','EXISTS','FOREACH','REDUCE','ANY','ALL','NONE','SINGLE','YIELD'} or s=='|' or s=='$':return None
        previous=prev;prev=s.upper()
        if s=='{' and previous in {'COUNT','COLLECT'}:return None
        if s in ('(','[','{'):depth.append(s);continue
        if s in (')',']','}'):
            if not depth or depth.pop()!={')':'(',']':'[','}':'{'}[s]:return None
            continue
        if s.upper()=='WITH' and previous in {'STARTS','ENDS'}:continue
        if not depth and s.upper() in keys and previous not in {'.',':'}:
            spans.append((s.upper(),m.start(),m.end()))
    if depth or not spans:return None
    text=''.join(masked)
    if spans[0][1] and text[:spans[0][1]].strip():return None
    return [(name,text[j:spans[n+1][1] if n+1<len(spans) else len(q)].strip().rstrip(';').strip()) for n,(name,i,j) in enumerate(spans)]

def fields(s):
    out=[];depth=0;start=0
    for n,c in enumerate(s):
        if c in '([{':depth+=1
        if c in ')]}':depth-=1
        if c==',' and not depth:out.append(s[start:n].strip());start=n+1
    return out+[s[start:].strip()]
