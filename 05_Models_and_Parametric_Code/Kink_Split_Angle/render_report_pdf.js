#!/usr/bin/env node
/* Render the UTF-8 derivation Markdown to an archival PDF for local review.
 * The authoritative editable typeset source remains the XeLaTeX .tex file.
 */
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");
const katex = require("katex");
const { marked } = require("marked");

const root = __dirname;
const sourceName = fs.readdirSync(root).find(
  (name) => name.startsWith("THETA12_POSITION_MAP_COMPLETE_DERIVATION_") && name.endsWith(".md")
);
if (!sourceName) throw new Error("Derivation Markdown source not found");
const source = path.join(root, sourceName);
const outDir = path.join(root, "output", "pdf");
fs.mkdirSync(outDir, { recursive: true });
const htmlPath = path.join(outDir, "theta12_position_map_complete_derivation_20260719.html");
const pdfPath = path.join(outDir, "theta12_position_map_complete_derivation_20260719.pdf");

let markdown = fs.readFileSync(source, "utf8");
const equations = [];
markdown = markdown.replace(/\\\[([\s\S]*?)\\\]/g, (_, equation) => {
  const token = `@@DISPLAY_EQUATION_${equations.length}@@`;
  equations.push(equation.trim());
  return `\n\n${token}\n\n`;
});

let body = marked.parse(markdown, { gfm: true });
body = body.replace(/<p>@@DISPLAY_EQUATION_(\d+)@@<\/p>/g, (_, index) => {
  const rendered = katex.renderToString(equations[Number(index)], {
    displayMode: true,
    throwOnError: false,
    strict: false,
    output: "htmlAndMathml",
  });
  return `<div class="equation">${rendered}</div>`;
});

const katexCss = require.resolve("katex/dist/katex.min.css").replace(/\\/g, "/");
const baseHref = `file:///${root.replace(/\\/g, "/")}/`;
const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<base href="${baseHref}">
<title>theta1-theta2 independent-angle derivation and objective Abaqus verification</title>
<link rel="stylesheet" href="file:///${katexCss}">
<style>
@page { size: A4; margin: 17mm 16mm 18mm; }
* { box-sizing: border-box; }
body { margin: 0; color: #20282d; font: 9.6pt/1.53 "Microsoft YaHei", "Noto Sans CJK SC", Arial, sans-serif; }
h1 { color: #26566d; font-size: 21pt; line-height: 1.30; text-align: center; margin: 52mm 7mm 8mm; }
h1::after { content: "Independent-angle formulation · position map · objective FE audit | 2026-07-19"; display: block; margin-top: 7mm; color: #96733b; font: 9.2pt/1.4 Arial, sans-serif; letter-spacing: .02em; }
h2 { color: #2f6f8f; font-size: 14.2pt; border-bottom: 1px solid #b2c8d2; padding-bottom: 2mm; margin: 8mm 0 3.6mm; break-after: avoid; }
h3 { color: #75543f; font-size: 11.5pt; margin: 5.5mm 0 2.2mm; break-after: avoid; }
p { margin: 1.8mm 0; orphans: 3; widows: 3; }
ul, ol { margin: 2mm 0 3mm 5mm; padding-left: 5mm; }
li { margin: .8mm 0; }
strong { color: #204a5d; }
code { color: #764c42; background: #f4efe9; padding: .10em .25em; border-radius: 2px; font-family: Consolas, monospace; font-size: .92em; }
.equation { text-align: center; margin: 2.4mm 0; break-inside: avoid; overflow: visible; }
.equation .katex-display { margin: 0; }
.equation .katex { font-size: .91em; }
img { display: block; max-width: 100%; max-height: 222mm; width: auto; height: auto; margin: 4mm auto; break-inside: avoid; }
table { width: 100%; border-collapse: collapse; margin: 3mm 0 4mm; font-size: 7.7pt; line-height: 1.35; break-inside: auto; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th { color: #204a5d; background: #edf3f5; font-weight: 700; }
th, td { border: .45pt solid #bcc7cc; padding: 1.1mm 1.3mm; vertical-align: top; }
blockquote { margin: 3mm 3mm; padding: 2mm 4mm; border-left: 2.5mm solid #ddaa4b; background: #f9f5ec; }
h1 + p { margin-top: 18mm; }
h1 + h2, h1 + p + p + h2 { page-break-before: always; }
h2, h3, .equation, img { break-inside: avoid; }
</style>
</head>
<body>${body}</body>
</html>`;
fs.writeFileSync(htmlPath, html, "utf8");

const candidates = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
];
const browser = candidates.find(fs.existsSync);
if (!browser) throw new Error("Chrome or Edge not found");
const result = spawnSync(browser, [
  "--headless", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
  "--run-all-compositor-stages-before-draw", `--print-to-pdf=${pdfPath}`,
  "--no-pdf-header-footer", `file:///${htmlPath.replace(/\\/g, "/")}`,
], { encoding: "utf8" });
if (result.status !== 0) throw new Error(result.stderr || result.stdout || "PDF render failed");
process.stdout.write(`${pdfPath}\n`);

