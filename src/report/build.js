// Report builder: content blocks -> RV University format .docx
// Usage: node build.js pages.json out.docx
const fs = require("fs");
const path = require("path");
const D = require("docx");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  AlignmentType, HeadingLevel, Footer, Header, PageNumber, NumberFormat, BorderStyle, ShadingType,
  TabStopType, LevelFormat, PageBreak, VerticalAlign, LineRuleType, HighlightColor,
} = D;

const pagesFile = process.argv[2];
const outFile = process.argv[3] || "report.docx";
const PAGES = pagesFile && fs.existsSync(pagesFile) ? JSON.parse(fs.readFileSync(pagesFile)) : {};

const FONT = "Times New Roman";
const TEXT_W = 8306; // A4 width 11906 minus 2160 (3.81 cm) and 1440 (2.54 cm)
const LINE15 = { line: 360, lineRule: LineRuleType.AUTO };
const meta = require("./meta.json");
const blocks = require("./content.js");

// ------------------------------------------------------------ pass 1: numbering of chapters, figures, tables, refs
let ch = 0, figN = 0, tabN = 0, eqN = 0, appendix = false;
const labels = {}; const refOrder = []; const figs = []; const tabs = []; const heads = [];
const REFS = require("./refs.js");
function scanCites(s) {
  if (typeof s !== "string") return;
  for (const m of s.matchAll(/\[@([a-z0-9_,]+)\]/g))
    for (const k of m[1].split(",")) { if (!REFS[k]) throw new Error("missing ref " + k); if (!refOrder.includes(k)) refOrder.push(k); }
}
for (const b of blocks) {
  if (b.t === "chapter") { ch = b.n; figN = tabN = eqN = 0; heads.push({ lvl: 1, text: `Chapter ${b.n} ${b.title.toUpperCase()}`, key: b.title.toUpperCase(), chap: b.n }); }
  if (b.t === "unnumbered") { heads.push({ lvl: 1, text: b.title.toUpperCase(), key: b.title.toUpperCase() }); if (b.title === "Appendices") { ch = "A"; figN = tabN = eqN = 0; } }
  if (b.t === "h1" || b.t === "h2") heads.push({ lvl: b.t === "h1" ? 2 : 3, text: b.text, key: b.text });
  if (b.t === "fig") { figN++; b.num = `${ch}.${figN}`; if (b.id) labels[b.id] = `Fig. ${b.num}`; figs.push(b); }
  if (b.t === "table") { tabN++; b.num = `${ch}.${tabN}`; if (b.id) labels[b.id] = `Table ${b.num}`; tabs.push(b); }
  if (b.t === "eq") { eqN++; b.num = `${ch}.${eqN}`; if (b.id) labels[b.id] = `(${b.num})`; }
}
for (const b of blocks) {
  for (const k of ["text", "caption"]) scanCites(b[k]);
  for (const it of b.items || []) scanCites(it);
  for (const r of b.rows || []) for (const c of r) scanCites(c);
}
const refNum = (k) => refOrder.indexOf(k) + 1;
function resolve(s) {
  return s
    .replace(/\[@([a-z0-9_,]+)\]/g, (_, ks) => "[" + ks.split(",").map(refNum).join("], [") + "]")
    .replace(/@(fig|tab|eq):([a-z0-9_]+)/g, (m, _t, id) => { if (!labels[`${_t}:${id}`]) throw new Error("bad label " + m); return labels[`${_t}:${id}`]; });
}
// labels are stored with prefix
for (const b of blocks) if (b.id) { const pre = b.t === "fig" ? "fig" : b.t === "table" ? "tab" : "eq"; labels[`${pre}:${b.id}`] = labels[b.id]; }

// ------------------------------------------------------------ run helpers: **bold**, *italic*, [INSERT ...] highlight, sub/sup with _{ } ^{ }
function runs(text, base = {}) {
  text = resolve(text);
  const out = [];
  const re = /(\[INSERT[^\]]*\]|\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})/g;
  let last = 0, m;
  const push = (t, o = {}) => { if (t) out.push(new TextRun({ text: t, font: FONT, ...base, ...o })); };
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index));
    const s = m[0];
    if (s.startsWith("[INSERT")) push(s, { highlight: "yellow", bold: true });
    else if (s.startsWith("**")) push(s.slice(2, -2), { bold: true });
    else if (s.startsWith("_{")) push(s.slice(2, -1), { subScript: true });
    else if (s.startsWith("^{")) push(s.slice(2, -1), { superScript: true });
    else push(s.slice(1, -1), { italics: true });
    last = m.index + s.length;
  }
  push(text.slice(last));
  return out;
}
const P = (text, o = {}) => new Paragraph({ children: runs(text, { size: o.size || 24 }), alignment: o.align || AlignmentType.JUSTIFIED, spacing: { ...LINE15, after: o.after ?? 120, before: o.before ?? 0 }, ...(o.extra || {}) });

