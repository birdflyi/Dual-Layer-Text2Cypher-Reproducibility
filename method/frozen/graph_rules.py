import collections
import itertools
import json
import re

def build(s):
    if "entities" in s:
        nodes={v["label"]:v.get("properties",{}) for v in s["entities"]}
        ids={v["label"]:v["identity_property"] for v in s["entities"] if v.get("identity_property")}
        edges=[[v["subj_label"],v["label"],v["obj_label"]] for v in s["relations"]]
        rel_props={v["label"]:v.get("properties",{}) for v in s["relations"]}
    elif "node_props" in s:
        def props(v):return {p["property"]:p["datatype"] for p in v}
        nodes={k:props(v) for k,v in s["node_props"].items()}
        edges=[[v["start"],v["type"],v["end"]] for v in s["relationships"]]
        rel_props={k:props(v) for k,v in s["rel_props"].items()}
        ids={}
    else:
        nodes={k:{} for k in s["classes"]}
        edges=[[v["domain"],k,v["range"]] for k,v in s["relations"].items()]
        rel_props={};ids={}
    return dict(nodes=nodes,edges=edges,declared_identity=ids,edge_properties=rel_props,
                unbound_properties=s.get("properties",{}),record_layer=s.get("record_layer",{}))

def terms(value):
    words=re.findall('[a-z0-9]+',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',value).lower())
    return {w[:-3]+'y' if w.endswith('ies') else w[:-1] if len(w)>3 and w.endswith('s') and not w.endswith('ss') else w for w in words}

STOP=set('the for or from what who and with each how all are one type in to at by of from has id'.split())

def catalog(schema):
    c=build(schema);out=[]
    def add(kind,name,facts,view,aliases):
        out.append(dict(kind=kind,name=name,facts=facts,view=view,aliases=list(aliases)))
    for label,props in sorted(c['nodes'].items()):
        identity=c['declared_identity'].get(label)
        fields=sorted(props)
        short=', '.join(fields[:10])
        fact='Node '+label+('; declared key '+identity if identity else '')+('; fields include '+short if short else '')
        add('node',label,fact,'Entity rows: one matching node before expansion. A displayed value can repeat across different nodes.',[label])
    for left,rel,right in sorted(set(map(tuple,c['edges']))):
        add('link',left+' '+rel+' '+right,left+' -['+rel+']-> '+right,'Link rows: one relationship occurrence, with source and target roles. Project either end; deduplicate only at the requested unit.',[rel,left,right])
    record=c.get('record_layer') or {}
    if record.get('label'):
        label=record['label']; cols=sorted(c['nodes'].get(label,{}))
        fact='; '.join(str(record[k]) for k in ('label','unit','identity','scope','counting') if record.get(k))
        add('record',label,fact,'Record rows: the declared source population before filters. A restriction defines a subset; it need not define the population against which that subset is compared.',[label,'raw','record','snapshot','source layer','event'])
        pairs=[(f,'tar_'+f[4:]) for f in cols if f.startswith('src_') and 'tar_'+f[4:] in cols]
        if pairs:
            add('endpoints',label+' endpoints',label+' paired fields: '+', '.join(a+' / '+b for a,b in pairs)+'. '+fact,'Endpoint occurrences: project the two field families as two roles per source row. Keep each role attached to its own row and type. A distinct set of endpoint values is another possible unit.',[label,'endpoint','either end','target id','source id','both ends'])
    return out

def select(question,cards):
    q=terms(question)-STOP
    def score(v):
        hits=[terms(a)-STOP for a in v['aliases']];
        exact=[i for i,t in enumerate(hits) if t and t<=q]
        if not exact:return 0
        if v['kind'] in ('record','endpoints'):return 12+min(len(exact),4)
        if v['kind']=='link':
            # A relationship name or both endpoint labels must match.
            if 0 not in exact and not {1,2}<=set(exact):return 0
        return 3+2*len(exact)+max(len(hits[i]) for i in exact)
    found=[(score(v),v) for v in cards];return [v for n,v in sorted(found,key=lambda x:(-x[0],x[1]['name'],x[1]['kind'])) if n][:4]

def decode(row,allow_fence=True):
    choice=row.get('choice') or {}
    if choice.get('finish_reason')!='stop':return {}
    raw=(choice.get('message',{}).get('content') or '').strip()
    m=re.fullmatch(r'\x60{3}(?:json)?[ \t]*\n(.*?)\n[ \t]*\x60{3}',raw,re.I|re.S) if allow_fence else None
    try:obj=json.loads(m[1] if m else raw)
    except ValueError:return {}
    return obj if isinstance(obj,dict) else {}

def safe_query(q):
    if not isinstance(q,str) or not q.strip():return None
    text=q.strip().removesuffix(';').strip()
    lex=re.sub(r"""'(?:\\.|''|[^'])*'|"(?:\\.|""|[^"])*"|`[^`]*`""",' literal ',text)
    if not re.match(r'(?is)^(?:match\b|optional\s+match\b|with\b|unwind\b|call\s*\{)',text) or re.search(r'(?i)\b(create|merge|delete|set|remove|drop|load|foreach)\b|\bcall\s+(?!\s*\{)\w|;',lex):return None
    return text

tokens=re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:\\.|''|[^'])*'|"(?:\\.|""|[^"])*"|\x60(?:\x60\x60|[^\x60])*\x60|[^\W\d]\w*|\d+|[^\s]""",re.S)

