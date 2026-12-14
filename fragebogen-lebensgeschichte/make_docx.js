// Build the Word version of the questionnaire from out/paras.json
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Tab, CheckBox, Footer, PageNumber,
  AlignmentType, TabStopType, LineRuleType, BorderStyle,
} = require("docx");

const [, , inFile, outFile] = process.argv;
const pages = JSON.parse(fs.readFileSync(inFile, "utf8"));
const FONT = "Times New Roman";
const pt = (v) => Math.round(v * 20);

const leader = { none: undefined, dot: "dot", underscore: "underscore" };

function runOf(r) {
  if (r.t === "tab") return new TextRun({ children: [new Tab()], font: FONT, size: Math.round((r.size || 12) * 2) });
  if (r.t === "box")
    return new CheckBox({
      checked: false,
      checkedState: { value: "2612", font: "MS Gothic" },
      uncheckedState: { value: "2610", font: "MS Gothic" },
    });
  return new TextRun({
    text: r.text,
    break: r.br ? 1 : undefined,
    font: FONT,
    size: Math.round(r.size * 2),
    bold: /Bold/.test(r.f),
    italics: /Italic/.test(r.f),
  });
}

const children = [];
for (const paras of pages) {
  for (const p of paras) {
    const seen = new Set();
    const tabStops = [];
    for (const t of [...p.tabs].sort((a, b) => a.pos - b.pos)) {
      if (seen.has(t.pos)) continue;
      seen.add(t.pos);
      tabStops.push({ type: t.type === "right" ? TabStopType.RIGHT : TabStopType.LEFT, position: t.pos, leader: leader[t.leader] });
    }
    let runs = p.runs;
    let indentFix = 0;
    if (runs.length && runs[0].t === "tab") {   // line that only holds a leader: start with a space
      runs = [{ t: "run", text: " ", f: "Times-Roman", size: 12 }, ...runs];
      indentFix = 60;
    }
    const opts = {
      children: runs.map(runOf),
      spacing: { before: p.before, after: 0, line: Math.max(p.line, 20), lineRule: LineRuleType.EXACT },
      indent: { left: (p.indent || 0) - indentFix, right: (p.align === "both" || p.align === "center") ? pt(32 * 595.2756 / 826) : 0 },
      alignment: p.align === "center" ? AlignmentType.CENTER : p.align === "both" ? AlignmentType.JUSTIFIED : AlignmentType.LEFT,
      pageBreakBefore: !!p.pageBreak,
      widowControl: false,
      tabStops,
    };
    if (p.rule) {
      opts.border = { bottom: { style: BorderStyle.SINGLE, size: 8, color: "000000", space: 0 } };
      opts.indent = { left: pt(-4.3), right: pt(18 * 595.2756 / 826) };
    }
    if (p.pageBreak && p.before > 0) {
      // space at the top of a page is dropped after a page break: use an empty spacer line instead
      children.push(new Paragraph({ children: [], pageBreakBefore: true, widowControl: false,
        spacing: { before: 0, after: 0, line: p.before, lineRule: LineRuleType.EXACT } }));
      opts.pageBreakBefore = false;
      opts.spacing.before = 0;
    }
    children.push(new Paragraph(opts));
  }
}

const doc = new Document({
  creator: "",
  title: "Fragebogen zur Lebensgeschichte",
  styles: {
    default: {
      document: {
        run: { font: FONT, size: 24 },
        paragraph: { spacing: { before: 0, after: 0 } },
      },
    },
  },
  sections: [{
    properties: {
      page: {
        size: { width: 11906, height: 16838 },
        margin: { top: pt(40), bottom: pt(62), left: pt(63.42), right: pt(595.2756 - 760 * 595.2756 / 826), header: pt(20), footer: pt(55) },
      },
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT,
          indent: { right: pt(22 * 595.2756 / 826) },
          spacing: { before: 0, after: 0 },
          children: [new TextRun({ text: "Seite ", font: FONT, size: 24 }),
                     new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 24 })],
        })],
      }),
    },
    children,
  }],
});

// Word-style checkbox glyph runs (9 pt) instead of w:sym
const JSZip = (() => { try { return require("jszip"); } catch (e) { return require("/opt/node-tools/node_modules/jszip"); } })();
Packer.toBuffer(doc).then(async (b) => {
  const zip = await JSZip.loadAsync(b);
  let xml = await zip.file("word/document.xml").async("string");
  xml = xml.split('<w:r><w:sym w:char="2610" w:font="MS Gothic"/></w:r>').join(
    '<w:r><w:rPr><w:rFonts w:ascii="MS Gothic" w:eastAsia="MS Gothic" w:hAnsi="MS Gothic" w:hint="eastAsia"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><w:t>\u2610</w:t></w:r>');
  zip.file("word/document.xml", xml);
  fs.writeFileSync(outFile, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("written", outFile);
});
