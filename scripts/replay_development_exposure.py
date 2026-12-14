"""Recompute development-panel unions and paired flips from portable item ledgers."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path


def rows(path):
    with gzip.open(path, 'rt', encoding='utf8') as f:
        return [json.loads(line) for line in f]


def paired(items, base, target):
    if not items:
        return None
    flips = Counter((item['grades'][base] == 'C', item['grades'][target] == 'C') for item in items)
    rescued = flips[False,True]
    harmed = flips[True,False]
    return {'R': rescued, 'H': harmed, 'net': rescued-harmed}


def analyze(grades_path, exposure_path):
    ledger = {r['id']:r for r in rows(grades_path)}
    all_rows = rows(exposure_path)
    exp = {r['id']:r for r in all_rows}
    assert len(exp) == len(all_rows)
    assert {k for k,r in exp.items() if r['in_evaluation']} == ledger.keys()
    eight = {k for k,r in exp.items() if r['eight_panels']}
    zog280 = {k for k,r in exp.items() if 'zog_development_280' in r['indexed_slices']}
    old159 = {k for k,r in exp.items() if 'osdb159_first_round' in r['indexed_slices']}
    tagged = {k for k,r in exp.items() if r['indexed_slices']} | eight
    broad = {k for k,r in exp.items() if r['prior_bank_analyses']}
    comparisons = {'checks_without_notes':('no_notes_pure','no_notes'),'checks_with_notes':('pure','ours'),
                   'notes_checked':('no_notes','ours'),'notes_unchecked':('no_notes_pure','pure')}
    result = {'eight_union':len(eight), 'eight_in_evaluation':len(eight & ledger.keys()),'by_benchmark':{}}
    for b in sorted({r['benchmark'] for r in ledger.values()}):
        ids = {k for k,r in ledger.items() if r['benchmark']==b}
        subsets = {'all':set(), 'outside_eight':eight,
                   'outside_eight_and_zog280':eight|zog280,'outside_eight_zog280_and_osdb159':eight|zog280|old159,
                   'outside_indexed_slices':tagged,'strict_zero_prior_bank_contact':broad|tagged}
        counts = {}
        for name,seen in subsets.items():
            kept = sorted(ids - seen)
            results = [ledger[k] for k in kept]
            counts[name] = {'contact':len(ids)-len(kept),'N':len(kept),
                            **{key:paired(results,*arms) for key,arms in comparisons.items()}}
        result['by_benchmark'][b] = counts
    result['zog_eight_and_280_intersection'] = len(eight & zog280)
    result['zog_eight_and_280_union'] = len((eight|zog280)&{k for k,r in ledger.items() if r['benchmark']=='ZOGRASCOPE'})
    zog_rows = [r for r in sorted(ledger.values(), key=lambda x: x['id']) if r['benchmark']=='ZOGRASCOPE']
    by_off = {}
    for r in zog_rows:
        by_off.setdefault(r['official_id'], []).append(r)
    dedup_h = {}
    for key, (a, b) in (('checks_without_notes', ('no_notes_pure', 'no_notes')), ('checks_with_notes', ('pure', 'ours'))):
        dedup_h[key] = {
            'H_first': sum(rs[0]['grades'][a]=='C' and rs[0]['grades'][b]!='C' for rs in by_off.values()),
            'H_any': sum(any(x['grades'][a]=='C' for x in rs) and not any(x['grades'][b]=='C' for x in rs) for rs in by_off.values()),
            'H_all': sum(all(x['grades'][a]=='C' for x in rs) and not all(x['grades'][b]=='C' for x in rs) for rs in by_off.values()),
        }
        assert dedup_h[key] == {'H_first': 0, 'H_any': 0, 'H_all': 0}
    exposed_off = {ledger[k]['official_id'] for k in ((eight | zog280) & {r['id'] for r in zog_rows})}
    unexp_zog = [r for r in zog_rows if r['official_id'] not in exposed_off]
    unexp_off_n = len({r['official_id'] for r in unexp_zog})
    result['zog_official_id_audit'] = {
        'distinct_official_ids': len(by_off),
        'dedup_rule_invariant_harm': dedup_h,
        'unexposed_distinct_official_ids': unexp_off_n,
        'unexposed_records': len(unexp_zog),
        'checks_without_notes': paired(unexp_zog, 'no_notes_pure', 'no_notes'),
        'checks_with_notes': paired(unexp_zog, 'pure', 'ours'),
    }
    assert len(by_off) == 2652 and unexp_off_n == 2094 and len(unexp_zog) == 2585
    assert result['zog_official_id_audit']['checks_without_notes'] == {'R': 117, 'H': 0, 'net': 117}
    assert result['zog_official_id_audit']['checks_with_notes'] == {'R': 126, 'H': 0, 'net': 126}
    assert result['eight_union']==1715 and result['zog_eight_and_280_intersection']==20
    assert result['zog_eight_and_280_union']==569
    assert all(scopes['strict_zero_prior_bank_contact']['N']==0 for scopes in result['by_benchmark'].values())
    return result


if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--items', type=Path, default=root/'data/items.jsonl.gz')
    parser.add_argument('--exposure', type=Path, default=root/'data/development_exposure.jsonl.gz')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    output = json.dumps(analyze(args.items,args.exposure),indent=2)+'\n'
    if args.output:
        args.output.write_text(output,encoding='utf8')
    else:
        print(output,end='')