// ------------------------------------------------------------ tables
const border = { style: BorderStyle.SINGLE, size: 4, color: "555555" };
const borders = { top: border, bottom: border, left: border, right: border };
function mkTable(b) {
  const widths = b.widths.map((w) => Math.round((w / b.widths.reduce((a, c) => a + c, 0)) * TEXT_W));
  widths[widths.length - 1] += TEXT_W - widths.reduce((a, c) => a + c, 0);
  const fs = b.size || 20;
  const cell = (txt, w, head) => new TableCell({
    borders, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.TOP,
    shading: head ? { fill: "E8E3D6", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 70, right: 70 },
    children: String(txt).split("\n").map((line) => new Paragraph({ children: runs(line, { size: fs, bold: !!head }), alignment: b.align === "center" || head ? AlignmentType.CENTER : AlignmentType.LEFT, spacing: { line: 240, after: 0 } })),
  });
  const rows = [new TableRow({ tableHeader: true, cantSplit: true, children: b.header.map((h, i) => cell(h, widths[i], true)) })];
  for (const r of b.rows) rows.push(new TableRow({ cantSplit: !b.splitRows, children: r.map((c, i) => cell(c, widths[i], false)) }));
  return new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: widths, rows });
}

// ------------------------------------------------------------ front-matter list entries (TOC, LoF, LoT) with dot leaders
const tabStops = [{ type: TabStopType.RIGHT, position: TEXT_W, leader: "dot" }];
function entry(text, page, indent, marker, bold) {
  const kids = [];
  if (marker) kids.push(new TextRun({ text: marker, font: FONT, size: 24 }));
  kids.push(new TextRun({ text, font: FONT, size: 24, bold: !!bold }));
  kids.push(new TextRun({ text: "\t" + (page ?? "0"), font: FONT, size: 24, bold: !!bold }));
  return new Paragraph({ children: kids, tabStops, indent: { left: indent, hanging: 0 }, spacing: { line: 300, after: 60 } });
}
function listBlock(items, field) {
  const ps = items.map((it, i) => entry(it.text, PAGES[it.pkey], it.indent || 0, i === 0 ? `@@FS_${field}@@` : null, it.bold));
  // end marker appended to last paragraph
  const lastIt = items[items.length - 1];
  ps[ps.length - 1] = entry(lastIt.text, PAGES[lastIt.pkey], lastIt.indent || 0, null, lastIt.bold);
  ps.push(new Paragraph({ children: [new TextRun({ text: `@@FE_${field}@@`, font: FONT, size: 2 })], spacing: { after: 0 } }));
  return ps;
}
const frontTitle = (t) => new Paragraph({ children: [new TextRun({ text: t, font: FONT, size: 32, bold: true })], alignment: AlignmentType.CENTER, spacing: { before: 0, after: 360 }, pageBreakBefore: true });

