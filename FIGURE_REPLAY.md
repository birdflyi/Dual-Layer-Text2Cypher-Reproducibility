# Replay the current numerical figures

First run the offline numerical replay in README. With Matplotlib installed, generate the four data graphics from the recomputed submission result:

```sh
python -B scripts/replay_submission.py --figures figures
```

For an individual plot, run `python -B scripts/make_fig3.py --output figure3.pdf`, replacing 3 by 4, 5 or 6 as needed. These standalone entry points use the checked-in replay result. The architecture illustration remains in the source project. The active Figure 1 is an aggregate schematic; the two additional examples are indexed separately. Archived descriptive plot filenames inherited from 2.0.2 correspond to its older numbering. Use the four numbered entry points above for the current paper.

The plotting commands redraw numerical results. Exact checks of the embedded v18 PDFs for Figures 1, 2 and 5 use the separately supplied source ZIP and the standard-library comparison command in [README](README.md). Figure 5 has a standalone numerical redraw and a separate comparison against the embedded PDF.
