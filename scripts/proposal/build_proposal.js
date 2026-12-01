#!/usr/bin/env node
/*
 * build_proposal.js - dark, minimal home-theatre proposal (.docx) from JSON.
 *
 *   node build_proposal.js proposal.json out.docx
 *   (then: soffice --headless --convert-to pdf out.docx)
 *
 * Needs the `docx` npm package. Totals are calculated, never typed:
 *   Optimised for Cost        = sum of the tier's core items
 *   Optimised for Experience  = core items, with every upgrade swapped in for the
 *                               core item whose category it "replaces" (several
 *                               upgrades replacing one category are summed, e.g.
 *                               a speaker system replacing a soundbar)
 * Prices are a number or [min, max]; ranges propagate into the totals.
 * The TV route keeps each tier's core "Audio" item and swaps the TV in for
 * projector + screen (+ streamer if "dropStreamer" is true).
 * Optional "boq": installation bill of quantities and all-in totals per tier:
 *   { "taxPct": 18, "contingencyPct": 10, "contingencyOn": "install" | "all",
 *     "equipmentNote": "Equipment prices include GST",
 *     "items": [ { "item", "qty", "unit", "rate", "taxable": true,
 *                  "tiers": ["Tier name", ...]  (omit = all tiers),
 *                  "route": "both" | "experience" | "cost", "note" } ] }
 *   amount = qty x rate (rate may be [min, max]); tax applies to taxable lines;
 *   contingency applies to install + tax (default) or to everything ("all").
 * See examples/lobby-12x15ft/proposal.json for every field.
 */
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  AlignmentType, WidthType, BorderStyle, ShadingType, VerticalAlign, PageBreak,
  Footer, PageNumber, LevelFormat, TabStopType, TableLayoutType,
} = require('docx');

const [, , inFile, outFile = 'proposal.docx'] = process.argv;
if (!inFile) { console.error('usage: node build_proposal.js proposal.json out.docx'); process.exit(1); }
const P = JSON.parse(fs.readFileSync(inFile, 'utf8'));
const baseDir = path.dirname(path.resolve(inFile));

// ---------------- theme ----------------
const T = Object.assign({ bg: '111316', card: '1A1D22', head: '15181C', line: '2A2E35', text: 'E8E6E3', muted: '9AA0A6', accent: 'D9A55B', dim: '6B7178', font: 'Calibri' }, P.theme || {});
const PAGE = P.page === 'Letter' ? { w: 12240, h: 15840 } : { w: 11906, h: 16838 }; // A4 default
const M = 1134, W = PAGE.w - 2 * M;

// ---------------- money ----------------
const cur = P.currency || { symbol: '₹', grouping: 'indian' };
function fmt(n) {
  const s = Math.round(n).toString();
  if (cur.grouping === 'indian' && s.length > 3) return cur.symbol + s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' + s.slice(-3);
  return cur.symbol + s.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}
const lo = p => Array.isArray(p) ? p[0] : p, hi = p => Array.isArray(p) ? p[1] : p;
const money = p => (p === null || p === undefined) ? '' : (typeof p === 'string' ? p : (lo(p) === hi(p) ? fmt(lo(p)) : `${fmt(lo(p))} – ${fmt(hi(p))}`));
const add = (a, b) => [lo(a) + lo(b), hi(a) + hi(b)];
const sum = items => items.reduce((acc, i) => add(acc, i.price), [0, 0]);

function tierTotals(t) {
  const cost = sum(t.core);
  const exp = t.core.reduce((acc, c) => {
    const ups = (t.upgrades || []).filter(u => u.replaces === c.category);
    return add(acc, ups.length ? sum(ups) : c.price);
  }, [0, 0]);
  return { cost, exp };
}

