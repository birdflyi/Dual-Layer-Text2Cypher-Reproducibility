"""Preserve explicit group/record and relation endpoint contracts in a generated read-only query.
Inputs are the original intent notes, public graph schema, and generated Cypher.
"""
import re
from collections import defaultdict

word = r'[A-Za-z_]\w*'

prefix = rf'MATCH\s*\((?P<r>{word}):(?P<label>{word})\)\s+WITH\s+collect\(DISTINCT\s+(?P=r)\.(?P<key>{word})\)\s+AS\s+(?P<types>{word})\s+UNWIND\s+(?P=types)\s+AS\s+(?P<grp>{word})\s+'

lookup = rf'WITH\s+(?P=grp),\s*\[\((?P<x>{word}):(?P=label)\)\s+WHERE\s+'

mandatory = rf'(?:WITH\s+(?P=grp),\s*count\(\*\)\s+AS\s+{word}\s+)?MATCH\s*\((?P<x>{word}):(?P=label)\)\s+WHERE\s+'

lookup_end = rf'(?:\s*\|\s*(?P=x))?\]\s+AS\s+(?P<lst>{word})\s+RETURN\s+(?P=grp)(?:\s+AS\s+(?P<out>{word}))?,\s*size\((?P=lst)\)\s+AS\s+(?P<cnt>{word})'

mandatory_end = rf'\s+WITH\s+(?P=grp),\s*count\((?P=x)\)\s+AS\s+(?P<cnt>{word})\s+RETURN\s+(?P=grp)(?:\s+AS\s+(?P<out>{word}))?,\s*(?P=cnt)'

predicate = rf'(?P=x)\.(?P=key)\s*=\s*(?P=grp)\s+AND\s+(?P<cond>.+?)'
order = rf'\s+ORDER\s+BY\s+(?P<sort>{word})(?P<dir>\s+ASC)?\s*;?'

shapes = [(kind,re.compile(prefix + step + predicate + end + order,re.I|re.S)) for kind,step,end in [('invalid_list',lookup,lookup_end),('mandatory_match',mandatory,mandatory_end)]]

def repair(notes,q):
    slots=notes.get('intent',{})
    clauses=[v for v in slots.values() if isinstance(v,str) and re.search(r'\bzero\b|\bno matching\b',v,re.I)]
    if not clauses:return None
    if not any(re.search(r'\b(include|including|retain|keep|preserve|even|all)\w*\b',v,re.I) for v in clauses):return None
    for kind,pattern in shapes:
        m=pattern.fullmatch(q.strip())
        if not m:continue
        x=m['x']; group=m['out'] or m['grp']
        if m['sort'] not in (group,m['grp']) or group==m['cnt']:continue
        # Whitelist conjunctions of per-record comparisons to literal values; keep the literal text verbatim.
        atom=rf"{re.escape(x)}\.{word}\s*(?:=|>=|<=|>|<)\s*(?:'[^'\\]*'|[-+]?[0-9]+(?:\.[0-9]+)?)"
        if not re.fullmatch(atom+rf'(?:\s+AND\s+{atom})*',m['cond'].strip(),re.I):continue
        query=(f"MATCH ({x}:{m['label']}) WHERE {x}.{m['key']} IS NOT NULL "
               f"RETURN {x}.{m['key']} AS {group}, count(CASE WHEN {m['cond']} THEN 1 END) AS {m['cnt']} "
               f"ORDER BY {group} ASC")
        return kind,clauses,query
    return None

shape=re.compile(prefix+r'(?P<tail>WITH\s+(?P=grp),\s*sum\(CASE WHEN (?P<condition>.+?) THEN 1 ELSE 0 END\)\s+AS\s+(?P<count>\w+)\s+RETURN\s+(?P=grp)(?:\s+AS\s+(?P<out>\w+))?,\s*(?P=count)\s+ORDER BY\s+(?P<sort>\w+)(?: ASC)?\s*;?)',re.I)

def edit(q):
    m=shape.fullmatch(q or '')
    if not m or m['r']==m['grp'] or not re.search(r'\b'+m['r']+r'\.',m['condition']):return None
    if m['sort'] not in [m['grp'],m['out']]:return None
    return (f"MATCH ({m['r']}:{m['label']}) WITH {m['r']}, {m['r']}.{m['key']} AS {m['grp']} "
            f"WHERE {m['grp']} IS NOT NULL " + m['tail'])

