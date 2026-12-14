"""Audit three pinned vector PDFs. These readers only support the audited encodings."""
import hashlib
import re
import zipfile
import zlib

PINS = {
    "fig1_dilemma_bars_v18.pdf": "6dfb38c1e4a56e3d6d8506633743caf8a8b5d35b30cf08bb45e1cc1f167532ee",
    "fig2_protocol_overview_v18.pdf": "d199c448d4c859d55c7bdaa703baa4668bbd5b36be34157a1d6d2d6541f9a8d3",
    "fig5_zerorow_accounting_v18.pdf": "d820920f7263eee12e8918b79b2ee2339099801348c5eba943bee049e6f6465d",
}
ARMS = ("ours_adaptive", "adaptive")
GROUPS = ("Text2GQL", "MindTheQuery", "healthcare", "wwc", "bloom50")


def audit_v18(replay, archive, figs, compare):
    """Read only the active includegraphics targets in the pinned source tree."""
    pdfs = {}
    with zipfile.ZipFile(archive) as source:
        for name, pin in PINS.items():
            num = name[3]
            targets = re.findall(r"\\includegraphics\s*(?:\[[^]]*\])?\s*\{([^}]+)\}",
                                 list(figs.values())[int(num)-1])
            if len(targets) != 1 or targets[0].split("/")[-1] != name:
                raise ValueError("F" + num + " unexpected active PDF")
            pdfs[num] = source.read(targets[0])
            digest = hashlib.sha256(pdfs[num]).hexdigest()
            compare("F" + num + " active PDF SHA-256", digest, pin)
            if digest != pin:
                raise ValueError("F" + num + " changed. Review PDF encoding before parsing.")
    zero = replay["zero_row_policies"]
    _dilemma(*_mpl(pdfs["1"]), zero, compare)
    _rules(_protocol(pdfs["2"]), replay["isolated_interventions"], zero, compare)
    _accounting(*_mpl(pdfs["5"]), zero, replay["reference_counts"], compare)


def _mpl(pdf):
    # Matplotlib wrote UTF-16BE text and axis-aligned paths in the first stream.
    page = zlib.decompress(pdf.split(b"stream\n", 1)[1])
    labels = []
    for block in re.findall(rb'BT\n(.*?)ET\n', page, re.S):
        text = b"".join(re.findall(rb'\(((?:\\.|[^\\)])*)\)', block))
        text = re.sub(rb"\\([()\\])", rb"\1", text)
        labels.append(text.decode("utf-16-be").replace("−", "-").strip())

    rects = []
    # Coordinates in millimetres. Include both fill and fill-with-outline.
    pattern = (rb'([\d.]+\s+[\d.]+\s+[\d.]+) rg\n\n'
               rb'([\d.]+) ([\d.]+) m\n([\d.]+) \3 l\n\4 ([\d.]+) l\n\2 \5 l\nh\n\n[fB]')
    for rgb, x0, y0, x1, y1 in re.findall(pattern, page):
        color = tuple(round(float(v)*255) for v in rgb.split())
        rects.append((color, *(round(float(v)*25.4/72, 3) for v in (x0, y0, x1, y1))))
    return labels, rects


def _protocol(pdf):
    # PDFium embedded glyph IDs use each font's ToUnicode map.
    objects = dict(re.findall(rb'(\d+) 0 obj\r\n(.*?)\r\nendobj', pdf, re.S))
    def stream(key):
        return zlib.decompress(objects[key].split(b'stream\r\n', 1)[1])
    fonts = {}
    for font, obj in re.findall(rb'/(F\d+) (\d+) 0 R', objects[b'4']):
        cmap = stream(re.search(rb'/ToUnicode (\d+) 0 R', objects[obj])[1])
        chars = fonts[font] = {}
        for line in cmap.splitlines():
            codes = re.findall(rb'<([A-F0-9]+)>', line)
            if len(codes) == 2 and len(codes[1]) >= 4:
                chars[int(codes[0], 16)] = bytes.fromhex(codes[1].decode()).decode('utf-16-be')
            if len(codes) == 3:
                first, last, base = (int(c, 16) for c in codes)
                chars.update((i, chr(base + i - first)) for i in range(first, last + 1))
    output = []
    for font, block in re.findall(rb'BT\n/(F\d+) (.*?)ET\n', stream(b'5'), re.S):
        for code in re.findall(rb'<([A-F0-9]+)> Tj', block):
            for c in re.findall(rb'..' if font == b'F19' else rb'....', code):
                output.append(fonts[font][int(c, 16)])
    return ''.join(output).replace(' ', '')