// ---------------- primitives ----------------
const r = (text, o = {}) => new TextRun({ text, font: T.font, color: o.color || T.text, size: o.size || 22, bold: o.bold, italics: o.italics, characterSpacing: o.spacing });
const p = (children, o = {}) => new Paragraph({ children: Array.isArray(children) ? children : [children], alignment: o.align, spacing: { before: o.before ?? 0, after: o.after ?? 0 }, keepNext: o.keepNext, border: o.border, numbering: o.numbering, tabStops: o.tabs, pageBreakBefore: o.pbb });
const none = { style: BorderStyle.NONE, size: 0, color: 'auto' };
const noBorders = { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none };
const eyebrow = (t, pbb) => p(r(t.toUpperCase(), { color: T.accent, size: 17, bold: true, spacing: 40 }), { after: 40, keepNext: true, pbb });
const h1 = t => p(r(t, { size: 44, bold: true }), { after: 80, keepNext: true });
const sub = t => p(r(t, { color: T.muted, size: 21 }), { after: 40 });
const label = t => p(r(t.toUpperCase(), { color: T.muted, size: 17, bold: true, spacing: 30 }), { before: 260, after: 100, keepNext: true });
const cell = (children, w, o = {}) => new TableCell({
  children, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER, columnSpan: o.span,
  shading: { type: ShadingType.CLEAR, color: 'auto', fill: o.fill || T.card },
  margins: { top: o.pt ?? 110, bottom: o.pb ?? 110, left: 180, right: 180 },
  borders: { top: none, left: none, right: none, bottom: o.last ? none : { style: BorderStyle.SINGLE, size: 4, color: T.line } },
});
const headCell = (t, w, align) => cell([p(r(t.toUpperCase(), { size: 15, color: T.muted, bold: true, spacing: 30 }), { align })], w, { fill: T.head, pt: 80, pb: 80 });
const table = (cw, rows) => new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: cw, layout: TableLayoutType.FIXED, borders: noBorders, rows });

// rows: {category, product, price, note, subtotal}
function itemTable(items, showSubtotalFor) {
  const cw = [Math.round(W * 0.21), Math.round(W * 0.55), W - Math.round(W * 0.21) - Math.round(W * 0.55)];
  let lastCat = null;
  const rows = items.map((it, i) => {
    const last = i === items.length - 1;
    const cat = it.category === lastCat ? '' : (it.categoryLabel || it.category || ''); lastCat = it.category;
    const kids = [p(r(it.product, { size: 21, bold: it.subtotal, color: it.subtotal ? T.muted : T.text }))];
    if (it.note) kids.push(p(r(it.note, { size: 17, color: T.muted, italics: true }), { before: 30 }));
    return new TableRow({ cantSplit: true, children: [
      cell([p(r(cat, { size: 18, color: T.muted, bold: true }))], cw[0], { last }),
      cell(kids, cw[1], { last }),
      cell([p(r(money(it.price), { size: 21, bold: true, color: it.subtotal ? T.accent : T.text }), { align: AlignmentType.RIGHT })], cw[2], { last }),
    ] });
  });
  return table(cw, rows);
}

function totalsCard(exp, cost, expNote, costNote) {
  const half = (title, val, note) => new TableCell({
    width: { size: W / 2, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, color: 'auto', fill: T.card },
    margins: { top: 200, bottom: 200, left: 240, right: 240 },
    borders: { top: { style: BorderStyle.SINGLE, size: 12, color: T.accent }, bottom: none, left: none, right: none },
    children: [p(r(title.toUpperCase(), { color: T.muted, size: 16, bold: true, spacing: 30 }), { after: 80 }),
               p(r(val, { color: T.accent, size: 34, bold: true }), { after: 80 }),
               p(r(note || '', { color: T.muted, size: 16 }))],
  });
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W / 2, W / 2], layout: TableLayoutType.FIXED,
    borders: { ...noBorders, insideVertical: { style: BorderStyle.SINGLE, size: 24, color: T.bg } },
    rows: [new TableRow({ cantSplit: true, children: [half('Optimised for Experience', money(exp), expNote), half('Optimised for Cost', money(cost), costNote)] })] });
}

function renderPage(title, imgs) {
  const wIn = P.renderWidthIn || 5.3;
  const out = [eyebrow(`${title} · Renders`, true)];
  imgs.forEach((f, i) => {
    const file = path.resolve(baseDir, f);
    const buf = fs.readFileSync(file);
    const pw = buf.readUInt32BE(16), ph = buf.readUInt32BE(20); // PNG header
    out.push(p(new ImageRun({ type: 'png', data: buf, transformation: { width: wIn * 96, height: wIn * 96 * ph / pw } }), { align: AlignmentType.CENTER, after: i < imgs.length - 1 ? 140 : 0 }));
  });
  return out;
}

