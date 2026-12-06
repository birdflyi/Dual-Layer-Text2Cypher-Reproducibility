"""Compile an explicitly inclusive endpoint filter before an idempotent distinct count."""
import re
name=r'[A-Za-z_]\w*'
branch=re.compile(rf'CASE WHEN (?P<c1>[^,]+?) THEN (?P<v1>(?P<rec>{name})\.(?P<p1>{name})) WHEN (?P<c2>[^,]+?) THEN (?P<v2>(?P=rec)\.(?P<p2>{name}))(?: ELSE null)? END AS (?P<alias>{name})',re.I)
def either_count(question,notes,q):
    if not q or len(re.findall(r'\bCASE\s+WHEN\b',q,re.I))!=1:return q
    if re.search(r'\b(?:UNWIND|UNION|OPTIONAL|CALL|collect|LIMIT)\b|//|/\*|`',q,re.I):return q
    signal=r'\b(?:either|both)\b.{0,25}?\bendpoints?\b|\bsource or (?:the )?target\b'
    text=' '.join(v for v in notes.get('intent',{}).values() if isinstance(v,str))
    if not all(re.search(signal,v,re.I) and re.search(r'\bdistinct\b|\bunique\b|\bonce\b',v,re.I) for v in (question,text)):return q
    m=branch.search(q)
    if not m or m['p1']==m['p2'] or re.search(rf"\bcandidate_{m['alias']}\b",q,re.I):return q
    # Both arms positively identify the same requested type, on different properties of the same record.
    typed=rf"\b{m['rec']}\.({name})\s*=\s*'([^']+)'"
    left=re.findall(typed,m['c1']);right=re.findall(typed,m['c2'])
    if len(left)!=1 or len(right)!=1 or left[0][0]==right[0][0] or left[0][1]!=right[0][1]:return q
    if not all(re.search(r'\b'+re.escape(left[0][1])+r'\b',v,re.I) for v in (question,text)):return q
    if not re.search(rf'\bcount\(\s*DISTINCT\s+{m["rec"]}\.{name}\s*\)',q[m.end():],re.I):return q
    if re.search(r'\b(?:SUM|AVG|collect|count\s*\((?!\s*distinct))\b',q,re.I):return q
    chunks=re.split(r'(\bWITH\b)',q,flags=re.I)
    for i in range(2,len(chunks),2):
        seg=re.split(r'(\bWHERE\b|\bRETURN\b)',chunks[i],maxsplit=1,flags=re.I)
        prefix=seg[0];hit=branch.search(prefix)
        if not hit:continue
        if not re.fullmatch(r'\s*',prefix[hit.end():]):return q
        alias=hit['alias'];lst='candidate_'+alias
        repl='[CASE WHEN '+hit['c1']+' THEN '+hit['v1']+' END, CASE WHEN '+hit['c2']+' THEN '+hit['v2']+' END] AS '+lst
        head=prefix[:hit.start()]+repl
        op=seg[1] if len(seg)>1 else '';tail=seg[2] if len(seg)>2 else ''
        chunks[i]=head.rstrip()+' UNWIND '+lst+' AS '+alias+(' WITH * ' if op.upper()=='WHERE' else ' ')+op+tail+' '
        return ''.join(chunks)
    return q
