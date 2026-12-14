# Fragebogen zur Lebensgeschichte

Neu gesetzte, bearbeitbare Fassung des eingescannten Fragebogens (18 Seiten, A4, Times 12 pt),
mit den handschriftlich vermerkten Änderungen.

| Datei | Inhalt |
|---|---|
| `Fragebogen_Lebensgeschichte.pdf` | ausfüllbares PDF (Textfelder, Ja/Nein-Kästchen, Skalen, anklickbare Eigenschaften auf Seite 14) |
| `Fragebogen_Lebensgeschichte.docx` | Word-Fassung mit gleichem Layout (anklickbare Kästchen, Punktlinien als Tabulatoren) |
| `build.py` | erzeugt das PDF; enthält den gesamten Text und alle Positionen |
| `recorder.py`, `layout2paras.py`, `make_docx.js` | erzeugen aus denselben Positionen das Word-Dokument |

## Neu erzeugen

Benötigt Python 3 mit `reportlab` und `pypdf` sowie Node.js mit `docx` und `jszip`.

```bash
python3 build.py Fragebogen_Lebensgeschichte.pdf
python3 build.py layout.json
python3 layout2paras.py layout.json paras.json
node make_docx.js paras.json Fragebogen_Lebensgeschichte.docx
```

Textänderungen werden in `build.py` gemacht; danach beide Dateien wie oben neu erzeugen.
