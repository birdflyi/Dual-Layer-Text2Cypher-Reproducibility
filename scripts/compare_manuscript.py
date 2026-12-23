"""Compare the active tables, equations, TikZ plots and embedded vector PDFs of the audited submission snapshot."""
import argparse
import importlib.util
from pathlib import Path
import hashlib
import json
import re
import zipfile

PIN = "3d01cc010590fa223025627b2edbff89a85a2ac3853a07ede9e1620c1a76fa99"
BANKS = ("CypherBench","Text2GQL","MindTheQuery","ZOGRASCOPE","OSDB-STKG")


ROOT = Path(__file__).resolve().parents[1]


def helper(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/"scripts"/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def audit(replay, archive):
    # This is a verifier for one pinned TeX input tree, including disabled blocks.
    # Other snapshots can add conditionals and require a fresh input-tree review.
    if hashlib.sha256(archive.read_bytes()).hexdigest() != PIN:
        raise ValueError("Select the audited source snapshot")
    with zipfile.ZipFile(archive) as z:
        def expand(f):
            s = "\n".join(re.split(r"(?<!\\)%",x)[0] for x in z.read(f).decode("utf8").splitlines())
            s = re.sub(r"\\iffalse.*?\\fi\b","",s,flags=re.S)
            return re.sub(r"\\input\{([^}]+)\}",lambda m:expand(m.group(1)+".tex"),s)
        active = expand("main.tex")
        citations = set(re.findall(r"@\w+\{\s*([^,\s]+),", z.read("references.bib").decode("utf8")))
    tables = {}
    figs = {}
    for kind, block in re.findall(r"\\begin\{(figure\*?|table\*?)\}(.*?)\\end\{\1\}",active,flags=re.S):
        label = re.search(r"\\label\{([^}]+)\}",block)[1]
        (tables if kind.startswith("table") else figs)[label] = block
    findings = {}
    def compare(key, paper, ledger):
        if key in findings:
            raise ValueError("Duplicate test key: " + key)
        findings[key] = {"paper":paper,"ledger":ledger,"match":paper==ledger}
    def cells(block):
        body = block.split(r"\toprule",1)[1].split(r"\bottomrule",1)[0]
        for line in body.split(r"\\"):
            yield re.sub(r"\\(?:textbf)\{([^}]+)\}",r"\1",line).split("&")
    compare("active floating tables",list(tables),[
        "tab:interface_rules", "tab:benchmarks", "tab:overall", "tab:components", "tab:systems"])
    eqs = re.findall(r"\\begin\{equation\}(.*?)\\end\{equation\}", active, re.S)
    compare("active equation forms", [re.sub(r"\s+", "", eq) for eq in eqs], [
        r"n=I(q,S),\qquad"+r"c_0=\mathit{Gen}(P,n),\qquad"+r"c=V(c_0,P,n).\label{eq:pipeline}",
        r"\mathrm{CE}=1000\cdot\frac{G-H}{\Delta"+r"N},\label{eq:ce}",
        r"\Delta"+r"C=K\bigl[(1-\rho)\,r-\rho\,(h_t+h_s)\bigr].\label{eq:zerorow}"])
    # Table 5 summarizes the literature. We verify structure and citation links
    # here without treating the cited systems' descriptions as measured scores.
    t5 = [row for row in cells(tables["tab:systems"]) if len(row)==6]
    keys = re.findall(r"\\cite\{([^}]+)\}", tables["tab:systems"])
    compare("T5 header and system rows", len(t5), 13)
    compare("T5 distinct cited systems", len(set(keys)), 11)
    compare("T5 unresolved citation keys", sorted(set(keys)-citations), [])
    compare("T5 current revision limits", t5[-1][4].strip(), "1--2")
    compare("active figures",len(figs),6)
    compare("T1 direction setup calls",int(re.search(r"(\d+) offline setup calls",tables["tab:interface_rules"])[1]),
            replay["setup_calls"])
    refs=replay["reference_counts"]
    by_b=replay["graph_cluster_intervals"]["by_benchmark"]
    profile=helper("replay_table2").run(ROOT)
    if profile != json.loads((ROOT/"results/table2.json").read_bytes()):
        raise ValueError("Table 2 replay mismatch")
    raw_rows=list(cells(tables["tab:benchmarks"]))
    # The current export has nine physical columns (including Domain).
    header=[re.sub(r"\s+", " ", v.strip()) for v in raw_rows[0]]
    compare("T2 header",header,["Benchmark","Domain","Engine","Graphs","Questions","Schema",
                                r"$"+"{"+r"\geq"+"}2$ "+r"\texttt{MATCH}","Aggr.","Empty ref."])
    observed_t2=[row for row in raw_rows[1:] if len(row)==9]
    for bank,row in zip((*BANKS,"Total"),observed_t2):
        p=profile[bank]
        prefix="T2 "+bank+" "
        name=re.sub(r"\\midrule\s*", "", row[0]).strip().split()[0]
        compare(prefix+"name",name,bank)
        if bank!="Total":
            compare(prefix+"engine",row[2].strip(),"TuGraph" if bank=="Text2GQL" else "Neo4j")
            compare(prefix+"graph ledger",p["graphs"],by_b[bank]["graphs"])
            compare(prefix+"reference ledger",[p["questions"],p["empty"]],
                    [refs[bank]["n"],refs[bank]["empty_references"]])
            compare(prefix+"schema medians",[float(v) for v in row[5].split("/")],
                    [p["labels"],p["relationship_types"]])
        else:
            compare(prefix+"schema not pooled",row[5].strip(),"--")
        for j,k in ((3,"graphs"),(4,"questions")):
            compare(prefix+k,int(row[j].replace(",","")),p[k])
        # The printed table uses clause-level pattern openings (pattern_match_pct).
        # Raw word occurrences remain recorded under table2_measurement.
        for j,k in ((6,"pattern_match_pct"),(7,"aggregation_pct")):
            compare(prefix+k,row[j].strip(),f"{p[k]:.1f}"+r"\%")
        pc,c=re.fullmatch(r"([.\d]+)\\%\s*\((\d+)\)",row[8].strip()).groups()
        compare(prefix+"empty",int(c),p["empty"])
        compare(prefix+"empty_pct",float(pc),p["empty_pct"])
    compare("T2 rows",len(observed_t2),6)
    scorefields=(*BANKS[:4],"Ext-4",BANKS[4],"OSDB-Rw_pct","All-5")
    arms=("ri","filter","direct","enhanced_direct","no_notes","ours","dynamic","ours_five",
          "direct_fb","no_notes_fb","ours_fb","adaptive","ours_adaptive")
    scorelines=[r for r in cells(tables["tab:overall"]) if len(r)==9 and re.fullmatch("[.0-9 ]+",r[1])]
    compare("T3 rows",len(scorelines),13)
    for arm,line in zip(arms,scorelines):
        for field,news in zip(scorefields,line[1:]):
            val=replay["accuracy"][arm][field]
            pct=val if field=="OSDB-Rw_pct" else 100*val["correct"]/val["n"]
            compare("T3 "+arm+" "+field,news.strip(),f"{pct:.2f}")
    pairs=("no_notes_pure -> no_notes","pure -> ours","no_notes_pure -> pure","no_notes -> ours",
           "no_notes_fb -> ours_fb","no_notes -> no_notes_fb","ours -> ours_fb")
    lines=[r for r in cells(tables["tab:components"]) if len(r)==11 and re.fullmatch("[0-9 ]+",r[2])]
    compare("T4 rows",len(lines),7)
    for pair,line in zip(pairs,lines):
        nums=[c.strip().replace("$","") for c in line[2:]]
        for i,part in enumerate(("Ext-4","OSDB-STKG")):
            stat=replay["isolated_interventions"][pair][part]
            for j,field in enumerate(("gain","loss","net","ce_per_1000")):
                actual=nums[4*i+j]
                actual=None if actual=="---" else float(actual)
                compare("T4 "+pair+" "+part+" "+field,actual,stat[field])
        ci=[float(v) for v in re.findall(r"[-+]?\d+\.\d+",nums[-1])]
        compare("T4 "+pair+" CI",ci,by_b["OSDB-STKG"]["contrasts"][pair]["ci95_pp"])
    foot_intervals = re.findall(r"(CB|T2G|MTQ) \$\[([+-]\d+\.\d+), ([+-]\d+\.\d+)\]", tables["tab:components"])
    compare("T4 external intervals",[[k,float(l),float(h)] for k,l,h in foot_intervals],
            [[short,*by_b[b]["contrasts"][pairs[3]]["ci95_pp"]] for short,b in zip(("CB","T2G","MTQ"),BANKS)])
    helper("check_v18").audit_v18(replay,archive,figs,compare)
    f=figs["fig:paired"]
    bars=re.findall(r"\\fill\[(gainblue|lossred)\] \(([-.\d]+),[-.\d]+\) rectangle \(([-.\d]+),[-.\d]+\)",f)
    observed=[round((float(r)-float(l))/.0022)*(1 if col=="gainblue" else -1) for col,l,r in bars]
    expected=[]; signed=[]
    for g in ("Ext-4","OSDB-STKG"):
        for pair in (pairs[0],pairs[3],pairs[5]):
            r=replay["isolated_interventions"][pair][g]
            expected.append(r["gain"])
            if r["loss"]:expected.append(-r["loss"])
            signed.extend([r["gain"]]+([-r["loss"]] if r["loss"] else [])+[r["net"]])
    compare("F3 bar lengths",observed,expected)
    compare("F3 signed annotations",[int(v) for v in re.findall(r"\$([+-]\d+)\$",f)],signed)
    f=figs["fig:cost"].split("No extra call")[0]
    pts=re.findall(r"\\(fill|draw|node)\[([^\]]+)\](?: at)? \(([-.\d]+),([-.\d]+)\) (?:circle \(1\.[78]pt\)|\{\})",f)[:12]
    costarms=("filter","dynamic","direct","enhanced_direct","no_notes","no_notes_fb","direct_fb","ours_five","ours","ours_fb","adaptive","ours_adaptive")
    compare("F4 plotted series",len(pts),len(costarms))
    for k,(kind,style,x,y) in zip(costarms,pts):
        stat=replay["cost_points"][k]
        # Axes use TikZ coordinates rounded to three decimals. Recovering the
        # nearest question is possible; token precision is limited by the axes.
        c_hat=(44+float(y)*16/4.732)*stat["n"]/100
        x_hat=100+(float(x)-.719)*120/(6.477-.719)
        # Exact integer values cannot be read from rounded drawing coordinates.
        # Keep the inverse projection and the exact ledger value in the audit.
        findings["F4 "+k+" C"]={"paper_approx": round(c_hat,3), "ledger":stat["correct"],
                                "coordinate_tolerance_questions":1, "match":abs(c_hat-stat["correct"])<1}
        findings["F4 "+k+" tokens"]={"paper_approx":round(x_hat*1e6),"ledger":stat["observed_tokens"],
                                     "coordinate_tolerance_millions":0.05,
                                     "match":abs(x_hat-stat["observed_tokens"]/1e6)<.05}
        compare("F4 "+k+" hollow",kind=="draw",stat["missing"]>0)
    f=figs["tab:crossmodel"]
    vals=[int(x) for x in re.findall(r"\\node\[(?:above|below),inner sep=3.5pt,font=\\scriptsize\] at \([-.\d]+,[-.\d]+\) \{(\d+)\}",f)]
    expected=[]
    for src in ("qwen","qwen38_27b","glm_flash"):
        cols=["direct","enhanced_direct","no_notes","ours"]
        if src=="glm_flash":cols+=["A1_ours","A2_ours","B1_ours"]
        expected.extend(replay["secondary_panels"][src][c] for c in cols)
    compare("F6 dot annotations",vals,expected)
    # In this dot plot 0.042 TikZ y units represent one correct answer.
    dots=re.findall(r"\\(?:fill|node)\[(?:black!75|diamond,fill=(?:gainblue|lossred),inner sep=2.0pt)\](?: at)? \([-.\d]+,([-.\d]+)\) (?:circle \(1.7pt\)|\{\})",f)
    compare("F6 dot heights",[round(210+float(y)/.042) for y in dots],expected)
    return {"source_sha256":PIN,"active_tables":list(tables),"active_figures":list(figs),"cells":findings,
            "table2_measurement":{"comparison":"MATCH followed by a pattern or path assignment",
                "sensitivity":"case-insensitive MATCH tokens outside masked literals, comments and quoted identifiers",
                "affected":{b:p for b,p in profile.items() if p["identifier_sensitive_items"]}},
            "mismatches":[k for k,v in findings.items() if not v["match"]]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-zip",type=Path,required=True)
    p.add_argument("--replay",type=Path,default=Path(__file__).resolve().parents[1]/"results"/"submission_replay.json")
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    report=json.loads(args.replay.read_bytes())
    result=audit(report.get("submission",report),args.source_zip)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(f"Checked {len(result['cells'])} numeric cells or groups; differences: {result['mismatches']}")
    if result["mismatches"]:
        raise SystemExit(1)
