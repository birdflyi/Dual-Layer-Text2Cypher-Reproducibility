"""Carry an explicit aggregate owner and an explicitly requested absent group through Cypher."""
import hashlib
import re
import query_transfer_v2 as base
from query_transfer_either_v2 import either_count
from query_transfer_v1 import finalize_generation as v1

def derive(question, notes, query):
    if not query:
        return query, []
    adjusted = notes
    for match in base.sum_by.finditer(query):
        labels = set(re.findall(r'\(\s*'+re.escape(match['member'])+r'\s*:\s*('+base.ident+r')\b',query[:match.start()]))
        if len(labels) != 1:
            continue
        unit = re.escape(next(iter(labels)))
        if re.search(r'\b(?:per|each|by)\s+(?:the\s+)?'+unit+r's?\b',question,re.I):
            continue
        pattern = r'\bonce\s+per\s+(?:the\s+)?'+unit+r's?\b'
        intent = {k: re.sub(pattern,'counted once',v,flags=re.I) if isinstance(v,str) else v for k,v in notes.get('intent',{}).items()}
        adjusted = dict(notes,intent=intent)
        break
    g, gwhy = base.grain(question,adjusted,query)
    result, swhy = base.scope(question,notes,g)
    if not swhy:
        group = re.search(r'\bWITH\s+(?:DISTINCT\s+)?\w+\.\w+\s+AS\s+(\w+)\s+(?=MATCH\b)',g,re.I)
        if group:
            alias = group[1]
            synthetic = g[:group.end()]+'WITH '+alias+' '+g[group.end():]
            probe, reason = base.scope(question,notes,synthetic)
            expect = g[:group.end()]+'WITH '+alias+' OPTIONAL '+g[group.end():]
            if reason == 'preserve_absent_matches' and expect == probe:
                result = g[:group.end()]+'OPTIONAL '+g[group.end():]
                swhy = reason
    both = either_count(question,notes,result)
    return both, [tag for tag in (gwhy,swhy,'either_endpoint' if both!=result else None) if tag]

def finalize_generation(public, notes, final):
    if final.get('transfer_version') == 'query_transfer_v21':
        raise ValueError('Already finalized with v21')
    prior = final if final.get('transfer_version') == 'query_transfer_v1' else v1(public,notes,final)
    if hashlib.sha256((prior.get('query') or '').encode()).hexdigest()!=prior['response_sha']:
        raise ValueError('Invalid input query digest')
    query, why = derive(public['question'], notes, prior.get('query'))
    return dict(prior,query=query,response_sha=hashlib.sha256((query or '').encode()).hexdigest(),
                transfer_parent_sha=prior['response_sha'],transfer_version='query_transfer_v21',
                transfer_checks=[*prior.get('transfer_checks',[]),*why])