// ------------------------------------------------------------ body blocks
const imgSize = (f) => { const b = fs.readFileSync(f); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
function bodyChildren() {
  const out = [];
  for (const b of blocks) {
    switch (b.t) {
      case "chapter":
        out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { before: 0, after: 360, line: 360 },
          children: [new TextRun({ text: `Chapter ${b.n}`, font: FONT, size: 36, bold: true }), new TextRun({ break: 1 }), new TextRun({ text: b.title.toUpperCase(), font: FONT, size: 36, bold: true })] }));
        break;
      case "unnumbered":
        out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { before: 0, after: 360 }, children: [new TextRun({ text: b.title.toUpperCase(), font: FONT, size: 36, bold: true })] }));
        break;
      case "h1": out.push(new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, spacing: { before: 240, after: 120, line: 360 }, children: [new TextRun({ text: b.text.toUpperCase(), font: FONT, size: 32, bold: true })] })); break;
      case "h2": out.push(new Paragraph({ heading: HeadingLevel.HEADING_3, keepNext: true, spacing: { before: 200, after: 100, line: 360 }, children: [new TextRun({ text: b.text, font: FONT, size: 28, bold: true })] })); break;
      case "h3": out.push(new Paragraph({ heading: HeadingLevel.HEADING_4, keepNext: true, spacing: { before: 160, after: 80, line: 360 }, children: [new TextRun({ text: b.text, font: FONT, size: 24 })] })); break;
      case "p": out.push(P(b.text)); break;
      case "bullets":
        for (const it of b.items) out.push(new Paragraph({ numbering: { reference: b.numbered ? "nums" : "bullets", level: 0, instance: b.numbered ? (b.inst || 1) : undefined }, children: runs(it, { size: 24 }), alignment: AlignmentType.JUSTIFIED, spacing: { ...LINE15, after: 60 } }));
        out.push(new Paragraph({ children: [], spacing: { after: 60, line: 240 } }));
        break;
      case "eq":
        out.push(new Paragraph({ alignment: AlignmentType.LEFT, tabStops: [{ type: TabStopType.CENTER, position: TEXT_W / 2 }, { type: TabStopType.RIGHT, position: TEXT_W }], spacing: { before: 60, after: 120, line: 300 },
          children: [new TextRun({ text: "\t", font: FONT }), ...runs(b.text, { size: 24, italics: false }), new TextRun({ text: `\t(${b.num})`, font: FONT, size: 24 })] }));
        break;
      case "fig": {
        const f = path.join("figs", b.file); const { w, h } = imgSize(f);
        const maxW = (b.width || 15.2) / 2.54 * 96; const sc = maxW / w; const width = Math.round(w * sc), height = Math.round(h * sc);
        out.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 }, children: [new ImageRun({ type: "png", data: fs.readFileSync(f), transformation: { width, height }, altText: { title: b.caption, description: b.caption, name: b.file } })] }));
        out.push(new Paragraph({ style: "FigureCaption", children: runs(`Fig. ${b.num} ${b.caption}`, { size: 24, bold: true }) }));
        break;
      }
      case "table":
        out.push(new Paragraph({ style: "TableCaption", children: runs(`Table ${b.num} ${b.caption}`, { size: 24, bold: true }) }));
        out.push(mkTable(b));
        if (b.note) out.push(new Paragraph({ children: runs(b.note, { size: 20, italics: true }), spacing: { before: 60, after: 160, line: 240 } }));
        else out.push(new Paragraph({ children: [], spacing: { after: 120, line: 240 } }));
        break;
      case "refs":
        refOrder.forEach((k, i) => out.push(new Paragraph({ children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 24 }), ...runs(REFS[k], { size: 24 })], alignment: AlignmentType.LEFT, tabStops: [{ type: TabStopType.LEFT, position: 620 }], indent: { left: 620, hanging: 620 }, spacing: { line: 300, after: 100 } })));
        break;
      case "pagebreak": out.push(new Paragraph({ children: [new PageBreak()] })); break;
      default: throw new Error("unknown block " + b.t);
    }
  }
  return out;
}