// ---------------- sections ----------------
const kids = [
  p(r((P.kicker || 'Home Theatre System').toUpperCase(), { color: T.accent, size: 18, bold: true, spacing: 60 }), { after: 60 }),
  p(r(P.title, { size: 56, bold: true }), { after: 60 }),
  p(r(P.subtitle || '', { color: T.muted, size: 21 }), { after: 120 }),
  p(r(''), { after: 320, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: T.line, space: 1 } } }),
];
const report = [];
P.tiers.forEach((t, i) => {
  const { cost, exp } = tierTotals(t);
  report.push({ tier: t.name, cost: money(cost), experience: money(exp) });
  kids.push(eyebrow(`Tier ${String(i + 1).padStart(2, '0')}`, i > 0), h1(t.name));
  if (t.summary) kids.push(sub(t.summary));
  kids.push(label('Core setup'), itemTable(t.core));
  if (t.upgrades && t.upgrades.length) {
    const ups = t.upgrades.map(u => ({ ...u, category: u.replaces, categoryLabel: u.replaces }));
    // optional subtotal row when several upgrades replace one category
    const groups = {}; ups.forEach(u => (groups[u.replaces] = (groups[u.replaces] || 0) + 1));
    const rows = [];
    ups.forEach((u, k) => {
      rows.push(u);
      const nextSame = ups[k + 1] && ups[k + 1].replaces === u.replaces;
      if (!nextSame && groups[u.replaces] > 1) rows.push({ category: u.replaces, product: `${u.groupName || u.replaces} subtotal`, price: sum(ups.filter(x => x.replaces === u.replaces)), subtotal: true });
    });
    kids.push(label(P.upgradesLabel || 'QOS / QOL Improvements'), itemTable(rows));
  }
  kids.push(label('Totals'), totalsCard(exp, cost, t.experienceNote, t.costNote));
  if (t.renders && t.renders.length) kids.push(...renderPage(t.name, t.renders));
});

// ---------------- TV route ----------------
if (P.tvRoute) {
  const tv = P.tvRoute;
  kids.push(eyebrow(tv.kicker || 'Alternative', true), h1(tv.title || 'The TV Route'), sub(tv.intro || 'A TV replaces the projector and screen; each tier keeps its core audio.'));
  const cw = [Math.round(W * 0.30), Math.round(W * 0.35), W - Math.round(W * 0.30) - Math.round(W * 0.35)];
  kids.push(label('The TVs'), table(cw, [
    new TableRow({ tableHeader: true, children: [headCell('TV', cw[0]), headCell('Pros', cw[1]), headCell('Cons', cw[2])] }),
    ...tv.tvs.map((t, i) => { const last = i === tv.tvs.length - 1; return new TableRow({ cantSplit: true, children: [
      cell([p(r(t.size || '', { size: 15, color: T.accent, bold: true, spacing: 20 }), { after: 20 }), p([r(t.name, { size: 20, bold: true }), r('   ' + money(t.price), { size: 19, color: T.muted })])], cw[0], { last, pt: 55, pb: 55 }),
      cell([p(r(t.pros || '', { size: 18 }))], cw[1], { last, pt: 55, pb: 55 }),
      cell([p(r(t.cons || '', { size: 18, color: T.muted }))], cw[2], { last, pt: 55, pb: 55 }),
    ] }); }),
  ]));
  const cw2 = [Math.round(W * 0.24), Math.round(W * 0.18), W - Math.round(W * 0.24) - Math.round(W * 0.18)];
  const rows = [new TableRow({ tableHeader: true, children: [headCell('TV', cw2[0]), headCell('Total', cw2[1], AlignmentType.RIGHT), headCell('Verdict', cw2[2])] })];
  P.tiers.forEach((t, ti) => {
    const audio = t.core.find(c => c.category === (tv.audioCategory || 'Audio'));
    if (!audio) return;
    let extra = [0, 0];
    if (!tv.dropStreamer) t.core.filter(c => c.category === 'Streamer').forEach(c => (extra = add(extra, c.price)));
    rows.push(new TableRow({ cantSplit: true, children: [cell([p(r(`${t.name.toUpperCase()} · ${audio.product.toUpperCase()} (${money(audio.price)})`, { size: 15, color: T.accent, bold: true, spacing: 30 }))], W, { span: 3, fill: T.head, pt: 70, pb: 50 })] }));
    tv.tvs.forEach((set, i) => {
      const total = add(add(audio.price, set.price), extra);
      const v = ((tv.verdicts || {})[t.name] || [])[i] || '';
      const star = (tv.recommended || []).some(x => x.tier === t.name && x.tv === set.name);
      const last = ti === P.tiers.length - 1 && i === tv.tvs.length - 1;
      rows.push(new TableRow({ cantSplit: true, children: [
        cell([p(r(set.name, { size: 19, bold: true })), p(r([set.size, set.model].filter(Boolean).join(' · '), { size: 15, color: T.muted }), { before: 20 })], cw2[0], { last, pt: 50, pb: 50 }),
        cell([p(r(money(total), { size: 20, bold: true, color: star ? T.accent : T.text }), { align: AlignmentType.RIGHT })], cw2[1], { last, pt: 50, pb: 50 }),
        cell([p([...(star ? [r('★ ', { size: 18, color: T.accent })] : []), r(v, { size: 18, color: star ? T.text : T.muted })])], cw2[2], { last, pt: 50, pb: 50 }),
      ] }));
      report.push({ tier: t.name, tv: set.name, total: money(total) });
    });
  });
  kids.push(label('Tier combinations'), table(cw2, rows));
  if (tv.recommendedText) kids.push(p([r('★  ', { color: T.accent, size: 18 }), r('Recommended: ', { size: 18, bold: true }), r(tv.recommendedText, { size: 18 })], { before: 120 }));
}

