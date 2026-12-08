"""Render the paired OSDB running example from the public, reduced case record."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

DATA = Path(__file__).resolve().parents[1] / "data"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-file", type=Path, default=DATA / "fig1_osdb_case.json")
    parser.add_argument("--items", type=Path, default=DATA / "items.jsonl.gz")
    parser.add_argument("--questions-zip", type=Path,
                        help="Also verify the source question in OSDB-STKG Challenge-3500 v1.0.0")
    parser.add_argument("--output", type=Path, default=Path("fig1_running_example.pdf"))
    args = parser.parse_args()
    case = json.loads(args.case_file.read_text(encoding="utf-8"))
    with gzip.open(args.items, "rt", encoding="utf-8") as stream:
        row, = [item for item in map(json.loads, stream) if item["id"] == case["id"]]
    if row["question_sha256"] != case["question_sha256"] or row["benchmark"] != "OSDB-STKG":
        raise ValueError("Question fingerprint or benchmark disagrees with the frozen ledger")
    if row["rules"]:
        raise ValueError("The frozen ledger attributes a rule change to this example")
    excerpts = case["role_excerpts"]
    if args.questions_zip:
        with ZipFile(args.questions_zip) as archive, archive.open("questions.jsonl") as stream:
            source, = [q for q in map(json.loads, stream) if q["id"] == case["id"]]
        digest = hashlib.sha256(source["question"].encode("utf-8")).hexdigest()
        if digest != row["question_sha256"] or source["graph"] != row["graph"]:
            raise ValueError("The release question or graph differs from the frozen ledger")
        if any(phrase not in source["question"] for phrase in excerpts):
            raise ValueError("A quoted role is absent from the release question")
    for name, keys in (("without_note", ("no_notes_pure", "no_notes")),
                       ("with_note", ("pure", "ours"))):
        arm = case[name]
        if any(row["grades"][key] != arm["grade"] for key in keys) or arm["postprocessing_edits"]:
            raise ValueError(f"Outcome or edit count disagrees with the saved example: {name}")
    if any(case["with_note"][key] != value for key, value in case["reference"].items()):
        raise ValueError("The answer and reference fingerprints or row counts differ")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"pdf.fonttype":42,"font.family":"DejaVu Sans","font.size":8})
    fig=plt.figure(figsize=(8.6,3.45))
    ax=fig.add_axes((0,0,1,1))
    ax.axis("off")
    def put(x,y,text,**kwargs):
        ax.text(x,y,text,transform=ax.transAxes,va="top",**kwargs)

    put(.018,.985,"Question (paraphrase)",weight="bold",fontsize=9.3)
    put(.018,.917,case["paraphrase"],fontsize=8.8)
    put(.018,.834,"Roles in the question and saved note",weight="bold")
    put(.018,.777,'Reference record: “' + excerpts[0] + '”     •     Merge record: “' + excerpts[1] + '”',fontsize=8.5)
    ax.plot([.018,.982],[.708,.708],transform=ax.transAxes,color="#999999",lw=.65)
    ax.plot([.498,.498],[.060,.680],transform=ax.transAxes,color="#cccccc",lw=.65)
    for x,arm_name,title,color in ((.018,"without_note","NoNotes","#984d32"),
                                  (.516,"with_note","With the saved note","#15655c")):
        arm=case[arm_name]
        put(x,.678,title,weight="bold",fontsize=9.4,color=color)
        # Display exact substrings of the issued query; ellipses mark omitted clauses.
        a, b, c, d, e, f = arm["query_excerpts"]
        lines = [a, "\u2026", b, "     " + c, d, "\u2026", e, "\u2026", f, "\u2026"]
        for idx,line in enumerate(lines):
            put(x,.598-.045*idx,line,fontsize=7.5,fontfamily="DejaVu Sans Mono",
                weight="bold" if idx==2 else "normal",color=color if idx==2 else "#24282b")
        result=f"{arm['row_count']} rows"
        grade={"W":"incorrect","C":"correct"}[arm["grade"]]
        put(x,.124,"Execution: "+result+" ("+grade+")",weight="bold",fontsize=8.5,color=color)
    put(.018,.042,"Issued Cypher excerpts. Ellipses mark omitted clauses; line breaks are adjusted.",fontsize=7.1,color="#50575a")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output,bbox_inches="tight",pad_inches=.04)
    plt.close(fig)


if __name__=="__main__":
    main()
