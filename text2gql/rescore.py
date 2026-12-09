"""Recover fingerprinted predictions or grade authorized TuGraph observations offline."""
import argparse
import ast
import gzip
import hashlib
import json
import tarfile
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
SAMPLE = 'text2gql:e8c150257ffa69c0f790ff1e'
PINS = {
    'ours_adaptive': ('dual', '6eae558b23ffa4e2e4fac293b538b25c22d4153ba0338bedaccb48442da0618c'),
    'adaptive': ('adaptive', '581180a7c9757da8eda42e56b1b70a77dd7c9a20e9b9fe0be25f4c151cdafa34'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(path, expected):
    d = hashlib.sha256()
    with path.open('rb') as f:
        for piece in iter(lambda: f.read(1024 * 1024), b''):
            d.update(piece)
    if d.hexdigest() != expected:
        raise ValueError('Input digest mismatch: ' + path.name)


def check(ok, error):
    if not ok:
        raise ValueError(error)


def members(path, wanted, links):
    # Never extract archive paths onto disk. Resolve TAR hard links inside the archive.
    def resolve(name):
        seen = set()
        while name in links:
            check(name not in seen, 'hard-link cycle')
            seen.add(name)
            name = links[name]
        return name

    resolved = {n: resolve(n) for n in wanted}
    pending = set(resolved.values())
    found = {}
    with tarfile.open(path, 'r|gz') as tar:
        for m in tar:
            if m.name in pending and m.isfile():
                found[m.name] = json.load(tar.extractfile(m))
                pending.remove(m.name)
                if not pending:
                    break
    check(not pending, 'unresolved prediction/observation member')
    return {n: found[t] for n, t in resolved.items()}


def source_records(path, source, uid, count, want_observations):
    stems = [f'positions/{source}/same/{uid}/turn{n}' for n in range(count)]
    links = {}
    with tarfile.open(path, 'r|gz') as tar:
        for m in tar:
            if m.islnk():
                links[m.name] = m.linkname
    names = [s + '/query.json' for s in stems]
    if want_observations:
        names += [s + '/observation.json' for s in stems]
    data = members(path, names, links)
    queries = [data[s + '/query.json'] for s in stems]
    if not want_observations:
        return queries, []
    obs = [data[s + '/observation.json'] for s in stems]
    for q, o in zip(queries, obs):
        check(o['query_sha'] == q['query_sha'] and o['snapshot'] == q['snapshot'], 'observation/query binding')
    refs = [o['db_receipt'] + '/obs.json' for o in obs]
    saved = members(path, refs, links)
    return queries, [saved[n] for n in refs]


def get_comparator(code):
    check(sha(code) == 'f88f10991941002a9a2fd9f3b8bdb49a2751705331fe717ee9fe5f5e9d59ced8',
          'expected original ea_cypher.py bytes')
    cls, = (n for n in ast.parse(code).body if isinstance(n, ast.ClassDef) and n.name == 'ExecutionEvaluator')
    fn, = (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'compare_results')
    # Import only the independently pinned, pure comparator (the full module requires a graph driver).
    namespace = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), '<frozen comparator>', 'exec'), namespace)
    return namespace['compare_results']


def grade(compare, gold, observed):
    check(gold.get('status') == 'EXECUTED' and gold.get('complete') is True, 'reference incomplete')
    check(observed.get('status') == 'REPLIED', 'unresolved database transport')
    answer = observed['answer']
    if answer.get('status') != 'EXECUTED' or answer.get('complete') is not True:
        return 'M'

    def records(result):
        width = len(result['columns'])
        check(all(isinstance(row, list) and len(row) == width for row in result['rows']), 'row width')
        return [{str(i): value for i, value in enumerate(row)} for row in result['rows']]

    expected, actual = records(gold), records(answer)
    if len(gold['columns']) != len(answer['columns']):
        return 'W'
    return 'C' if compare(None, expected, actual) else 'W'


def read_item(path, item_id):
    with gzip.open(path, 'rt', encoding='utf-8') as data:
        hits = [r for r in map(json.loads, data) if r['id'] == item_id]
    check(len(hits) == 1, 'expected exactly one item in ' + path.name)
    return hits[0]


