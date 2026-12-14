"""Render one study figure from the verified offline replay."""
import argparse,importlib.util,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output",type=Path,default=Path("fig5.pdf"))
args=parser.parse_args()
spec=importlib.util.spec_from_file_location("plot_submission",root/"scripts/plot_submission.py")
plot=importlib.util.module_from_spec(spec)
spec.loader.exec_module(plot)
d=json.loads((root/"results/submission_replay.json").read_bytes())
figure=plot.policies(d["zero_row_policies"],d["reference_counts"])
args.output.parent.mkdir(parents=True,exist_ok=True)
figure.savefig(args.output,bbox_inches="tight",metadata={"CreationDate":None})
