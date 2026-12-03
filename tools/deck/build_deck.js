// Final presentation (10 min): the security journey of SplitSafe.
// Order follows the professor's guideline: users -> attackers -> requirements -> STRIDE + diagrams
// -> secure architecture -> SI1 / SI2 / SI3 -> conclusion -> demo video.
// Usage: cd tools/deck && npm ci && node build_deck.js   (writes deliverables/SplitSafe_Final_Presentation.pptx)
const path = require("path");
const fs = require("fs");
const { execFileSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.join(ROOT, "deliverables", "SplitSafe_Final_Presentation.pptx");
const P = (...p) => path.join(ROOT, ...p);

// ---------------------------------------------------------------- real data from the repository
const DATA = JSON.parse(execFileSync(P(".venv", "bin", "python"), ["-c", `
import json, sys
sys.path.insert(0, 'research')
from requirements import BASELINE, SR_A, SR_B, SR_C, SR_D, AI_DECISIONS
d = [v[0] for v in AI_DECISIONS.values()]
r = {f"{e['attack']}|{e['step']}": e for e in json.load(open('evidence/d6/run2-log.json'))}
print(json.dumps(dict(counts=[len(BASELINE), len(SR_A), len(SR_B), len(SR_C), len(SR_D)],
  ai=dict(total=len(d), acc=d.count('Accepted'), mod=d.count('Modified'), rej=d.count('Rejected')), run2=r)))
`], { cwd: ROOT }).toString());
const run2 = (k) => DATA.run2[k];

// ---------------------------------------------------------------- theme
const THEME = {
  name: "SplitSafe",
  headFontFace: "Arial",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "16212E", lt1: "FFFFFF", dk2: "0B1F33", lt2: "EEF3F7",
    accent1: "12A37F", // safe / blocked (green)
    accent2: "E0483E", // attacker / threat (red)
    accent3: "F2B134", // caution (amber)
    accent4: "3D7BD9", // info (blue)
    accent5: "6B7A8C", // muted
    accent6: "9DB4CC", // light ink on dark
    hlink: "3D7BD9", folHlink: "6B7A8C",
  },
};
const HEX = THEME.colors;

// pptxgenjs cannot write theme colors, so the scheme colors are written into ppt/theme/*.xml after saving.
async function applyTheme(file, theme) {
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/theme\/theme\d+\.xml$/.test(n))) {
    let xml = await zip.file(name).async("string");
    for (const [k, v] of Object.entries(theme.colors)) {
      xml = xml.replace(new RegExp(`(<a:${k}>)[\\s\\S]*?(</a:${k}>)`), `$1<a:srgbClr val="${v}"/>$2`);
    }
    xml = xml.replace(/<a:clrScheme name="[^"]*"/, `<a:clrScheme name="${theme.name}"`);
    zip.file(name, xml);
  }
  const clean = new JSZip(); // copy files only: folder entries upset some cloud viewers
  for (const [n, f] of Object.entries(zip.files)) if (!f.dir) clean.file(n, await f.async("nodebuffer"), { createFolders: false });
  fs.writeFileSync(file, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.author = "Mootez Benslimen";
pres.title = "SplitSafe – the security journey";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;

// ---------------------------------------------------------------- icons (white or colored glyph -> PNG)
const iconCache = {};
async function icon(name, color = "FFFFFF") {
  const key = name + color;
  if (!iconCache[key]) {
    const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + color, size: 256 }));
    iconCache[key] = "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
  }
  return iconCache[key];
}

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M + 0.2, y: 1.7, w: 6.4, h: 1.2, fontSize: 60, bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M + 0.2, y: 3.05, w: 6.2, h: 1.4, fontSize: 22, color: C.accent6, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.32, w: 9, h: 0.32, fontSize: 12, bold: true, color: C.accent2, charSpacing: 2, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.66, w: W - 2 * M, h: 0.8, fontSize: 32, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "top", align: "left", margin: 0 }, text: "" } },
    { text: { text: "SplitSafe · CS424 Secure Software Design", options: { x: M, y: 7.02, w: 6, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.02, w: 0.6, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.32, w: 9, h: 0.32, fontSize: 12, bold: true, color: C.accent3, charSpacing: 2, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.66, w: W - 2 * M, h: 0.8, fontSize: 32, bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.02, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

// ---------------------------------------------------------------- helpers
const SECTIONS = {};
function newSlide(section, kicker, title, notes, master = "CONTENT") {
  if (!SECTIONS[section]) { pres.addSection({ title: section }); SECTIONS[section] = true; }
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  if (kicker) s.addText(kicker.toUpperCase(), { placeholder: "kicker" });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, valign: "top", fontSize: 14, color: C.text1, ...o });
const shadow = () => ({ type: "outer", color: "0B1F33", opacity: 0.12, blur: 8, offset: 2, angle: 90 });
function panel(s, x, y, w, h, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: o.fill || C.background2 }, line: o.line ? { color: o.line, width: 1.25 } : { type: "none" }, shadow: o.shadow ? shadow() : undefined, objectName: o.name });
}
async function badge(s, x, y, d, iconName, fill = C.accent2, glyph = "FFFFFF") {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" } });
  const g = d * 0.52;
  s.addImage({ data: await icon(iconName, glyph), x: x + (d - g) / 2, y: y + (d - g) / 2, w: g, h: g });
}
function shot(s, file, x, y, w, caption, o = {}) {
  const h = w * (o.ratio || 720 / 1280);
  s.addImage({ path: P(file), x, y, w, h, altText: caption || file, shadow: shadow() });
  if (caption) T(s, caption, { x, y: y + h + 0.06, w, h: 0.28, fontSize: 11, color: C.accent5, italic: true });
  return h;
}
function chip(s, x, y, w, text, fill, color = C.background1, h = 0.34, size = 12) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.17, fill: { color: fill }, line: { type: "none" } });
  T(s, text, { x, y, w, h, fontSize: size, bold: true, color, align: "center", valign: "middle" });
}
function stat(s, x, y, w, value, label, color = C.accent1, labelColor = C.accent5, size = 40) {
  T(s, String(value), { x, y, w, h: size / 60, fontSize: size, bold: true, color, fontFace: THEME.headFontFace });
  T(s, label, { x, y: y + size / 60 + 0.04, w, h: 0.5, fontSize: 13, color: labelColor });
}

