"""Experimental downstream contracts applied to a fixed upstream generation, with no score inputs."""
import re
from query_transfer_v1 import finalize_generation
ident=r'[A-Za-z_]\w*'
extrema=re.compile(rf'\bWITH\s+(?P<row>{ident})\s*,\s*(?P<op>min|max)\s*\(\s*(?P=row)\.(?P<prop>{ident})\s*\)\s+AS\s+(?P<alias>{ident})\s+',re.I)
sum_by=re.compile(rf'\bWITH\s+(?P<holder>{ident})\s*,\s*(?P<member>{ident})\s*,\s*sum\(\s*(?P=member)\.(?P<val>{ident})\s*\)\s+AS\s+(?P<amount>{ident})(?=\s+(?:WHERE|RETURN)\b)',re.I)
absence=re.compile(rf'(?P<group>\bWITH\s+(?:DISTINCT\s+)?(?P<owner>{ident})\s+)MATCH(?P<pattern>\s*\(\s*(?P<record>{ident})\s*:\s*{ident}\s*\)\s+WHERE\s+(?:(?!\b(?:MATCH|WITH|RETURN|UNION|CALL|UNWIND|OPTIONAL)\b).)+?\bWITH\s+(?P=owner)\s*,\s*count\(\s*(?P=record)\s*\)\s+AS\s+(?P<n>{ident})\s+WHERE\s+(?P=n)\s*=\s*0\b)',re.I|re.S)
def text_of(notes):
    return ' '.join(x for x in notes.get('intent',{}).values() if isinstance(x,str))
def scalar_return(tail,var):
    return re.fullmatch(rf'RETURN\s+(?:DISTINCT\s+)?{re.escape(var)}(?:\s+AS\s+{ident})?\s*;?',tail.strip(),re.I)
def grain(question,notes,q):
    if not q:return q,None
    text=text_of(notes)
    for m in extrema.finditer(q):
        if re.search(r'\b(?:each|per|grouped by|group by|for every)\b',question+' '+text,re.I):continue
        cue=r'\b(?:youngest|earliest|oldest|lowest|least|smallest|minimum|min)\b' if m['op'].lower()=='min' else r'\b(?:oldest|latest|highest|largest|most recent|maximum|max)\b'
        if not all(re.search(cue,part,re.I) for part in (question,text)):continue
        v,prop,a=m['row'],m['prop'],m['alias'];tail=q[m.end():];aggregate=f"{m['op']}({v}.{prop}) AS {a}"
        if scalar_return(tail,a):return q[:m.start()]+'WITH '+aggregate+' '+tail,'global_scalar'
        pred=rf'WHERE\s+(?:{v}\.{prop}\s*=\s*{a}|{a}\s*=\s*{v}\.{prop})\s+RETURN\b'
        if re.match(pred,tail,re.I) and not re.search(r'\b__eligible_nodes\b',q):
            return q[:m.start()]+f"WITH collect(DISTINCT {v}) AS __eligible_nodes, {aggregate} UNWIND __eligible_nodes AS {v} WITH {v}, {a} "+tail,'eligible_extreme_rows'
    for m in sum_by.finditer(q):
        owner,unit=m['holder'],m['member']
        def label(var):
            ls=set(re.findall(rf'\(\s*{re.escape(var)}\s*:\s*({ident})\b',q[:m.start()]));return next(iter(ls)).lower() if len(ls)==1 else ''
        group=label(owner);item=label(unit);tail=q[m.end():]
        if not group or not item or item==group or owner==unit or re.search(rf'\b{unit}\b',tail):continue
        if not re.search(r'\b(?:total|sum)\b',question,re.I) or not re.search(r'\b(?:total|sum)\b',text,re.I):continue
        if not all(re.search(rf'\b{re.escape(item)}s?\b',s,re.I) and re.search(rf'\b{re.escape(group)}s?\b',s,re.I) for s in (question,text)):continue
        if re.search(rf'\b(?:per|each|by)\s+(?:the\s+)?{re.escape(item)}s?\b',text,re.I):continue
        if not re.search(rf'\bRETURN\s+(?:DISTINCT\s+)?{owner}\.',tail,re.I):continue
        return q[:m.start()]+f"WITH DISTINCT {owner}, {unit} WITH {owner}, sum({unit}.{m['val']}) AS {m['amount']}"+tail,'sum_members_by_owner'
    return q,None
def scope(question,notes,q):
    if not q:return q,None
    text=text_of(notes)
    neg=r'\b(?:no|never|without|not|exclude\w*|absence)\b'
    if all(re.search(neg,x,re.I) for x in (question,text)):
        m=absence.search(q)
        if m and m['owner']!=m['record'] and re.search(r'\b'+m['owner']+r'\b',m['pattern'].split('WHERE',1)[-1].split('WITH',1)[0]) and q[m.end():].strip().upper().startswith('RETURN'):
            return q[:m.start()]+m['group']+'OPTIONAL MATCH'+m['pattern']+q[m.end():],'preserve_absent_matches'
    now=r'\b(?:today|current date|current day)\b'
    if all(re.search(now,x,re.I) for x in (question,text)) and not re.search(r'\b(?:19|20)\d{2}\b',question+' '+text):
        pattern=r"(?P<op>(?:<=|>=|<|>)\s*)date\(\s*['\"]\d{4}-\d{2}-\d{2}['\"]\s*\)"
        if len(re.findall(pattern,q,re.I))==1:return re.sub(pattern,r'\g<op>date()',q,count=1,flags=re.I),'relative_date_bound'
    return q,None
def derive(question,notes,query):
    """Produce the two single-intervention queries and their fixed-order combination."""
    g,why_g=grain(question,notes,query);f,why_f=scope(question,notes,query);both,why_b=scope(question,notes,g)
    return {'grain':g,'scope':f,'combined':both}, {'grain':why_g,'scope':why_f,'combined':[v for v in (why_g,why_b) if v]}