literal=re.compile(r"""'(?:\\.|''|[^'\\])*'|"(?:\\.|""|[^"\\])*" """.strip())

node=r'\(\s*(\w*)\s*(?::\s*(\w+)\s*)?(?:\{[^{}()]*\}\s*)?\)'

edge=re.compile(r'(?='+node+r'\s*(?P<left><-|-)(?P<middle>\s*\[\s*(?:\w+\s*)?:\s*(?P<rel>\w+)\s*\]\s*)(?P<right>->|-)\s*'+node+r')')

def table(sc):
    rel=sc.get('relations',sc.get('relationships',[]));out=defaultdict(set)
    if isinstance(rel,dict):
        data=[(name,v.get('domain'),v.get('range')) for name,v in rel.items() if isinstance(v,dict)]
    elif isinstance(rel,list):
        data=[(v.get('label') or v.get('type'),v.get('subj_label') or v.get('start'),v.get('obj_label') or v.get('end')) for v in rel if isinstance(v,dict)]
    else:data=[]
    for name,l,r in data:
        if all(isinstance(x,str) and x for x in (name,l,r)):out[name].add((l,r))
    return out

def ports(sc,q):
    if not q:return None
    scrub=literal.sub(lambda m:' '*(m.end()-m.start()),q)
    if any(x in scrub for x in ('//','/*','`')) or re.search(r'\b(?:UNION|CALL|EXISTS)\b',scrub,re.I):return None
    types=defaultdict(set)
    for m in re.finditer(node,scrub):
        if m[1] and m[2]:types[m[1]].add(m[2])
    rebound={m[1] for m in re.finditer(r'\bAS\s+(\w+)',scrub,re.I)}
    def typ(var,label):
        if label:return label
        ls=types.get(var,());return next(iter(ls)) if len(ls)==1 and var not in rebound else None
    defs=table(sc);edits=[]
    for m in edge.finditer(scrub):
        l=typ(m[1],m[2]);r=typ(m[7],m[8]);a=m['left'];b=m['right']
        if not l or not r or l==r or (a,b) not in {('-','->'),('<-','-')}:continue
        src,tgt=(l,r) if b=='->' else (r,l)
        if (src,tgt) in defs[m['rel']] or (tgt,src) not in defs[m['rel']]:continue
        start,end=m.start('left'),m.end('right');mid=q[m.start('middle'):m.end('middle')]
        edits.append((start,end,('<-'+mid+'-' if b=='->' else '-'+mid+'->')))
    for i,j,v in reversed(edits):q=q[:i]+v+q[j:]
    return q if edits else None
def apply_contracts(notes, schema, query):
    """Run after final Cypher construction, before execution. Return the query and applied checks."""
    if not query or not isinstance(notes, dict) or not isinstance(notes.get("intent"), dict):
        return query, []
    checks = []
    text = " ".join(value for value in notes["intent"].values() if isinstance(value, str))
    if re.search(r"\bzero\b|\bno matching\b", text, re.I):
        fixed = repair(notes, query)
        if fixed:
            kind, _, query = fixed
            checks.append(kind)
        else:
            scoped = edit(query)
            if scoped:
                query = scoped
                checks.append("scope")
    oriented = ports(schema, query)
    if oriented:
        query = oriented
        checks.append("typed_endpoints")
    return query, checks


def finalize_generation(public, notes, final):
    """Adapt one saved generation record for the existing database execution stage."""
    import hashlib

    before = final.get("query")
    query, applied = apply_contracts(notes, public["schema"], before)
    source = hashlib.sha256((before or "").encode("utf-8")).hexdigest()
    if final.get("response_sha") != source:
        raise ValueError("Generation record and original query digest disagree")
    return dict(final, query=query, response_sha=hashlib.sha256((query or "").encode("utf-8")).hexdigest(),
                parent_query_sha=source, transfer_version="query_transfer_v1", transfer_checks=applied)


if __name__ == "__main__":
    import json
    import sys

    payload = json.load(sys.stdin)
    result = finalize_generation(payload["public"], payload["notes"], payload["final"])
    json.dump(result, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
