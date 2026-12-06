import re
from collections import defaultdict

word=r'[A-Za-z_]\w*'

lit=r"""(?:"([^"\\]+)"|'([^'\\]+)')"""

def predicates(q):
    if not q or any(x in q for x in ('//','/*','*/',chr(96))):return []
    pats=list(re.finditer(r'\(\s*('+word+r')?\s*:\s*('+word+r')\s*(?:\{([^{}]*)\})?\s*\)',q))
    variables=defaultdict(set);found=[]
    for m in pats:
        var,label,attrs=m.groups()
        if var:variables[var].add(label)
        for x in re.finditer(r'('+word+r')\s*:\s*'+lit,attrs or ''):
            prop,a,b=x.groups();found.append((label,prop,a or b,x[0]))
    for x in re.finditer(r'(?<!\w)('+word+r')\.('+word+r')\s*=\s*'+lit,q):
        var,prop,a,b=x.groups()
        if len(variables[var])==1:found.append((next(iter(variables[var])),prop,a or b,x[0]))
    return found

def contains(name,text):return bool(re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',text,re.I))

def inspect(question,cands,query):
    matched=[c for c in cands if c.get('name') and c.get('eid') and c.get('label') and contains(c['name'],question)]
    pairs=[];reason=None
    for c in matched:
        name=c['name'];label=c['label']
        if len(re.findall(r'\w+',name))<2 or any(o['label']==label and o['name'].casefold()==name.casefold() and o['eid']!=c['eid'] for o in matched):continue
        if any(o!=c and o['label']==label and name.casefold()!=o['name'].casefold() and contains(name,o['name']) for o in matched):continue
        props=predicates(query)
        if any(l==label and ((f=='name' and v.casefold()==name.casefold()) or (f=='eid' and v==c['eid'])) for l,f,v,_ in props):continue
        for l,f,v,s in props:
            if l==label and f not in ('name','eid') and len(v)>=2 and contains(v,name):
                pairs.append(dict(candidate=c,property=f,value=v,clause=s))
    return matched,pairs