def _dilemma(labels, rects, zero, compare):
    counts = [zero[g][a][field]
              for g, field in (("Text2GQL", "net"), ("MindTheQuery", "net"),
                               ("MindTheQuery", "fallback_net")) for a in ARMS]
    compare("F1 signed annotations", [int(t) for t in labels if re.fullmatch(r"[+-]\d+", t)], counts)
    compare("F1 rho percentages", [int(x) for t in labels for x in re.findall(r"(\d+)%", t)],
            sorted({round(100*zero[g][a]["rho"]) for g in GROUPS[:2] for a in ARMS}))
    # Bar width is 0.36 mm per question. Ascertain sign and arm via the swatches.
    loss1, gain1, loss2, gain2 = [r[0] for r in rects[-4:]]
    colors = [(loss1, gain1), (loss2, gain2)]
    bars = sorted((r for r in rects if round(r[4]-r[2], 2) == 1.75), key=lambda r: -r[2])
    if any(61.2 not in (x0, x1) for _, x0, _, x1, _ in bars):
        raise ValueError("F1 detached bar")
    compare("F1 signed widths (mm)", [round(x1+x0-2*61.2, 3) for _, x0, _, x1, _ in bars],
            [round(n*.36, 3) for n in counts])
    compare("F1 bar colors", [list(b[0]) for b in bars],
            [list(colors[i%2][n > 0]) for i, n in enumerate(counts)])


def _rules(text, effects, zero, compare):
    # Stage counts describe logical calls. Observed physical sends include retries.
    markers = ("Generator1call", "NoteI+1call", "ChecksV0calls", "ErrorRevision+1call",
               "0-RowRevision≤2turns", "≥1Rows:stop&deliver", "observedH=0",
               "H=0bydesign", "NoteI&0-Row:H>0possible", "Replayfallback:lastexec.query(ht=0)",
               "ΔC=G−H;CE=1000(G−H)/ΔN", "ΔC=K[(1−ρ)r−ρ(ht+hs)]")
    compare("F2 protocol labels and equations", [m for m in markers if m in text], list(markers))
    checks = ("no_notes_pure -> no_notes", "pure -> ours")
    errors = ("no_notes -> no_notes_fb", "ours -> ours_fb")
    compare("F2 checks additional sends", [0, 0], [effects[k]["All-5"]["extra_physical_sends"] for k in checks])
    compare("F2 checks and error revision H", [0]*4, [effects[k]["All-5"]["loss"] for k in checks+errors])
    rows = [zero[g][a] for g in GROUPS for a in ARMS]
    compare("F2 positive losses possible for notes and zero-row revision", [True, True],
            [effects["no_notes -> ours"]["All-5"]["loss"] > 0,
             any(r["rewrite_loss"] + r["cutoff_loss"] > 0 for r in rows)])
    stats = [r for contrast in effects.values() for r in contrast.values()]
    compare("F2 net and CE per 1000",
            [[r["gain"]-r["loss"], round(1000*(r["gain"]-r["loss"])/r["extra_physical_sends"], 1)
              if r["extra_physical_sends"] else None] for r in stats],
            [[r["net"], r["ce_per_1000"]] for r in stats])
    compare("F2 zero-row turns within cap", True,
            all(path.count(">") <= 2 for r in rows for path in r["trajectories"]))
    compare("F2 fallback removes cutoff loss", [0]*len(rows),
            [r["fallback_loss"]-r["rewrite_loss"] for r in rows])
    # For rho=0 the loss terms have zero mass and the conditional rates are undefined.
    compare("F2 zero-row equation",
            [round(r["K"]*((1-r["rho"])*r["r"]-r["rho"]*((r["h_t"] or 0)+(r["h_s"] or 0))), 8)
             for r in rows], [r["net"] for r in rows])


