"""Verify same-draft rewrites and frozen cohort statistics using portable evidence."""
from collections import Counter,defaultdict
import gzip,json
from pathlib import Path

def read(path):
    with gzip.open(path,'rt',encoding='utf8') as f:
        return [json.loads(s) for s in f]

def run(root):
    data=root/'data'
    items={x['id']:x for x in read(data/'items.jsonl.gz')}
    flags={x['id']:x for x in read(data/'no_note_check_receipts.jsonl.gz')}
    assert set(flags)==set(items)
    out=defaultdict(lambda:defaultdict(Counter))
    for k,item in items.items():
        receipt=flags[k]
        assert bool(receipt['actions'])==receipt['query_changed']
        grades=item['grades']
        for arm,rewritten,left,right in [('no_notes',receipt['query_changed'],'no_notes_pure','no_notes'),('notes',bool(item['rules']),'pure','ours')]:
            for group in ['All',item['benchmark']]:
                c=out[group][arm]
                c['N']+=1
                c['rewritten']+=rewritten
                c['R']+=grades[left]!='C' and grades[right]=='C'
                c['H']+=grades[left]=='C' and grades[right]!='C'
    assert out==json.loads((root/'results/rewrite_counts.json').read_bytes())
    flags=read(data/'reference_profile_flags.jsonl.gz')
    assert {r['id'] for r in flags}=={k for k,x in items.items() if x['benchmark']=='OSDB-STKG'}
    profile={k:sum(x[k] for x in flags) for k in ('event_time','distinct','multiple_match')}
    meta=json.loads((root/'results/cohort_lineage.json').read_bytes())
    assert profile==meta['reference_stats']['counts']
    errors=read(data/'errors.jsonl.gz')
    pool={b:[] for b in {x['benchmark'] for x in items.values()}}
    import hashlib
    for k,x in items.items():
        if x['grades']['ours']!='C':
            pool[x['benchmark']].append(k)
    order=lambda k:hashlib.sha256(('ch7-stage-diag-200-v1|'+k).encode()).digest()
    assert {x['id'] for x in errors}=={k for v in pool.values() for k in sorted(v,key=order)[:40]}
    assert all(x['grade']==items[x['id']]['grades']['ours'] for x in errors)
    assert sum(x['grade']=='W' and x['flags'].get('executed_empty',False) for x in errors)==47
    wire=json.loads((root/'data/wire_samples.json').read_bytes())['samples']
    intent=[r for r in wire if r['stage']=='intent']
    assert len(wire)==60 and len(intent)==13
    assert all(r['matched_claim'] for r in wire)
    assert all(r['complete_messages_equal_q_schema_only_constructor'] for r in intent)
    return {'rewrites':out,'OSDB_reference_profile':profile,'error_sample':meta['error_sample']}