// ------------------------------------------------------------ front matter pages
const logo = fs.readFileSync("raw/logo-000.png");
const C = (t, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 100, before: o.before ?? 0, line: 300 }, children: runs(t, { size: o.size || 24, bold: !!o.bold }) });
function cover() {
  const team = meta.team.map((m) => new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W - 400 }], indent: { left: 400 }, spacing: { after: 80, line: 300 },
    children: [...runs(`${m.name}`, { size: 24 }), new TextRun({ text: "\t", font: FONT }), ...runs(`USN: ${m.usn}`, { size: 24 })] }));
  return [
    C("RV UNIVERSITY, BENGALURU-59", { size: 30, bold: true, after: 160 }),
    C("SCHOOL OF COMPUTER SCIENCE AND ENGINEERING", { size: 22, bold: true, after: 120 }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new ImageRun({ type: "png", data: logo, transformation: { width: 236, height: 133 }, altText: { title: "RV University logo", description: "RV University logo", name: "logo" } })] }),
    C("A Project Report On", { after: 120 }),
    C(meta.title, { bold: true, size: 26, after: 160 }),
    C("Submitted in partial Fulfillment for the award of degree of"),
    C("B.Tech(Honors)"), C("In"), C("School of Computer Science and Engineering"), C("Submitted By", { after: 160 }),
    ...team,
    C("Under the Guidance of", { bold: true, before: 280, after: 100 }),
    C(meta.guide), ...meta.guideLines.map((g) => C(g)), C("2025-2026"),
  ];
}
function declaration() {
  const names = meta.team.map((m) => m.name);
  return [frontTitle("DECLARATION"),
    P(`We hereby declare that the project report entitled "${meta.title}" submitted by us to RV University, Bengaluru, is a record of bona fide work carried out by us under the supervision of ${meta.guide}, Assistant Professor, School of Computer Science and Engineering, RV University. We further declare that this work has not been submitted to any other institution for the award of any degree or diploma.`),
    P("Place: Bengaluru", { align: AlignmentType.LEFT, before: 240 }), P("Date: 3 November 2026", { align: AlignmentType.LEFT }),
    P("Signature of the Student(s)", { align: AlignmentType.LEFT, before: 360 }),
    ...meta.team.map((m) => P(`${m.name} (${m.usn})\t____________________`, { align: AlignmentType.LEFT, extra: { tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }] } })),
  ];
}
function certificate() {
  const who = meta.team.map((m) => `${m.name}, USN: ${m.usn}`).join("; ");
  return [frontTitle("CERTIFICATE"),
    P(`This is to certify that the project report entitled "${meta.title}" submitted by ${who}, School of Computer Science and Engineering, RV University, Bengaluru, for the award of the degree of B.Tech (H) in Computer Science, is a record of bona fide work carried out under my supervision.`),
    P("____________________", { align: AlignmentType.LEFT, before: 720 }), P("Signature of the Guide", { align: AlignmentType.LEFT }),
    P(meta.guide, { align: AlignmentType.LEFT }), ...meta.guideLines.map((g) => P(g, { align: AlignmentType.LEFT })),
  ];
}
function ack() {
  return [frontTitle("ACKNOWLEDGEMENT"),
    P(`We express our sincere gratitude to ${meta.guide}, our project guide, for her guidance, continuous support, and encouragement throughout this project. We extend our thanks to the Dean, Program Director, and all faculty members of the School of Computer Science and Engineering for their valuable inputs. We are also thankful to our peers, friends, and family for their constant support and motivation.`)];
}
function abstract() { return [frontTitle("ABSTRACT"), P(meta.abstract)]; }
function lists() {
  const tocItems = heads.map((h) => ({ text: h.text, pkey: "H:" + h.key, indent: h.lvl === 1 ? 0 : h.lvl === 2 ? 360 : 720, bold: h.lvl === 1 }));
  const lof = figs.map((f) => ({ text: `Fig. ${f.num} ${resolve(f.caption)}`, pkey: "F:" + f.num, indent: 0 }));
  const lot = tabs.map((t) => ({ text: `Table ${t.num} ${resolve(t.caption)}`, pkey: "T:" + t.num, indent: 0 }));
  return [frontTitle("TABLE OF CONTENTS"), ...listBlock(tocItems, "TOC"), frontTitle("LIST OF FIGURES"), ...listBlock(lof, "LOF"), frontTitle("LIST OF TABLES"), ...listBlock(lot, "LOT")];
}

// ------------------------------------------------------------ document
const pageProps = (start, fmt) => ({ page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 2160, right: 1440, gutter: 0, header: 600, footer: 600 }, pageNumbers: { start, formatType: fmt } } });
const numFooter = new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 24 })] })] });
const emptyFooter = new Footer({ children: [new Paragraph({ children: [] })] });
const mainFooter = new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }], border: { top: { style: BorderStyle.SINGLE, size: 4, color: "999999", space: 4 } },
  children: [new TextRun({ text: meta.footerTitle, font: FONT, size: 20 }), new TextRun({ text: "\t", font: FONT }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 24 })] })] });
const mainHeader = new Header({ children: [new Paragraph({ children: [new ImageRun({ type: "png", data: logo, transformation: { width: 96, height: 54 }, altText: { title: "RV University logo", description: "logo", name: "hlogo" } })] })] });

const doc = new Document({
  creator: "Francis Reuben R", title: meta.title, description: "CS2404 IoT project report",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 36, bold: true }, paragraph: { spacing: { before: 0, after: 360 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 32, bold: true }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 2 } },
      { id: "Heading4", name: "Heading 4", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: false, italics: false, color: "000000" }, paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 3 } },
      { id: "FigureCaption", name: "Figure Caption", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 24, bold: true }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240, line: 276 } } },
      { id: "TableCaption", name: "Table Caption", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 24, bold: true }, paragraph: { alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 200, after: 100, line: 276 } } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    { reference: "nums", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
  ] },
  sections: [
    { properties: { ...pageProps(1, NumberFormat.LOWER_ROMAN), titlePage: true }, footers: { default: numFooter, first: emptyFooter }, children: [...cover(), ...declaration(), ...certificate(), ...ack(), ...abstract(), ...lists()] },
    { properties: { ...pageProps(1, NumberFormat.DECIMAL) }, headers: { default: mainHeader }, footers: { default: mainFooter }, children: bodyChildren() },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(outFile, buf);
  fs.writeFileSync("index.json", JSON.stringify({ heads, figs: figs.map((f) => ({ num: f.num, caption: resolve(f.caption) })), tabs: tabs.map((t) => ({ num: t.num, caption: resolve(t.caption) })), refOrder }, null, 1));
  console.log("wrote", outFile, "figs", figs.length, "tables", tabs.length, "refs", refOrder.length);
});