// ---------------- global ----------------
if (P.global) {
  const g = P.global;
  kids.push(eyebrow(g.kicker || 'All tiers', true), h1(g.title || 'Global Recommendations'), sub(g.subtitle || 'Independent of setup'));
  if (g.nonNegotiables) {
    kids.push(label('The non-negotiables'));
    g.nonNegotiables.forEach(t => kids.push(p(r(t), { numbering: { reference: 'dots', level: 0 }, after: 100 })));
  }
  if (g.upgrades) kids.push(label(P.upgradesLabel || 'QOS / QOL Improvements'), itemTable(g.upgrades));
}

kids.push(p(r(P.footnote || 'Totals exclude the global recommendations. “Optimised for Experience” applies the listed upgrades in place of the core items they replace.', { color: T.dim, size: 16, italics: true }), { before: 360 }));
if (P.pricesCheckedOn) kids.push(p(r(`Prices checked on ${P.pricesCheckedOn}. Re-check before ordering.`, { color: T.dim, size: 16, italics: true }), { before: 60 }));

// ---------------- BOQ / all-in ----------------
function boqFor(b, tierName, route) {
  const lines = (b.items || []).filter(x => (!x.tiers || x.tiers.includes(tierName)) && (!x.route || x.route === 'both' || x.route === route));
  const amt = x => { const q = x.qty ?? 1; return [lo(x.rate) * q, hi(x.rate) * q]; };
  let install = [0, 0], taxable = [0, 0];
  lines.forEach(x => { install = add(install, amt(x)); if (x.taxable) taxable = add(taxable, amt(x)); });
  const tp = (b.taxPct || 0) / 100, cp = (b.contingencyPct || 0) / 100;
  const tax = [lo(taxable) * tp, hi(taxable) * tp];
  return { lines, amt, install, tax, cp };
}
if (P.boq) {
  const b = P.boq;
  kids.push(eyebrow(b.kicker || 'Budget', true), h1(b.title || 'Installation & All-in Cost'),
    sub(b.subtitle || 'Cabling, mounting and labour, with tax and a contingency, on top of the equipment totals.'));
  // line items (all tiers, experience route, so every line appears once)
  const cw = [Math.round(W * 0.46), Math.round(W * 0.12), Math.round(W * 0.20), W - Math.round(W * 0.46) - Math.round(W * 0.12) - Math.round(W * 0.20)];
  const its = b.items || [];
  const rows = [new TableRow({ tableHeader: true, children: [headCell('Item', cw[0]), headCell('Qty', cw[1], AlignmentType.RIGHT), headCell('Rate', cw[2], AlignmentType.RIGHT), headCell('Amount', cw[3], AlignmentType.RIGHT)] })];
  its.forEach((x, i) => {
    const last = i === its.length - 1, q = x.qty ?? 1;
    const scope = [x.tiers ? x.tiers.join(', ') : null, x.route && x.route !== 'both' ? `${x.route} route` : null, x.taxable ? `+${b.taxPct}% tax` : null].filter(Boolean).join(' · ');
    const k = [p(r(x.item, { size: 20 }))];
    if (scope || x.note) k.push(p(r([scope, x.note].filter(Boolean).join(' · '), { size: 15, color: T.muted, italics: true }), { before: 20 }));
    rows.push(new TableRow({ cantSplit: true, children: [
      cell(k, cw[0], { last, pt: 45, pb: 45 }),
      cell([p(r(`${q}${x.unit ? ' ' + x.unit : ''}`, { size: 19, color: T.muted }), { align: AlignmentType.RIGHT })], cw[1], { last, pt: 45, pb: 45 }),
      cell([p(r(money(x.rate), { size: 19, color: T.muted }), { align: AlignmentType.RIGHT })], cw[2], { last, pt: 45, pb: 45 }),
      cell([p(r(money([lo(x.rate) * q, hi(x.rate) * q]), { size: 20, bold: true }), { align: AlignmentType.RIGHT })], cw[3], { last, pt: 45, pb: 45 }),
    ] }));
  });
  kids.push(label('Bill of quantities'), table(cw, rows));
  // all-in summary
  const cs = [Math.round(W * 0.24), Math.round(W * 0.195), Math.round(W * 0.195), Math.round(W * 0.16)]; cs.push(W - cs.reduce((a, c) => a + c, 0));
  const srows = [new TableRow({ tableHeader: true, children: [headCell('Tier · route', cs[0]), headCell('Equipment', cs[1], AlignmentType.RIGHT), headCell('Install + tax', cs[2], AlignmentType.RIGHT), headCell('Conting.', cs[3], AlignmentType.RIGHT), headCell('All-in', cs[4], AlignmentType.RIGHT)] })];
  P.tiers.forEach((t, ti) => {
    const { cost, exp } = tierTotals(t);
    [['experience', exp], ['cost', cost]].forEach(([route, eq], ri) => {
      const q = boqFor(b, t.name, route);
      const it = add(q.install, q.tax);
      const base = b.contingencyOn === 'all' ? add(eq, it) : it;
      const cont = [lo(base) * q.cp, hi(base) * q.cp];
      const all = add(add(eq, it), cont);
      const last = ti === P.tiers.length - 1 && ri === 1;
      report.push({ tier: t.name, route, allIn: money(all) });
      const R = (v, o = {}) => p(r(money(v), { size: o.size || 16, bold: o.bold, color: o.color || T.muted }), { align: AlignmentType.RIGHT });
      srows.push(new TableRow({ cantSplit: true, children: [
        cell([p(r(ri === 0 ? t.name : '', { size: 19, bold: true })), p(r(route === 'experience' ? 'Optimised for Experience' : 'Optimised for Cost', { size: 15, color: T.muted }))], cs[0], { last, pt: 55, pb: 55 }),
        cell([R(eq)], cs[1], { last, pt: 55, pb: 55 }), cell([R(it)], cs[2], { last, pt: 55, pb: 55 }), cell([R(cont)], cs[3], { last, pt: 55, pb: 55 }),
        cell([R(all, { size: 18, bold: true, color: T.accent })], cs[4], { last, pt: 55, pb: 55 }),
      ] }));
    });
  });
  kids.push(label('All-in totals'), table(cs, srows));
  const notes = [b.equipmentNote, `Tax ${b.taxPct || 0}% on taxable lines; contingency ${b.contingencyPct || 0}% on ${b.contingencyOn === 'all' ? 'the whole budget' : 'installation and tax'}.`, b.note].filter(Boolean);
  notes.forEach(n => kids.push(p(r(n, { color: T.dim, size: 16, italics: true }), { before: 80 })));
}

const doc = new Document({
  background: { color: T.bg }, title: P.title,
  styles: { default: { document: { run: { font: T.font, size: 22, color: T.text } } } },
  numbering: { config: [{ reference: 'dots', levels: [{ level: 0, format: LevelFormat.BULLET, text: '●', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 400, hanging: 300 } }, run: { color: T.accent, size: 14 } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE.w, height: PAGE.h }, margin: { top: M, bottom: M, left: M, right: M, footer: 500 } } },
    footers: { default: new Footer({ children: [p([r(P.footer || P.title, { color: T.dim, size: 16 }), new TextRun({ children: ['\t', PageNumber.CURRENT], font: T.font, size: 16, color: T.dim })], { tabs: [{ type: TabStopType.RIGHT, position: W }] })] }) },
    children: kids,
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(outFile, b); console.log(JSON.stringify(report, null, 1)); console.log('wrote', outFile); });