def ident(t):
    if t.startswith(chr(96)):return t[1:-1].replace(chr(96)*2,chr(96))
    return t if re.fullmatch(r'[^\W\d]\w*',t) else None

def transform(q,schema,cards,conflicts=None):
    ts=[x for x in tokens.finditer(q) if not x[0].startswith(('//','/*'))];v=[x[0] for x in ts]
    stack=[];match={}
    for i,t in enumerate(v):
        if t in ('(','[','{'):stack.append((t,i))
        if t in (')',']','}'):
            if not stack or stack[-1][0]!={')':'(',']':'[','}':'{'}[t]:return q,q,q,[]
            _,j=stack.pop();match[i]=j;match[j]=i
    def label(i):
        node=v[min(i,match[i])+1:max(i,match[i])]
        if node and ident(node[0]):node=node[1:]
        if len(node)>=2 and node[0]==':' and (len(node)==2 or node[2]=='{'):return ident(node[1])
    edits=[]
    for i,t in enumerate(v):
        if t!='[' or i not in match:continue
        j=match[i];inside=v[i+1:j]
        if len(inside)==3 and ident(inside[0]):inside=inside[1:]
        if len(inside)!=2 or inside[0]!=':' or not (name:=ident(inside[1])):continue
        if i<2 or j+2>=len(v) or v[i-1]!='-' or v[j+1]!='-':continue
        incoming=v[i-2]=='<';outgoing=v[j+2]=='>'
        if incoming==outgoing:continue
        a=i-2-int(incoming);b=j+2+int(outgoing)
        if a<0 or b>=len(v) or v[a]!=')' or v[b]!='(' or a not in match or b not in match:continue
        left,right=label(a),label(b);pairs={(x,z) for x,y,z in schema['edges'] if y==name}
        if conflicts is not None and left and right and pairs and (left,right) not in pairs and (right,left) not in pairs:
            conflicts.append(dict(relation=name,left=left,right=right,declared=sorted(pairs)))
        source=schema['cards'].get(name)
        if source and cards[source]['allows_either'] and len(pairs)==1 and next(iter(pairs))[0]==next(iter(pairs))[1] and all(x is None or x==next(iter(pairs))[0] for x in (left,right)):
            group='S'
        elif left and right and left!=right and ((left,right) in pairs)!=((right,left) in pairs) and outgoing!=((left,right) in pairs):
            group='T'
        else:continue
        changes=[(ts[i-2 if incoming else j+2].start(),1,'')]
        if group=='T':
            changes.append((ts[j+1].end() if incoming else ts[i-1].start(),0,'>' if incoming else '<'))
        edits.append((group,name,left,right,changes))
    def edit(groups):
        result=q
        for at,n,rep in sorted((c for g,_,_,_,cs in edits if g in groups for c in cs),reverse=True):
            result=result[:at]+rep+result[at+n:]
        return result
    return edit('S'),edit('T'),edit('ST'),edits

def inspect(q,schema):
    ts=[m for m in tokens.finditer(q) if not m[0].startswith(('//','/*'))]
    v=[m[0] for m in ts];pair={};stack=[];scope=0;sc=[]
    for i,t in enumerate(v):
        if t.upper() in ('WITH','UNION','CALL') and not stack:scope+=1
        sc.append(scope)
        if t in ('(','[','{'):stack.append((t,i))
        if t in (')',']','}'):
            if not stack or stack[-1][0]!={')':'(',']':'[','}':'{'}[t]:return [],[],{}
            _,j=stack.pop();pair[i]=j;pair[j]=i
    def node(i):
        j=pair[i];a,b=sorted((i,j));parts=v[a+1:b]
        var=ident(parts[0]) if parts else None
        if var:parts=parts[1:]
        lab=None
        if len(parts)>=2 and parts[0]==':':
            lab=ident(parts[1]);parts=parts[2:]
        if parts and parts[0]!='{':return None
        return (var,lab)
    raw=[];types=collections.defaultdict(set)
    for i,t in enumerate(v):
        if t!='[' or i not in pair:continue
        j=pair[i]
        if i<2 or j+2>=len(v) or v[i-1]!='-' or v[j+1]!='-':continue
        a=i-2-int(v[i-2]=='<');b=j+2+int(v[j+2]=='>')
        if a<0 or b>=len(v) or v[a]!=')' or v[b]!='(' or sc[a]!=sc[b]:continue
        left,right=node(a),node(b)
        if left is None or right is None:continue
        for var,lab in (left,right):
            if var and lab:types[sc[i],var].add(lab)
        rel=v[i+1:j]
        raw.append((i,ts[a].end(),ts[b].start(),left,right,rel,ts[pair[a]].start(),ts[b].start()))
    allowed=collections.defaultdict(set)
    for a,n,b in schema['edges']:allowed[n].add((a,b))
    ans=[];conf=[]
    for i,start,end,(u,l),(w,m),rel,left_offset,right_offset in raw:
        def resolve(x,var):
            inferred=types[sc[i],var]
            if len(inferred)>1:return None
            return x or (next(iter(inferred)) if len(inferred)==1 else None)
        l,m=resolve(l,u),resolve(m,w)
        if len(rel)==3 and ident(rel[0]):rel=rel[1:]
        name=ident(rel[1]) if len(rel)==2 and rel[0]==':' else None
        entry=dict(start=start,end=end,bridge=q[start:end],left=u,left_label=l,right=w,right_label=m,relation=name,scope=sc[i],left_offset=left_offset,right_offset=right_offset)
        ans.append(entry)
        if name in allowed and l and m and (l,m) not in allowed[name] and (m,l) not in allowed[name]:conf.append(entry)
    return ans,conf,types