(async () => {
  // ============================================================== 1 · title
  pres.addSection({ title: "Opening" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Opening" });
  s.addText("SplitSafe", { placeholder: "title" });
  s.addText("How a shared-expense app became secure: from user needs to blocked attacks", { placeholder: "body" });
  await badge(s, M + 0.2, 0.75, 0.75, "FaShieldHalved", C.accent1);
  T(s, [
    { text: "Mootez Benslimen", options: { bold: true, color: C.background1, breakLine: true } },
    { text: "CS424 Secure Software Design and Development · MedTech · December 2026", options: { color: C.accent6 } },
  ], { x: M + 0.2, y: 5.6, w: 6.4, h: 0.8, fontSize: 15 });
  s.addImage({ path: P("evidence/demo/02-group-page.png"), x: 7.35, y: 1.6, w: 5.4, h: 5.4 * 0.5625, rounding: false, shadow: { type: "outer", color: "000000", opacity: 0.45, blur: 20, offset: 6, angle: 90 } });
  T(s, "The running app: group “Flat 12B” (fake seed data)", { x: 7.35, y: 4.75, w: 5.4, h: 0.3, fontSize: 11, italic: true, color: C.accent6 });
  s.addNotes("(15 s) Introduce yourself and the one-line idea: groups such as flatmates record shared costs, SplitSafe computes who owes whom. Today: how its security evolved, not a tour of the deliverables.");

  // ============================================================== 2 · roadmap
  s = newSlide("Opening", "Roadmap", "Six steps, each one challenging the last",
    "(30 s) This is the plan of the talk and of the project. Each stage produced requirements that the next stage challenged. Red steps are the attacker-driven ones. I will show the key examples, not every deliverable.");
  const steps = [
    ["FaUsers", "Users", "Who needs what, from 38 real quotes", C.accent4],
    ["FaUserSecret", "Attackers", "Two attacker personas, misuse cases", C.accent2],
    ["FaListCheck", "Requirements", "38 → 57, every change traced", C.accent4],
    ["FaBug", "Threats", "STRIDE, data flows, sequences", C.accent2],
    ["FaSitemap", "Architecture", "Mechanisms and key decisions", C.accent4],
    ["FaCode", "SI1 · SI2 · SI3", "Implementation, proven by attacks", C.accent1],
  ];
  const sw = (W - 2 * M) / steps.length;
  s.addShape(pres.shapes.LINE, { x: M + sw / 2, y: 2.75, w: sw * (steps.length - 1), h: 0, line: { color: HEX.accent6, width: 2, dashType: "dash" } });
  for (let i = 0; i < steps.length; i++) {
    const [ic, head, body, col] = steps[i];
    const cx = M + i * sw + sw / 2;
    await badge(s, cx - 0.55, 2.2, 1.1, ic, col);
    T(s, String(i + 1).padStart(2, "0"), { x: cx - 1, y: 1.7, w: 2, h: 0.35, fontSize: 14, bold: true, color: col, align: "center" });
    T(s, head, { x: cx - 1, y: 3.5, w: 2, h: 0.4, fontSize: 18, bold: true, color: C.text2, align: "center", fontFace: THEME.headFontFace });
    T(s, body, { x: cx - 0.95, y: 3.95, w: 1.9, h: 0.8, fontSize: 13, color: C.accent5, align: "center" });
  }
  panel(s, M, 5.3, W - 2 * M, 1.3);
  const ev = [["144", "automated tests"], ["5", "attack reports (D6)"], ["2 min", "demo video vs. the running app"], ["0", "known vulnerable packages"]];
  ev.forEach(([v, l], i) => stat(s, M + 0.4 + i * 3.05, 5.42, 2.9, v, l, C.accent1, C.accent5, 30));

  // ============================================================== 3 · users
  s = newSlide("1 · Users", "1 · Understanding the application and its users", "Users told us that trust is the product",
    "(1 min) Explain the app with the screenshot: a group, who owes whom, the expense list. Personas come from 38 real quotes (app-store reviews, Trustpilot, Mumsnet, Splitwise help centre). Key insight: in the market leader anyone can edit anything, and users complain of expenses 'inadvertently edited and removed by any member'. That pushed security-relevant requirements into SR-A before any attacker thinking.");
  shot(s, "evidence/demo/02-group-page.png", M, 1.75, 6.1, "Group page: balances in integer cents, every expense and its receipt");
  [["38", "real user quotes"], ["3", "personas"], [String(DATA.counts[1]), "SR-A requirements"]].forEach(([v, l], i) => stat(s, M + i * 2.05, 5.55, 1.95, v, l, C.accent4));
  const personas = [
    ["FaCalculator", "Yasmine · household treasurer", "“I checked it in a spreadsheet and they were wrong”", "→ exact balances, full breakdown"],
    ["FaPlaneDeparture", "Karim · trip organizer", "“erased all of the data from a weeklong trip”", "→ FR-04 invites expire · no lost data"],
    ["FaEye", "Leila · cautious member", "“edited and removed by any member of the group”", "→ FR-18 / FR-19 who changed what, audit"],
  ];
  for (let i = 0; i < personas.length; i++) {
    const [ic, who, quote, req] = personas[i];
    const y = 1.75 + i * 1.65;
    panel(s, 7.05, y, 5.68, 1.45, { shadow: true, fill: C.background1 });
    await badge(s, 7.25, y + 0.38, 0.7, ic, i === 2 ? C.accent2 : C.accent4);
    T(s, who, { x: 8.15, y: y + 0.14, w: 4.4, h: 0.32, fontSize: 15, bold: true, color: C.text2 });
    T(s, quote, { x: 8.15, y: y + 0.5, w: 4.4, h: 0.5, fontSize: 13, italic: true, color: C.text1 });
    T(s, req, { x: 8.15, y: y + 1.04, w: 4.4, h: 0.3, fontSize: 13, bold: true, color: i === 2 ? C.accent2 : C.accent4 });
  }

  // ============================================================== 4 · attackers
  s = newSlide("2 · Attackers & requirements", "2 · From user personas to attacker personas", "The most dangerous attacker is already in the group",
    "(1 min 15) Two attackers that differ in access. AP1 is external and automated, grounded in OWASP and the PayPal incident. AP2 is an ordinary member, grounded in OWASP BOLA and a real IDOR in SplitPro, an open-source expense splitter. Key realisation: the most dangerous attacker is already inside the group. User personas wanted trust between friends; AP2 shows why the server must enforce it.");
  const aps = [
    ["FaRobot", "AP1 · external credential stuffer", "Leaked password lists + automation", "~35,000 PayPal accounts taken in 3 days (Dec 2022) with reused passwords", ["MS-01 stuffing /login", "MS-05 account enumeration"], false],
    ["FaUserSecret", "AP2 · curious / greedy member", "A normal account, a browser, dev tools", "SplitPro: increment a userId in the URL → read every user’s email", ["MS-02 change group ID", "MS-03 edit others’ expenses", "MS-04 guess invite links"], true],
  ];
  for (let i = 0; i < aps.length; i++) {
    const [ic, name, has, real, ms, main] = aps[i];
    const x = M + i * 6.17, w = 5.9;
    panel(s, x, 1.75, w, 3.35, { fill: main ? "FDEDEC" : C.background2, line: main ? HEX.accent2 : undefined });
    await badge(s, x + 0.3, 2.0, 0.85, ic, C.accent2);
    T(s, name, { x: x + 1.35, y: 2.02, w: w - 1.6, h: 0.4, fontSize: 18, bold: true, color: C.text2, fontFace: THEME.headFontFace });
    T(s, has, { x: x + 1.35, y: 2.45, w: w - 1.6, h: 0.35, fontSize: 14, color: C.accent5 });
    if (main) chip(s, x + w - 1.55, 1.55, 1.4, "MAIN RISK", C.accent2, C.background1, 0.32, 11);
    T(s, [{ text: "Real case  ", options: { bold: true, color: C.accent2 } }, { text: real }], { x: x + 0.3, y: 3.1, w: w - 0.6, h: 0.75, fontSize: 14 });
    ms.forEach((m, j) => chip(s, x + 0.3 + j * 1.85, 4.3, 1.75, m, C.background1, C.text2, 0.5, 11));
  }
  T(s, "What changed in the requirements (SR-A → SR-B)", { x: M, y: 5.35, w: 8, h: 0.35, fontSize: 16, bold: true, color: C.text2 });
  const deltas = [["FR-17", "Server checks every ID; non-member gets the same 404 as a missing one"], ["NFR-20 · new", "10 tries / IP / 15 min, lockout after 5, generic error"], ["NFR-22 · new", "Random UUIDs instead of sequential IDs"]];
  deltas.forEach(([id, d], i) => {
    const x = M + i * 4.1;
    chip(s, x, 5.85, 1.45, id, C.text2, C.background1, 0.34, 12);
    T(s, d, { x, y: 6.27, w: 3.85, h: 0.6, fontSize: 13 });
  });

  // ============================================================== 5 · requirements
  s = newSlide("2 · Attackers & requirements", "2 · Evolving security requirements (SR-B → SR-C → SR-D)", `Requirements grew from ${DATA.counts[0]} to ${DATA.counts[4]}, every change traced`,
    "(1 min) The chart is the story in numbers. The AI review (standardized course prompt, run unchanged) gave 48 suggestions; I accepted 29, modified 13 and rejected 6 with reasons. Example of a modification: AI-24 wanted every payment to wait for confirmation; that hurt P1, so instead the recipient is notified and can delete it. FR-17 on the right shows how one requirement hardened at each stage.");
  s.addChart(pres.charts.BAR, [{ name: "Requirements", labels: ["Baseline", "SR-A users", "SR-B attackers", "SR-C AI review", "SR-D STRIDE"], values: DATA.counts }], {
    x: M, y: 1.7, w: 6.6, h: 3.3, barDir: "col", barGapWidthPct: 55,
    chartColors: [HEX.accent4], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelColor: HEX.dk2, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false,
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 65,
    showLegend: false, showTitle: false,
  });
  panel(s, M, 5.25, 6.6, 1.55);
  T(s, "AI review (standard course prompt)", { x: M + 0.25, y: 5.35, w: 6, h: 0.3, fontSize: 13, bold: true, color: C.text2 });
  [[DATA.ai.total, "suggestions", C.text2], [DATA.ai.acc, "accepted", C.accent1], [DATA.ai.mod, "modified", C.accent3], [DATA.ai.rej, "rejected, with reasons", C.accent2]]
    .forEach(([v, l, col], i) => stat(s, M + 0.25 + i * 1.6, 5.68, 1.55, v, l, col, C.accent5, 28));
  T(s, "One requirement, four stages: FR-17", { x: 7.65, y: 1.7, w: 5.1, h: 0.4, fontSize: 18, bold: true, color: C.text2, fontFace: THEME.headFontFace });
  const fr17 = [
    ["Baseline", "Group data only for logged-in members of that group", C.accent5],
    ["SR-B · AP2 / MS-02", "Server checks membership for every ID in a request; same “not found” for non-members", C.accent2],
    ["SR-C · AI-34", "…and denies the request if the check itself fails (fail closed)", C.accent3],
    ["Implemented", "src/authz.js member() · 70 permission-matrix tests", C.accent1],
  ];
  s.addShape(pres.shapes.LINE, { x: 7.84, y: 2.45, w: 0, h: 3.6, line: { color: HEX.accent6, width: 2 } });
  fr17.forEach(([h, b, col], i) => {
    const y = 2.3 + i * 1.18;
    s.addShape(pres.shapes.OVAL, { x: 7.69, y, w: 0.3, h: 0.3, fill: { color: col }, line: { color: HEX.lt1, width: 2 } });
    T(s, h, { x: 8.2, y: y - 0.04, w: 4.5, h: 0.32, fontSize: 14, bold: true, color: col });
    T(s, b, { x: 8.2, y: y + 0.3, w: 4.5, h: 0.7, fontSize: 13 });
  });

  // ============================================================== 6 · STRIDE
  s = newSlide("3 · Threats", "3 · Threat modeling", "STRIDE: 20 threats on 10 assets, 3 gaps found",
    "(1 min) STRIDE was applied asset by asset. Most threats were already covered by SR-C, which shows the earlier stages worked. But STRIDE on the receipt store found two gaps (T-07 malicious upload, T-12 receipt disclosure) and one on the session secret (T-13). Those became FR-28 and NFR-30, so SR-D has 57 requirements.");
  const stride = [
    ["S", "Spoofing", "T-01 credential stuffing on /login", "NFR-20 · NFR-07"],
    ["T", "Tampering", "T-04 member edits others’ expense", "FR-09 · NFR-27"],
    ["R", "Repudiation", "T-09 fake “I paid”, later denied", "FR-19 · FR-22"],
    ["I", "Info. disclosure", "T-10 IDOR across groups", "FR-17 · NFR-22"],
    ["D", "Denial of service", "T-16 victim locked out on purpose", "NFR-20 (reset unlocks)"],
    ["E", "Elevation", "T-19 leaked invite link", "FR-04 · FR-05"],
  ];
  stride.forEach(([L, name, thr, cov], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = M + col * 3.95, y = 1.75 + row * 1.7, w = 3.75, h = 1.52;
    panel(s, x, y, w, h);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.22, w: 0.75, h: 0.75, fill: { color: C.text2 }, line: { type: "none" } });
    T(s, L, { x: x + 0.2, y: y + 0.22, w: 0.75, h: 0.75, fontSize: 26, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    T(s, name, { x: x + 1.15, y: y + 0.16, w: w - 1.3, h: 0.3, fontSize: 14, bold: true, color: C.text2 });
    T(s, thr, { x: x + 1.15, y: y + 0.5, w: w - 1.3, h: 0.5, fontSize: 12 });
    T(s, "✓ " + cov, { x: x + 1.15, y: y + 1.08, w: w - 1.3, h: 0.3, fontSize: 12, bold: true, color: C.accent1 });
  });
  panel(s, 8.65, 1.75, 4.08, 4.92, { fill: "FDEDEC", line: HEX.accent2 });
  await badge(s, 8.9, 1.98, 0.7, "FaTriangleExclamation", C.accent2);
  T(s, "Gaps found → SR-D", { x: 9.75, y: 2.1, w: 2.9, h: 0.45, fontSize: 16, bold: true, color: C.accent2 });
  T(s, [
    { text: "T-07 · Tampering", options: { bold: true, breakLine: true } },
    { text: "HTML or SVG disguised as a receipt; ../ in the file name", options: { breakLine: true } },
    { text: "T-12 · Disclosure", options: { bold: true, breakLine: true } },
    { text: "guessing a receipt URL", options: { breakLine: true } },
    { text: "→ FR-28: type read from the file’s bytes, random name outside the web root", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "T-13 · Disclosure", options: { bold: true, breakLine: true } },
    { text: "session secret committed to Git → forged cookies", options: { breakLine: true } },
    { text: "→ NFR-30: secret only in .env; no start without 256 bits", options: { bold: true, color: C.accent1 } },
  ], { x: 8.9, y: 2.85, w: 3.65, h: 3.7, fontSize: 13, paraSpaceAfter: 3 });

  // ============================================================== 7 · DFD
  s = newSlide("3 · Threats", "3 · Diagrams → trust boundaries and attack points", "Where attacks cross a trust boundary",
    "(1 min) Walk the diagram left to right: untrusted browser, server processes, data stores, mail provider. Threat IDs sit on the element they target. The privilege boundary TB-04 (member → another group's data) is the riskiest because AP2 is already inside TB-01: authentication alone does not stop him. That is why authorization got its own process in the diagram and its own service in the code.");
  s.addImage({ path: P("design/dfd.png"), x: M, y: 1.75, w: 8.6, h: 8.6 * 1667 / 3094, altText: "Data-flow diagram with trust boundaries" });
  const tbs = [
    ["TB-01", "browser → server: credentials, cookie, forms, files"],
    ["TB-02", "server → data stores: SQL, receipts, audit"],
    ["TB-03", "server → email: reset and invite links"],
    ["TB-04", "member → another group’s data"],
    ["TB-05", "member → organizer functions"],
    ["TB-06", "operator → server: secret, npm packages"],
  ];
  tbs.forEach(([id, d], i) => {
    const y = 1.75 + i * 0.8, hot = id === "TB-04";
    chip(s, 9.5, y, 1.0, id, hot ? C.accent2 : C.text2, C.background1, 0.32, 12);
    T(s, d, { x: 10.65, y: y - 0.02, w: 2.1, h: 0.75, fontSize: 12, bold: hot, color: hot ? C.accent2 : C.text1 });
  });
  T(s, "TB-04 is the riskiest: AP2 is already inside TB-01", { x: 9.5, y: 6.6, w: 3.25, h: 0.35, fontSize: 12, italic: true, color: C.accent2 });

  // ============================================================== 8 · sequences
  s = newSlide("3 · Threats", "3 · Diagrams → trust boundaries and attack points", "When, inside a request, the attacker gets a chance",
    "(1 min) The DFD shows where data crosses a boundary; the sequence diagrams show WHEN in a request the attacker gets a chance. Left: AP2 controls the ID in the URL, so the check must happen after the session and before any data is read, in one place. Right: the browser attaches the cookie to a forged request automatically, and since same host + different port counts as same site, SameSite=Lax is not enough; only a token the attacker cannot read stops it.");
  const seqH = 3.75;
  s.addImage({ path: P("design/seq-authz.png"), x: M, y: 1.7, w: seqH * 1752 / 1161, h: seqH, altText: "Authorization sequence" });
  s.addImage({ path: P("design/seq-csrf.png"), x: 7.4, y: 1.7, w: seqH * 1265 / 992, h: seqH, altText: "CSRF sequence" });
  const aps2 = [
    [M, 5.95, "The ID comes from the attacker (T-04, T-10)", "One central check, deny by default, 404 leaks nothing"],
    [7.4, 5.35, "The cookie is sent automatically (T-05)", "Synchronizer token on every POST, even multipart"],
  ];
  for (const [x, w, a, d] of aps2) {
    panel(s, x, 5.6, w, 1.2);
    await badge(s, x + 0.2, 5.82, 0.6, "FaCrosshairs", C.accent2);
    T(s, a, { x: x + 0.95, y: 5.72, w: w - 1.1, h: 0.35, fontSize: 14, bold: true, color: C.accent2 });
    T(s, "→ " + d, { x: x + 0.95, y: 6.1, w: w - 1.1, h: 0.6, fontSize: 13, bold: true, color: C.accent1 });
  }

  // ============================================================== 9 · architecture
  s = newSlide("4 · Architecture", "4 · Secure architecture and design", "Every request passes the same chain of checks",
    "(1 min) Every request passes the same chain, each step answering one requirement or threat; data stores are reachable only through prepared statements. The two decisions that matter most: 1) a central authorization service, because AP2 is an insider and a check forgotten in one route is an IDOR; 2) server-side sessions with CSRF tokens instead of a JWT in the browser, because logout and password reset must be able to kill a stolen session. How it evolved: the first design had per-route checks; the D3 attacker work moved them into one service, and STRIDE added the upload rules and the secret check.");
  s.addImage({ path: P("design/architecture.png"), x: M, y: 1.65, w: W - 2 * M, h: (W - 2 * M) * 1028 / 3927, altText: "Architecture: request pipeline" });
  const decisions = [
    ["FaUserShield", "Decision 1 · central authorization", "Every route reads data only through src/authz.js; missing ID and non-member → same 404; error → deny", "Why: AP2 is an insider; one place to audit and test (T-04, T-10)", "Rejected: checks written in each route"],
    ["FaKey", "Decision 2 · revocable sessions + CSRF", "Opaque HttpOnly cookie, new ID at login, destroyed at logout, 30 min idle / 12 h max", "Why: logout and reset must kill a stolen session (FR-02, FR-20)", "Rejected: JWT kept in localStorage"],
  ];
  for (let i = 0; i < decisions.length; i++) {
    const [ic, h, what, why, rej] = decisions[i];
    const x = M + i * 6.17, w = 5.9;
    panel(s, x, 5.0, w, 1.85, { shadow: true, fill: C.background1 });
    await badge(s, x + 0.25, 5.22, 0.7, ic, C.accent1);
    T(s, h, { x: x + 1.15, y: 5.15, w: w - 1.35, h: 0.35, fontSize: 15, bold: true, color: C.text2 });
    T(s, [{ text: what, options: { breakLine: true } }, { text: why, options: { bold: true, color: C.accent1, breakLine: true } }, { text: rej, options: { color: C.accent5 } }],
      { x: x + 1.15, y: 5.52, w: w - 1.35, h: 1.25, fontSize: 12, paraSpaceAfter: 2 });
  }

  // ============================================================== 10 · SI1
  const x2 = run2("xss|stored payload viewed by another member");
  s = newSlide("5 · Implementation", "5 · Secure implementation · SI1 inputs and outputs", "SI1 · Five attacks on inputs and outputs, five blocks",
    "(1 min 15) These attacks were run with a real browser against the local app (D6 script, then a retest, and again in the demo video). Screenshots: the XSS payload is shown as text with zero alerts; the attacker page's forged delete gets 403; the HTML file renamed .png is rejected from its bytes. The allow-list snippet is why mass assignment changed nothing. Honest note: the app was designed safe, so the reports say 'already safe because…' with file and line; testing did find one real bug (a 500 on invalid input), fixed before release.");
  const si1 = [
    ["SQL injection  ' OR '1'='1", `${run2("sqli|login bypass attempt").status} · stored as text`, "prepared SQL (NFR-26)"],
    ["Mass assignment  createdBy=…", "extra fields ignored", "zod allow-list (NFR-27)"],
    ["Stored XSS  <script>", `${x2.dialogs} alerts · escaped`, "EJS escaping + CSP (NFR-25)"],
    ["HTML file as receipt.png", `${run2("upload|htmlAsPng").status} rejected`, "magic bytes, 2 MB (FR-28)"],
    ["CSRF from another port", `${run2("csrf|cross-origin auto-submitting form").status} · data kept`, "CSRF token (NFR-23)"],
  ];
  for (let i = 0; i < si1.length; i++) {
    const [a, r, c] = si1[i];
    const y = 1.75 + i * 0.7;
    panel(s, M, y, 6.55, 0.6);
    await badge(s, M + 0.12, y + 0.1, 0.4, "FaBolt", C.accent2);
    T(s, a, { x: M + 0.65, y, w: 2.6, h: 0.6, fontSize: 13, bold: true, color: C.text2, valign: "middle" });
    chip(s, M + 3.3, y + 0.13, 1.55, r, C.accent1, C.background1, 0.34, 11);
    T(s, c, { x: M + 4.95, y, w: 1.55, h: 0.6, fontSize: 11, color: C.accent5, valign: "middle" });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 5.35, w: 6.55, h: 1.5, rectRadius: 0.08, fill: { color: "1E2733" }, line: { type: "none" } });
  T(s, "// src/validation.js – explicit allow-list (NFR-27)\nexpense: z.object({\n  description: z.string().trim().min(1).max(500),\n  amount, payerId: uuid, participants: idList,\n})   // unknown keys (createdBy, groupId…) are dropped",
    { x: M + 0.25, y: 5.45, w: 6.1, h: 1.3, fontSize: 11, color: "E6EDF3", fontFace: "Courier New" });
  const g = [["06-xss-escaped", "XSS shown as plain text"], ["07-csrf-attacker-page", "Attacker page on port 4000"], ["08-csrf-blocked", "Forged delete → 403"], ["09-upload-rejected", "HTML renamed .png → 400"]];
  g.forEach(([f, c], i) => shot(s, `evidence/demo/${f}.png`, 7.45 + (i % 2) * 2.7, 1.75 + Math.floor(i / 2) * 2.0, 2.55, c));
  panel(s, 7.45, 5.8, 5.25, 1.05, { fill: "E7F6F1" });
  T(s, [{ text: "Retest (D6): ", options: { bold: true, color: C.accent1 } }, { text: "hidden fields createdBy, groupId, amount_cents and role sent by Carol were all ignored; she stays the creator." }],
    { x: 7.65, y: 5.9, w: 4.9, h: 0.85, fontSize: 12, valign: "middle" });

  // ============================================================== 11 · SI2
  s = newSlide("5 · Implementation", "5 · Secure implementation · SI2 authentication", "SI2 · Authentication against the credential stuffer",
    "(1 min) Walk the sequence diagram: per-IP limit first, then a lookup with a bound parameter; an unknown email still runs a dummy Argon2id check so timing does not leak; the 5th failure locks the account and emails the owner; success regenerates the session ID. Screenshots from the demo: the same generic message for every failure, and the lockout email. Self-audit (D7): no secret in Git, ID changes at login, logout kills the server session. Biggest remaining gap: no MFA.");
  const lh = 5.15;
  s.addImage({ path: P("design/seq-login.png"), x: M, y: 1.7, w: lh * 1171 / 1402, h: lh, altText: "Login sequence" });
  const auth = [
    ["FaLock", "Argon2id", "19 MiB, t=2, unique salt (NFR-07)"],
    ["FaGaugeHigh", "Throttling", "10 tries / IP / 15 min (NFR-20)"],
    ["FaUserLock", "Lockout", "after 5 failures: 15 min + email"],
    ["FaMask", "No enumeration", "same page + dummy hash (FR-01)"],
    ["FaRotate", "Sessions", "new ID at login, destroyed at logout"],
    ["FaEnvelope", "Reset", "256-bit token, hashed, 30 min, single use"],
  ];
  for (let i = 0; i < auth.length; i++) {
    const [ic, h, d] = auth[i];
    const y = 1.75 + i * 0.72;
    await badge(s, 5.15, y, 0.5, ic, C.accent1);
    T(s, h, { x: 5.8, y: y - 0.04, w: 3.1, h: 0.3, fontSize: 14, bold: true, color: C.text2 });
    T(s, d, { x: 5.8, y: y + 0.25, w: 3.1, h: 0.35, fontSize: 12, color: C.accent5 });
  }
  panel(s, 5.15, 6.1, 3.75, 0.82, { fill: "E7F6F1" });
  T(s, [{ text: "D7 self-audit: ", options: { bold: true, color: C.accent1 } }, { text: "no secret in Git · ID changes at login · logout kills the session · top fix: TOTP MFA" }],
    { x: 5.3, y: 6.13, w: 3.5, h: 0.76, fontSize: 11, valign: "middle" });
  shot(s, "evidence/demo/11-login-generic-error.png", 9.2, 1.75, 3.53, "Every failure gets the same message");
  shot(s, "evidence/demo/13-lockout-email.png", 9.2, 4.25, 3.53, "Lockout email after the 5th failure");

  // ============================================================== 12 · SI3
  s = newSlide("5 · Implementation", "5 · Secure implementation · SI3 hardening", "SI3 · Authorization, secrets, dependencies, logging, CI",
    "(1 min 15) Authorization: the permission matrix from the design became 70 automated tests, 14 actions × 5 roles; removing the creator check made tests fail, so they really test something. Screenshots: Bob gets 403 on Alice's expense and 404 on Dave's group; the audit trail and the security log record it. Secrets only in .env; dependencies pinned and audited (0 vulnerabilities); CI runs tests, the coverage gate and npm audit with a read-only token.");
  const ok = { fill: { color: "D7F0E8" }, color: HEX.accent1, bold: true }, no = { fill: { color: "FBDDDA" }, color: HEX.accent2, bold: true }, nf = { fill: { color: HEX.lt2 }, color: HEX.accent5 };
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 }, align: "center" } });
  const cell = (t) => ({ text: t, options: { align: "center", ...(t === "✓" || t === "200" ? ok : t === "403" ? no : nf) } });
  const rows = [
    ["View group", "login", "404", "200", "200", "200"],
    ["Edit / delete expense", "login", "404", "403", "✓", "✓"],
    ["Delete settlement", "login", "404", "403", "✓", "✓"],
    ["Create / revoke invite", "login", "404", "403", "403", "✓"],
    ["Remove member", "login", "404", "403", "403", "✓"],
  ];
  s.addTable([["Action", "Anon", "Outsider", "Member", "Creator", "Organizer"].map((t, i) => i ? hdr(t) : { text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 } } }),
    ...rows.map((r) => [{ text: r[0], options: { bold: true, color: HEX.dk2 } }, ...r.slice(1).map(cell)])], {
    x: M, y: 1.75, w: 6.55, colW: [2.05, 0.75, 0.9, 0.9, 0.9, 1.05], rowH: 0.42, fontSize: 12, fontFace: "Calibri", color: HEX.dk1,
    border: { type: "solid", pt: 1, color: "FFFFFF" }, valign: "middle", margin: 0.06,
  });
  stat(s, M, 4.45, 2.0, "144", "tests passing", C.accent1, C.accent5, 30);
  stat(s, M + 2.15, 4.45, 2.0, "70", "permission-matrix tests", C.accent4, C.accent5, 30);
  stat(s, M + 4.3, 4.45, 2.25, "100 %", "lines covered in money.js", C.accent4, C.accent5, 30);
  const hard = [
    ["FaKey", "Secrets", "only in git-ignored .env"],
    ["FaBoxOpen", "Dependencies", "lock file · npm audit: 0"],
    ["FaFileLines", "Logging", "events, never passwords"],
    ["FaGears", "CI", "tests + audit, read-only token"],
  ];
  for (let i = 0; i < hard.length; i++) {
    const [ic, h, d] = hard[i];
    const x = M + (i % 2) * 3.3, y = 5.55 + Math.floor(i / 2) * 0.68;
    await badge(s, x, y, 0.5, ic, C.text2);
    T(s, h, { x: x + 0.62, y: y - 0.03, w: 2.6, h: 0.28, fontSize: 13, bold: true, color: C.text2 });
    T(s, d, { x: x + 0.62, y: y + 0.24, w: 2.6, h: 0.3, fontSize: 12, color: C.accent5 });
  }
  const g3 = [["04-edit-forbidden", "Bob edits Alice’s expense → 403"], ["05-idor-404", "Bob opens Dave’s group → 404"], ["10-audit-trail", "Append-only audit trail"], ["14-security-log", "Security log written in the demo"]];
  g3.forEach(([f, c], i) => shot(s, `evidence/demo/${f}.png`, 7.45 + (i % 2) * 2.7, 1.75 + Math.floor(i / 2) * 2.55, 2.55, c));

  // ============================================================== 13 · conclusion
  s = newSlide("6 · Conclusion", "6 · Conclusion", "What changed, and what is still open",
    "(45 s) Summarise the chain: users told us trust and correctness matter; attackers showed the insider is the main risk; STRIDE caught upload and secret gaps; the design centralised authorization and kept sessions revocable; the implementation was proven with real attacks and 144 tests. Be honest about limits. Then switch to the demo video.", "CONTENT_DARK");
  [[String(DATA.counts[4]), "requirements, all traced"], ["20", "STRIDE threats on 10 assets"], ["144", "tests, incl. 70-case matrix"], ["0", "known vulnerable packages"]]
    .forEach(([v, l], i) => stat(s, M + i * 3.05, 1.7, 2.9, v, l, C.accent1, C.accent6, 44));
  const evo = [
    "Users → trust between members: who changed what, audit trail",
    "Attackers → the insider (AP2) is the main risk",
    "STRIDE → 3 gaps closed (uploads, session secret)",
    "Design → central authorization, revocable sessions",
    "Implementation → every attack in the demo blocked",
  ];
  const lim = [
    "No MFA yet: TOTP is the first planned fix",
    "HTTPS only configured for production",
    "No email verification; mail goes to a local outbox",
    "Payments count before the recipient confirms",
    "No backups, load tests or uptime monitoring",
  ];
  T(s, "Security evolution", { x: M, y: 3.25, w: 5.9, h: 0.4, fontSize: 18, bold: true, color: C.accent1 });
  T(s, "Still open", { x: 6.83, y: 3.25, w: 5.9, h: 0.4, fontSize: 18, bold: true, color: C.accent3 });
  for (let i = 0; i < 5; i++) {
    const y = 3.8 + i * 0.6;
    s.addImage({ data: await icon("FaCircleCheck", HEX.accent1), x: M, y: y + 0.04, w: 0.3, h: 0.3 });
    T(s, evo[i], { x: M + 0.45, y, w: 5.5, h: 0.5, fontSize: 14, color: C.background1 });
    s.addImage({ data: await icon("FaCircleExclamation", HEX.accent3), x: 6.83, y: y + 0.04, w: 0.3, h: 0.3 });
    T(s, lim[i], { x: 7.28, y, w: 5.45, h: 0.5, fontSize: 14, color: C.background1 });
  }

  // ============================================================== 14 · demo
  s = newSlide("Demo", "Demo video · recorded against the local app with fake data", "Demo: normal use, then the attacks",
    "(remaining time) Play the embedded video (click it in slide-show mode). File: evidence/demo/splitsafe-demo.mp4. It was recorded by a scripted real browser (app/scripts/record-demo.mjs) against the local app with fake data; captions explain each step.", "CONTENT_DARK");
  const poster = "data:image/png;base64," + fs.readFileSync(P("evidence/demo/poster.png")).toString("base64");
  s.addMedia({ type: "video", path: P("evidence/demo/splitsafe-demo.mp4"), x: M, y: 1.7, w: 7.6, h: 7.6 * 0.5625, cover: poster });
  T(s, "Click the video to play in slide-show mode · evidence/demo/splitsafe-demo.mp4", { x: M, y: 6.1, w: 7.6, h: 0.3, fontSize: 12, italic: true, color: C.accent6 });
  const scenes = [
    ["1", "Normal use: expense + receipt → balances, notification", C.accent4],
    ["2", "Edit another’s expense / open another group → 403 / 404", C.accent2],
    ["3", "Stored XSS → shown as text, 0 alerts", C.accent2],
    ["4", "CSRF from port 4000 → 403, data kept", C.accent2],
    ["5", "HTML renamed .png → 400", C.accent2],
    ["6", "Audit trail → every change recorded", C.accent1],
    ["7", "5 wrong passwords → lockout + email", C.accent2],
  ];
  scenes.forEach(([n, t, col], i) => {
    const y = 1.75 + i * 0.62;
    s.addShape(pres.shapes.OVAL, { x: 8.55, y, w: 0.42, h: 0.42, fill: { color: col }, line: { type: "none" } });
    T(s, n, { x: 8.55, y, w: 0.42, h: 0.42, fontSize: 13, bold: true, color: C.background1, align: "center", valign: "middle" });
    T(s, t, { x: 9.12, y: y - 0.04, w: 3.6, h: 0.55, fontSize: 13, color: C.background1, valign: "middle" });
  });

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("saved", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
