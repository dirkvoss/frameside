# -*- coding: utf-8 -*-
"""Turn the recorded PDF layout (out/layout.json) into a paragraph spec for Word.
Every printed line becomes one paragraph whose vertical position and tab stops
reproduce the PDF coordinates."""
import json
import sys
from reportlab.pdfbase.pdfmetrics import stringWidth

PH = 841.89
S = 595.2756 / 826.0
ML = 88 * S                 # left margin (pt)
L = 12.25                   # line pitch (pt) = 17 px
D = float(sys.argv[3]) if len(sys.argv) > 3 else 2.8   # baseline -> line bottom
TOP = 40.0                  # top margin (pt)
tw = lambda pt: int(round(pt * 20))

pages = json.load(open(sys.argv[1]))
out = []
for pi, items in enumerate(pages):
    rows = {}      # yt -> list of elements
    rules, areas = [], []

    def row_for(yt, tol=3.0):
        near = [k for k in rows if abs(k - yt) <= tol]
        if near:
            return rows[min(near, key=lambda k: abs(k - yt))]
        rows[yt] = []
        return rows[yt]

    for e in items:
        k = e["k"]
        if k == "field":
            if e["multi"]:
                areas.append((e["x"], PH - (e["y"] + e["h"]), PH - e["y"]))
            continue
        yt = PH - e["y"]
        if k in ("text", "rtext", "ctext", "just"):
            if k == "rtext" and e["s"].startswith("Seite"):
                continue   # footer is a real Word footer
            w = stringWidth(e["s"], e["f"], e["size"])
            x1 = {"text": e["x"], "just": e["x"], "rtext": e["x"] - w, "ctext": e["x"] - w / 2}[k]
            kind = "dots" if (k == "rtext" and set(e["s"]) == {"."}) else k
            row_for(yt).append(dict(kind=kind, x1=x1, x2=x1 + w, s=e["s"], f=e["f"], size=e["size"]))
        elif k == "box":
            row_for(yt - 0.6).append(dict(kind="box", x1=e["x"], x2=e["x"] + 8.2))
        elif k == "line":
            if e["x"] < ML and e["x2"] > 530:
                rules.append(yt)
            else:
                pending = dict(kind="uline", x1=e["x"], x2=e["x2"], yt=yt)
                items_rows = [r for r in rows if abs(r - yt) <= 3]
                if items_rows:
                    rows[items_rows[0]].append(pending)
                else:
                    rows[yt] = [pending]
    # blank writing lines for the answer areas
    text_rows = sorted(rows)
    blanks = []
    for x, top, bot in areas:
        y = top + L
        while y <= bot - 1:
            if all(abs(y - t) > L * 0.95 for t in text_rows):
                blanks.append(y)
            y += L
    allrows = [(y, "row", rows[y]) for y in rows] + [(y, "blank", None) for y in blanks] \
        + [(y, "rule", None) for y in rules]
    allrows.sort(key=lambda r: r[0])

    paras = []
    prev_bottom = TOP
    i = 0
    while i < len(allrows):
        y, kind, els = allrows[i]
        p = dict(runs=[], tabs=[], indent=0, align="left")
        if kind == "rule":
            # an empty, very low paragraph with a bottom border
            bottom = y
            h = 1.0
            p.update(rule=True)
        else:
            bottom = y + D
            h = min(L, bottom - prev_bottom)
            if kind == "row":
                els = sorted(els, key=lambda e: e["x1"])
                if els[0]["kind"] == "just":
                    # merge the justified lines (+ the following last line) into one paragraph
                    txt = [els[0]["s"]]
                    p.update(align="both", indent=tw(els[0]["x1"] - ML))
                    j = i + 1
                    while j < len(allrows) and allrows[j][1] == "row" and len(allrows[j][2]) == 1 \
                            and allrows[j][2][0]["kind"] in ("just", "text"):
                        nxt = allrows[j][2][0]
                        txt.append(nxt["s"])
                        y = allrows[j][0]
                        j += 1
                        if nxt["kind"] == "text":
                            break
                    p["runs"] = [dict(t="run", text=t, f=els[0]["f"], size=els[0]["size"], br=(n > 0)) for n, t in enumerate(txt)]
                    p["lines"] = j - i
                    out_bottom = y + D
                    first_bottom = allrows[i][0] + D
                    h = min(L, first_bottom - prev_bottom)
                    p["before"] = tw(first_bottom - prev_bottom - h)
                    p["line"] = tw(L)
                    p["first_h"] = h
                    prev_bottom = out_bottom
                    p["pageBreak"] = (len(paras) == 0 and pi > 0)
                    paras.append(p)
                    i = j
                    continue
                if els[0]["kind"] == "ctext":
                    p["align"] = "center"
                    p["runs"].append(dict(t="run", text=els[0]["s"], f=els[0]["f"], size=els[0]["size"]))
                else:
                    first = els[0]
                    p["indent"] = tw(first["x1"] - ML)
                    cur = first["x1"]
                    for n, e in enumerate(els):
                        if n and e["x1"] - cur > 1.5 and e["kind"] not in ("dots",):
                            p["tabs"].append(dict(pos=tw(e["x1"] - ML), type="left", leader="none"))
                            p["runs"].append(dict(t="tab"))
                            cur = e["x1"]
                        if e["kind"] in ("text", "just"):
                            p["runs"].append(dict(t="run", text=e["s"], f=e["f"], size=e["size"]))
                            cur = e["x2"]
                        elif e["kind"] in ("dots", "uline"):
                            if n and e["x1"] - cur > 3:
                                p["tabs"].append(dict(pos=tw(e["x1"] - ML), type="left", leader="none"))
                                p["runs"].append(dict(t="tab"))
                            p["tabs"].append(dict(pos=tw(e["x2"] - ML), type="right",
                                                  leader="dot" if e["kind"] == "dots" else "underscore"))
                            p["runs"].append(dict(t="tab", size=e.get("size", 12)))
                            cur = e["x2"]
                        elif e["kind"] == "box":
                            p["runs"].append(dict(t="box"))
                            cur = e["x2"]
        p["before"] = tw(max(0.0, bottom - prev_bottom - h))
        p["line"] = tw(h)
        p["pageBreak"] = (len(paras) == 0 and pi > 0)
        prev_bottom = bottom
        paras.append(p)
        i += 1
    out.append(paras)

json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False)
print("pages", len(out), "paragraphs", sum(len(p) for p in out))
