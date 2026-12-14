# Recover the CypherBench and Text2GQL question cohorts

The two upstream sources below supply the original questions. The accompanying [locator file](data/cb_text2gql_locations.jsonl.gz) contains only a review item ID, a source filename and a **zero-based JSON array index**. On 2026-12-06 all 2,328 CypherBench and 3,783 Text2GQL entries matched the frozen graph, native task ID and UTF-8 question digest. The check used only the public sources and this package. Database imports, reference comparisons and model inference are separate steps.

1. Download [CypherBench `test.json` at the checked revision](https://huggingface.co/datasets/megagonlabs/cypherbench/resolve/fd80c26a9f5447e4c9ba952cc70575544117306c/test.json). Its 2,348 records span the seven test graphs. The frozen denominator selects 2,328. Source fields are `graph`, `qid` and `nl_question`. The same-revision [dataset card](https://huggingface.co/datasets/megagonlabs/cypherbench/blob/fd80c26a9f5447e4c9ba952cc70575544117306c/README.md) identifies the dataset license as Apache-2.0 and the graph source as Wikidata. Cite [the original CypherBench authors, ACL 2025](https://aclanthology.org/2025.acl-long.438/).
2. Download [Text2GQL-Bench_dataset.zip](https://tugraph-web.oss-cn-beijing.aliyuncs.com/tugraph/datasets/text2gql/Text2GraphQueryBenchmark/Text2GQL-Bench_dataset.zip) from the authors' [dataset instructions](https://github.com/ldbc/Text2GraphQuery-DataGen/blob/7cd94dfa39102bf97753177e52ad6181a1f1e373/README.md#generated-benchmark-dataset). The archive checked here is 953,926,289 bytes. The six original Cypher test arrays contain 3,826 records. Use the 3,783 indicated by the locators. The graph is the name immediately below `dataset/test/`. The native ID and question are in `id` and `initial_question`. File paths in the locator preserve source capitalization. Cite [the original Text2GQL-Bench authors, v1](https://arxiv.org/abs/2602.11745v1). Its [Apache-2.0 generator license](https://github.com/ldbc/Text2GraphQuery-DataGen/blob/7cd94dfa39102bf97753177e52ad6181a1f1e373/LICENSE) covers the code repository. We found no license or attribution file in the separately hosted ZIP's 1,442-member directory. Use the authors' archive directly.

The linked CypherBench revision and Text2GQL member digests identify the public copies tested for this recovery. The study's own item fingerprints identify its evaluated questions. The hashes below cover the complete JSON file bytes after decompression from any transport or outer ZIP.

| Source JSON | Original entries | Frozen entries | SHA-256 |
|---|---:|---:|---|
| CypherBench `test.json` | 2,348 | 2,328 | `e55cb853bde5ad893a5dcfa2ba38118051c7d8faa9a0d91b3d77a097c13f72f4` |
| Text2GQL Financial_Payment | 776 | 769 | `1bce7b10e652365245c8743f10cc11871de0625616b468a0243fcf65945cafff` |
| Text2GQL Information_Technology_IT_Asset_Management | 726 | 721 | `783fe3b655420cdce6fbe002895c8cd926a785661566840792b33305d8ce8ad4` |
| Text2GQL Knowledge_Graph_Geography | 642 | 627 | `45cfe68eb6462556273682f625e08b6081315244a2fca6195d588f2f15729cb8` |
| Text2GQL Manufacturing_BOM(Bill_Of_Materials) | 489 | 479 | `e6779eca47ce4836f74021b8160794430ec47dd2f103af3dd96343ff07835d11` |
| Text2GQL Manufacturing_Production_Process | 596 | 593 | `07b53aa6f6fb02030b5d6bd71d38a7946c974e925597899e2d52e7588c580e72` |
| Text2GQL Social_Network_Twitter | 597 | 594 | `4324f2505480136bc0b3d3338319e5979ee1f20378a175ae645f9286180a927a` |

## Verify a local download

Run the following Python from the extracted review package root with `test.json` and `Text2GQL-Bench_dataset.zip` in the current directory, or adjust the two input paths. Only the native task ID is NFKC-normalized. Hash the exact question text as UTF-8, without case folding, trimming, Unicode normalization or a trailing newline.

```python
import gzip
import hashlib
import json
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

def json_lines(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)

banks = {"CypherBench", "Text2GQL"}
items = {r["id"]: r for r in json_lines("data/items.jsonl.gz") if r["benchmark"] in banks}
checked = set()
used_offsets = set()
with zipfile.ZipFile("Text2GQL-Bench_dataset.zip") as archive:
    arrays = {"test.json": json.loads(Path("test.json").read_bytes())}
    for location in json_lines("data/cb_text2gql_locations.jsonl.gz"):
        item = items[location["id"]]
        name, index = location["file"], location["index"]
        assert item["id"] not in checked and (name, index) not in used_offsets
        if name not in arrays:
            arrays[name] = json.loads(archive.read(name))
        row = arrays[name][index]
        if item["benchmark"] == "CypherBench":
            graph, task_id, question = row["graph"], row["qid"], row["nl_question"]
        else:
            graph, task_id, question = name.split("/")[2], row["id"], row["initial_question"]
        assert graph == item["graph"]
        assert unicodedata.normalize("NFKC", str(task_id)) == item["task_id"]
        assert hashlib.sha256(question.encode("utf-8")).hexdigest() == item["question_sha256"]
        checked.add(item["id"])
        used_offsets.add((name, index))
assert checked == set(items)
assert Counter(item["benchmark"] for item in items.values()) == {"CypherBench": 2328, "Text2GQL": 3783}
print("All 6,111 question identities verified.")
```