def _accounting(labels, rects, zero, refs, compare):
    pool = [int(t[2:-1]) for t in labels if t.startswith("K=")]
    rho = [float(t[2:-1]) for t in labels if t.startswith("ρ=")]
    nets = [[int(x) for x in t.split(" / ")] for t in labels if " / " in t]
    rates = [float(x) for t in labels for x in re.findall(r"\(([\d.]+)%", t)]
    compare("F5 reference-empty percentages", rates,
            [round(100*refs[g]["empty_references"]/refs[g]["n"], 2 if i == 0 else 1)
             for i, g in enumerate(GROUPS)])
    compare("F5 configuration labels", [t for t in labels if t.startswith("•")],
            ["• N+C+Ad.", "• Adaptive"]*4 + ["• Each arm"])
    compare("F5 series order", labels[:3], ["cutoff loss (ht)", "rewrite loss (hs)", "recovered (r)"])
    compare("F5 ticks", [int(t) for t in labels if re.fullmatch(r"[+-]?\d+", t)], [-80, -40, 0, 40]*2)
    # The first three rectangles are legend swatches in left-to-right order.
    colors = {r[0]: field for r, field in zip(rects, ("cutoff_loss", "rewrite_loss", "gain"))}
    rows = {}
    for color, x0, y, x1, _ in rects[3:]:
        key = (x0 > 90, -y)  # Left panel first, descending y within each panel.
        data = rows.setdefault(key, {})
        field = colors[color]
        if field in data:
            raise ValueError("F5 duplicate bar segment")
        origin = 151.4 if key[0] else 60.2
        if (x0 != origin if field == "gain" else x1 > origin):
            raise ValueError("F5 bar on wrong side of zero")
        data[field] = round(x1-x0, 3)
    widths = [rows[k] for k in sorted(rows)]
    compare("F5 row coverage (K, rho, nets, bars)", list(map(len, (pool, rho, nets, widths))), [9]*4)
    for i, g in enumerate(GROUPS):
        for j, a in enumerate(ARMS):
            # bloom50 is printed once as 'Each arm'. Verify both arms independently.
            k = min(2*i+j, 8)
            key = "F5 " + g + " " + a + " "
            r = zero[g][a]
            compare(key+"K", pool[k], r["K"])
            compare(key+"rho (%)", rho[k], round(100*r["rho"], 1))
            compare(key+"net and fallback", nets[k], [r["net"], r["fallback_net"]])
            # Fallback changes cutoff losses only in these data. Recover both small
            # segments from the signed labels even where widths have a visibility floor.
            net, fb = nets[k]
            rewrite = round(widths[k].get("rewrite_loss", 0)/.19)
            compare(key+"gain, rewrite and cutoff counts", [fb+rewrite, rewrite, fb-net],
                    [r["gain"], r["rewrite_loss"], r["cutoff_loss"]])
            for field in colors.values():
                n = r[field]
                # 0.19 mm per question, except the wwc +3 and bloom50 -1 slivers.
                mm = round(.19*n, 3)
                if (g, a, field, n) == ("wwc", "adaptive", "gain", 3):
                    mm = .60
                if (g, field, n) == ("bloom50", "cutoff_loss", 1):
                    mm = .85
                compare(key+field+" width (mm)", widths[k].get(field, 0), mm)

