import json


class _Form:
    def __init__(self, rec): self.rec = rec
    def textfield(self, **k):
        self.rec.add(dict(k="field", x=k["x"], y=k["y"], w=k["width"], h=k["height"],
                          multi="multiline" in str(k.get("fieldFlags", ""))))
    def checkbox(self, **k):
        if str(k.get("name", "")).startswith("S14_Eigenschaft"):
            return
        self.rec.add(dict(k="box", x=k["x"], y=k["y"]))
    def radio(self, **k): pass


class Recorder:
    def __init__(self, out):
        self.out, self.pages, self.cur = out, [[]], ("Times-Roman", 12)
        self.acroForm = _Form(self)
    def add(self, d): self.pages[-1].append(d)
    def __getattr__(self, n): return lambda *a, **k: None
    def setFont(self, f, s): self.cur = (f, s)
    def _t(self, k, x, y, s): self.add(dict(k=k, x=x, y=y, s=s, f=self.cur[0], size=self.cur[1]))
    def drawString(self, x, y, s): self._t("text", x, y, s)
    def drawRightString(self, x, y, s): self._t("rtext", x, y, s)
    def drawCentredString(self, x, y, s): self._t("ctext", x, y, s)
    def just(self, x, y, s, f, size): self.add(dict(k="just", x=x, y=y, s=s, f=f, size=size))
    def line(self, x1, y1, x2, y2): self.add(dict(k="line", x=x1, x2=x2, y=y1))
    def showPage(self): self.pages.append([])
    def save(self):
        json.dump([p for p in self.pages if p], open(self.out, "w"), ensure_ascii=False, indent=0)
