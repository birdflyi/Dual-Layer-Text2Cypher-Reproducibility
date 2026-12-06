import re
from types import SimpleNamespace
import graph_rules as method

g = SimpleNamespace(method=method)

candidate=re.compile(r"(?:=|:|\[|,)\s*'(?P<v>[\w .\-]{0,127}[^\W\d_]'[^\W\d_][\w .\-]{0,127})'(?=\s*(?:[})\],]|$|(?:AND|OR|RETURN|WITH|ORDER|LIMIT|MATCH)\b))",re.I)

def quote_state(s):
    mode=None;escape=False
    for c in s:
        if escape:escape=False;continue
        if mode:
            if c=='\\':escape=True
            elif c==mode:mode=None
        elif c in ("'",'"'):mode=c
    return mode

def serialize(question,q):
    if not q or "'" not in q or not quote_state(q) or any(x in q for x in ('//','/*','*/',';',chr(96))):return q
    good=[]
    for m in candidate.finditer(q):
        s=m['v'];i,j=m.span('v')
        if quote_state(q[:i-1]) or not re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',question):continue
        new=q[:i]+s.replace("'","\\'")+q[j:]
        if not quote_state(new) and g.method.safe_query(new):good.append(new)
    return good[0] if len(good)==1 else q