name=r'(?:[A-Za-z_]\w*|\x60(?:\x60\x60|[^\x60])+\x60)'

node=rf'\(\s*(?:{name}(?:\s*:\s*{name})?|:\s*{name})\s*\)'

edge=rf'(?:<\s*-\s*\[\s*:\s*{name}\s*\]\s*-|-\s*\[\s*:\s*{name}\s*\]\s*-\s*>?)'

bridge_re=re.compile(rf'\s*(?:{edge}|,)(?:\s*{node}\s*(?:{edge}|,)){{0,2}}\s*')

def connected(edges):
    adjacency=collections.defaultdict(set)
    for e in edges:
        a=e['left'] or ('@',e['left_offset']);b=e['right'] or ('@',e['right_offset'])
        adjacency[a].add(b);adjacency[b].add(a)
    components=[]
    while adjacency:
        seen=set();todo=[next(iter(adjacency))]
        while todo:
            v=todo.pop()
            if v in seen:continue
            seen.add(v);todo.extend(adjacency.pop(v,set())-seen)
        components.append({v for v in seen if isinstance(v,str)})
    return components

def validate(base,e,repl,schema):
    if not isinstance(repl,str) or not bridge_re.fullmatch(repl) or repl.count(',')>1:return 'replacement grammar'
    if len(re.findall(r'\bMATCH\b',base,flags=re.I))!=1 or re.search(r'\b(OPTIONAL|WITH|UNION|CALL|EXISTS)\b',base,re.I):return 'scope not supported'
    q=base[:e['start']]+repl+base[e['end']:]
    prev,_,_=inspect(base,schema);after,bad,_=inspect(q,schema)
    if bad:return 'endpoint mismatch remains'
    prior_components=connected(prev);post_components=connected(after)
    if not all(any(group<=other for other in post_components) for group in prior_components):return 'disconnected original roles'
    inserted=[v for v in after if e['start']<=v['start'] and v['end']<=e['start']+len(repl)]
    if not inserted or len(inserted)!=repl.count('['):return 'unverified introduced edge'
    for v in inserted:
        p=(v['left_label'],v['relation'],v['right_label']);rev=(p[2],p[1],p[0]);triples=set(map(tuple,schema['edges']))
        if p not in triples and rev not in triples:return 'new labels or edge undocumented'
        if '<' in v['bridge'] and rev not in triples or '>' in v['bridge'] and p not in triples:return 'new arrow conflicts with schema'
    return None

def options(query,e,schema):
    edges,bad,types=inspect(query,schema)
    if len(bad)!=1 or e['left'] is None or e['right'] is None:return []
    remain=connected([x for x in edges if x['start']!=e['start']])
    a,b=e['left'],e['right']
    left=next((x for x in remain if a in x),{a})
    right=next((x for x in remain if b in x),{b})
    if left&right:return []
    opts=[]
    for u,w in itertools.product(sorted(left),sorted(right)):
        # Keep at least one original endpoint, and every pre-existing anchor.
        if u!=a and w!=b:continue
        def var(v):return '('+v+')'
        if not all(re.fullmatch(r'[A-Za-z_]\w*',v) for v in (u,w)):continue
        us=types.get((e['scope'],u),set());ws=types.get((e['scope'],w),set())
        if len(us)!=1 or len(ws)!=1:continue
        for f,relation,t in sorted(set(map(tuple,schema['edges']))):
            if not re.fullmatch(r'[A-Za-z_]\w*',relation):continue
            direct=f in us and t in ws;reverse=t in us and f in ws
            if direct==reverse:continue
            # Preserve an already undirected request; explicit arrows must agree with the selected schema signature.
            mid='-[:'+relation+']-'
            if '<' in e['bridge'] or '>' in e['bridge']:mid=mid+'>' if direct else '<'+mid
            repl=(', '+var(u) if u!=a else '')+mid+(var(w)+', ' if w!=b else '')
            if validate(query,e,repl,schema) is not None:continue
            opts.append(dict(u=u,w=w,relation=relation,bridge=repl,cost=[int(relation!=e['relation']),int(u!=a)+int(w!=b)]))
    return sorted(opts,key=lambda v:v['cost'])