def recover(opts):
    source, expected = PINS[opts.arm]
    pin(opts.archive, expected)
    ledger = read_item(HERE / 'trajectories.jsonl.gz', opts.item)
    pin(HERE / 'repair_fingerprints.jsonl.gz', 'd885704760b9ca06d4181edd20ede3b5772b7942d611aaff4799919fc08f502d')
    with gzip.open(HERE / 'repair_fingerprints.jsonl.gz', 'rt', encoding='utf-8') as stream:
        repairs = sorted((r for r in map(json.loads, stream) if r['id'] == opts.item and r['arm'] == opts.arm),
                         key=lambda r: r['turn'])
    check(repairs and all(r['after_query_sha'] for r in repairs), 'select a repair trajectory with delivered queries at all turns')
    hashes = [repairs[0]['before_query_sha']]
    for n, r in enumerate(repairs, 1):
        check(r['turn'] == n and r['before_query_sha'] == hashes[-1], 'adjacent repair query')
        hashes.append(r['after_query_sha'])
    grades = ledger[opts.arm]['grades']
    check(len(grades) == len(hashes), 'turn counts')
    cohort = read_item(HERE.parent / 'data/items.jsonl.gz', opts.item)
    check(cohort['graph'] == ledger['graph'] and cohort['grades'][opts.arm] == grades[-1], 'public scorecard')
    queries, observations = source_records(opts.archive, source, opts.item.partition(':')[2], len(grades), bool(opts.score_assets))
    gold, compare = None, None
    if opts.score_assets:
        pin(opts.score_assets, 'fb0d7dc5b87b2f911f4368b0683c685502e09d2335534af9f7fde21abec2db71')
        with zipfile.ZipFile(opts.score_assets) as z:
            compare = get_comparator(z.read('comparators/Text2GQL/ea_cypher.py'))
            with z.open('REFERENCES.jsonl') as f:
                ref, = (r for r in map(json.loads, f) if r['position_id'] == opts.item)
        check(ref['benchmark'] == 'Text2GQL' and ref['policy']['reference_status'] == 'VALID', 'qualified reference')
        check(ref['reference']['query_sha256'] == ref['policy']['reference_query_sha256'], 'reference identity')
        gold = ref['reference']['answer']
    results, exports = [], []
    for n, q in enumerate(queries):
        check(q['id'] == opts.item and q['turn'] == n and q['graph'] == cohort['graph'], 'item, graph, turn')
        check(all(r['snapshot_sha'] == cohort['snapshot'] == q['snapshot'] for r in repairs), 'snapshot')
        check(sha(q['query'].encode('utf-8')) == q['query_sha'] == hashes[n], 'query digest')
        result = {'turn': n, 'query_sha256': hashes[n], 'frozen_grade': grades[n]}
        if compare:
            result['rescored_observation'] = grade(compare, gold, observations[n])
            check(result['rescored_observation'] == grades[n], 'rescored observation')
        results.append(result)
        exports.append({k: q[k] for k in ('id', 'turn', 'graph', 'snapshot', 'query', 'query_sha')})
    if opts.export_to:
        opts.export_to.mkdir(parents=True, exist_ok=False)
        for n, query in enumerate(exports):
            (opts.export_to / f'turn{n}.json').write_text(json.dumps(query, ensure_ascii=False) + '\n', encoding='utf-8')
    return {'id': opts.item, 'arm': opts.arm, 'turns': results, 'new_database_executions': 0}


def score_supplied(opts):
    ref = json.loads(opts.reference.read_bytes())
    obs = json.loads(opts.observation.read_bytes())
    known = read_item(HERE.parent / 'data/items.jsonl.gz', ref['id'])
    check(known['benchmark'] == 'Text2GQL', 'expected a Text2GQL item')
    for field in ('id', 'graph', 'snapshot'):
        check(ref[field] == obs[field] == known[field], 'identity: ' + field)
    result = grade(get_comparator(opts.comparator.read_bytes()), ref['answer'], obs)
    return {'id': known['id'], 'graph': known['graph'], 'grade_of_supplied_observation': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    cmd = commands.add_parser('recover', help='Inspect a delivered trajectory using the original authorized archive.')
    cmd.add_argument('--arm', choices=PINS, required=True)
    cmd.add_argument('--archive', type=Path, required=True)
    cmd.add_argument('--item', default=SAMPLE)
    cmd.add_argument('--score-assets', type=Path, help='Original reference and comparator bundle for rescoring old observations.')
    cmd.add_argument('--export-to', type=Path, help='Write the verified predictions into a NEW local directory.')
    cmd = commands.add_parser('score', help='Compare an independently obtained DB observation with a supplied execution reference.')
    cmd.add_argument('--reference', type=Path, required=True)
    cmd.add_argument('--observation', type=Path, required=True)
    cmd.add_argument('--comparator', type=Path, required=True, help='Original ea_cypher.py; the checker pins its content.')
    opts = parser.parse_args()
    print(json.dumps(recover(opts) if opts.command == 'recover' else score_supplied(opts), indent=2))


if __name__ == '__main__':
    main()


