# paper-deep-reader

[简体中文](README.md) | **English**

[![License: MIT](https://img.shields.io/badge/License-MIT-4A7C7E.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-v2.5-6B7F82.svg)](#workflow--repository-layout)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Claude_Code_%7C_Codex_%7C_Cursor_%7C_Antigravity-B86B52.svg)](#quick-start)
[![Output](https://img.shields.io/badge/Output-Offline_Single--File_HTML-5E8C61.svg)](#live-preview)

**An Agent Skill for deep paper reading that turns research papers into offline interactive web pages ready to replace the original paper.**

Give it a local PDF, arXiv link, Open-Access DOI, Zotero item, or Markdown / LaTeX manuscript. It verifies equations, figures, and numbers against the source, then outputs one self-contained `.html` file—complete, low-hallucination, and packed with figure guides, hoverable symbols, margin notes, and interactive demos.

---

## Live Preview

- **Online Interactive Demos (GitHub Pages)**: [Vaswani et al. (2017) *Attention Is All You Need* (English)](https://yangyannick.github.io/paper-deep-reader/examples/vaswani-2017-attention-en.html) · [简体中文版](https://yangyannick.github.io/paper-deep-reader/examples/vaswani-2017-attention-zh.html)
- **Original Paper (Open Access)**: [Vaswani et al. (2017), *Attention Is All You Need* (NeurIPS 2017 / `arXiv:1706.03762v7`, 15 pp. with Attention Visualizations Appendix)](https://arxiv.org/abs/1706.03762)

Generated natively from the complete 15-page `arXiv:1706.03762v7` preprint (covering all 5 original figures, 4 tables, and appendix visualizations) with offline KaTeX fonts bundled (`1.73 MB` English / `1.80 MB` Chinese single-file HTML—works offline out of the box). Pass `arXiv:1706.03762` to `$paper-deep-reader` to reproduce.

| Editorial Layout, Core Summary & Floating Symbol Sheet | Interactive Equation Demo, In-Math Hover & Highlights |
| :---: | :---: |
| ![Editorial Layout and Floating Symbol Sheet](docs/images/preview-en-hero.png) | ![Interactive Equation Demo and In-Math Symbol Hover](docs/images/preview-en-interactive.png) |
| **High-DPI Original Figure & Right-Rail Floating Reading Guide** | **Vector Chart, Wide-Screen Margin Notes & Interactive Table** |
| ![Original Figure and Floating Reading Guide](docs/images/preview-en-reading-tools.png) | ![Vector Chart, Margin Notes and Interactive Table](docs/images/preview-en-charts-table.png) |

**Three Built-In Reading Themes (Warm Paper · Clean White · Midnight Slate — dark mode automatically prints on clean white paper)**

![Warm Paper, Clean White, and Midnight Slate theme comparison](docs/images/preview-en-themes.png)

---

## Core Features

- **Full-paper fidelity with low hallucination**: Preserves every section, equation, figure, table, footnote, and appendix (secondary bulk folds cleanly away). Each PDF page is rendered and inspected directly, with automated checks for missing figures, tables, and unexplained equation symbols.
- **High-DPI original figures + floating reading guides**: Quantitative charts are redrawn as crisp vector SVGs, while architecture and pathway figures stay sharp at 240 DPI with box-by-box walkthroughs. Click **📌 Float / 📌 Guide** to pin the guide beside the figure—or expand it inside the pan/zoom Lightbox while inspecting details.
- **Hoverable equation symbols with a one-click toggle**: Hover over rendered math to see what any symbol means, turn **Hover Tips** on or off anytime from the top bar, or open a searchable floating symbol sheet in the right margin without blocking the text.
- **Three reading themes + highlight & margin-note workbench**: Switch between Warm Paper, Clean White, and Midnight Slate Dark (with clean white-paper print CSS) and adjust font size. Highlight passages in 3 colors, attach wide-screen margin notes or figure notes, and export everything to Markdown in one click (ready to paste into any AI chat for follow-up questions).
- **Clear split between diagrams, worked examples, and interactive demos**: Static visuals, collapsible step-by-step numerical walkthroughs, and equation-backed interactive demos each serve a distinct role—interactivity is built only where manipulation genuinely clarifies a hard concept, never as cookie-cutter templates.
- **Multi-source input + offline single-file delivery + real-browser checks**: Works out of the box with local PDFs, arXiv, Open-Access DOIs, and Zotero 7–10. Everything—including offline KaTeX fonts—lives in one self-contained `.html` file, verified by static checks and real headless-browser inspection before delivery.

---

## How It Compares

Unlike tools focused on quick summaries, fixed course templates, or running a local web server, `paper-deep-reader` is built as an **offline interactive reading workbench that can replace the source PDF**:

| Dimension | Summary / Markdown Tools | Course-Template HTML Tools | Local Web / Bridge Viewers | **paper-deep-reader** |
| :--- | :---: | :---: | :---: | :--- |
| **Fidelity & Coverage** | Summaries or outline notes | Rewritten into fixed course blocks | Summary + local web app | **Covers every section, figure, table & appendix; source and aids clearly separated** |
| **Themes & Print** | Plain text / default style | Single or light/dark theme | App-dependent styling | **Warm Paper / Clean White / Dark themes + clean white-paper printing** |
| **Math & Symbols** | Prose list or static glossary | Static equation breakdown | Basic math rendering | **Hoverable math symbols + top-bar toggle + floating sheet + missing-symbol check** |
| **Original Figures** | Omitted or bare crops | Stylized redraws only | Basic image viewer | **High-DPI box-by-box guides + right-rail floating guide + Lightbox guide drawer** |
| **Highlights & Notes** | Needs external note app | Usually none | Needs local bridge daemon | **3-color highlights + wide-screen margin notes + one-click Markdown export** |
| **Demos & Walkthroughs** | None | Fixed quiz / timeline widgets | Light UI or Jupyter | **Equation-backed bespoke demos separated from collapsible worked examples** |
| **Delivery & Offline** | Plain text files | Often depends on font CDNs | Needs a running local server | **Offline KaTeX bundled by default; single `.html`, double-click ready** |
| **Verification** | None | None or text-only | None | **Page-by-page visual PDF check + static missing-item check + real-browser inspection** |

---

## Quick Start

### 1. Install the Skill

Works with **Claude Code**, **Codex**, **Cursor**, **Antigravity**, and any Agent Skills–compatible assistant:

```bash
# Option A: Install via skills CLI
npx skills add yangyannick/paper-deep-reader

# Option B: Clone directly into your local skills directory
git clone https://github.com/yangyannick/paper-deep-reader.git ~/.agents/skills/paper-deep-reader
```

> Configured for explicit invocation so it never hijacks casual paper questions. Trigger it by naming `paper-deep-reader` / `$paper-deep-reader` or requesting an interactive HTML deep-reading page.

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

- **Core**: `pymupdf`, `matplotlib`, `numpy`, `pillow` (for PDF rendering, figure cropping, and vector plots). `scripts/fetch_paper.py` uses Python's standard library only.
- **Optional QA tools**: Node.js (`node --check` for inline JS syntax verification) and Chrome / Chromium / Edge (auto-detected for real-browser interaction tests and full-page screenshot review).

---

## Supported Inputs

| Input Source | Extra Plugin | How It Works |
| :--- | :---: | :--- |
| **Local PDF** (`path/to/paper.pdf`) | None | Default offline entry; renders all pages at 150 DPI and inventories figures & tables. |
| **arXiv ID / URL** (`1706.03762`, etc.) | None | Built-in `scripts/fetch_paper.py` fetches Atom metadata and downloads the complete PDF. |
| **Open-Access DOI** (`10.1051/...`) | None | Fetches Crossref metadata and checks OpenAlex, Europe PMC, Semantic Scholar, and optional Unpaywall for legal OA PDFs. |
| **Paywalled DOI** (`10.1109/...`) | None | Saves bibliographic metadata and stops (`exit 2`) asking for a local PDF or Zotero item—never fabricates content or uses unauthorized sources. |
| **Zotero 7+ Local Library** | None | Compatible with Zotero 7 / 8 / 9 / 10 via `zotero://` URIs (including attachment links & group libraries), title queries, or item keys; bypasses system proxies and auto-detects custom ports, data folders, and linked-attachment base dirs. Also reuses `zotero-cli` / `zotero-mcp` if installed. |
| **Markdown / LaTeX Manuscript** | None | Reads standalone manuscripts or paper folders with figures (PNG / SVG) directly—no compiled PDF required—and can also flag missing symbols or text–figure discrepancies. |

---

## Usage Examples

### In an Agent Session

**1. One-Line Deep Read (arXiv Paper — Zero Configuration)**
```text
Use $paper-deep-reader on arXiv:1706.03762 in English.
```

**2. Open-Access DOI (With Custom Focus)**
```text
Use $paper-deep-reader on DOI 10.1051/0004-6361/201629565 (Dysco). Focus on unpacking the quantization/dithering error equations with an interactive parameter comparison demo.
```

**3. Cross-Discipline Paper (Economics / Social Science / Biomedicine / Experimental Science)**
```text
Use $paper-deep-reader on ./papers/policy-did-2024.pdf. Clarify the causal identification assumptions, translate the headline regression coefficients into concrete real-world magnitudes, and map external-validity boundaries.
```

**4. Zotero Local Library & Research Transfer**
```text
Use $paper-deep-reader to read "Attention Is All You Need" from my Zotero library, incorporate my existing Zotero notes, and evaluate how it transfers to long-horizon time-series modeling.
```

**5. Read a Markdown / LaTeX Manuscript (No PDF Required)**
```text
Use $paper-deep-reader on ./docs/paper (manuscript + figures) to generate an interactive HTML reader and flag any undefined symbols or text–figure discrepancies.
```

**6. Simplified Chinese Output**
```text
Use $paper-deep-reader on arXiv:1706.03762 and write the entire standalone interactive HTML monograph in Simplified Chinese.
```

### Standalone CLI Utilities

```bash
# 1. Fetch metadata & PDF (arXiv / OA DOI / Zotero 7+)
python scripts/fetch_paper.py --source 1706.03762 --out ./temp/demo
python scripts/fetch_paper.py --source 10.1051/0004-6361/201629565 --out ./temp/demo
python scripts/fetch_paper.py --zotero-query "Attention Is All You Need" --out ./temp/demo

# 2. Extract full text, page index, figure/table inventory & all-page 150 DPI PNGs
python scripts/extract_pdf.py --pdf ./temp/demo/paper.pdf --out ./temp/demo

# 3. Assemble standalone HTML (bundles offline KaTeX by default; pass --cdn-katex only for slim hosted web demos)
python scripts/assemble_html.py --title "Demo" --body ./temp/demo/body.html --out ./temp/demo/out.html \
  --frag WIDGET_1=./temp/demo/widget_1.html --svg SVG_PLOT1=./temp/demo/plot1.svg \
  --img IMG_FIG1=./temp/demo/crops/fig1.png --extra-js ./temp/demo/widget_1.js

# 4. Run static checks (KaTeX, duplicate IDs, bindings, figure/table & symbol coverage, JS syntax)
python scripts/qa_static.py examples/vaswani-2017-attention-en.html --inventory ./temp/demo/source_inventory.json

# 5. Capture 1440px browser screenshots & run interaction/layout checks
python scripts/qa_browser_shots.py --html examples/vaswani-2017-attention-en.html --out ./temp/demo/qa_shots
```

---

## Workflow & Repository Layout

The skill runs in four stages: **1. Page-by-page PDF verification & figure/table inventory** → **2. Faithful writing & reading-aid planning** → **3. Figure guides, vector plots, interactive demos & single-file assembly** → **4. Static missing-item checks + real-browser screenshot review**.

```text
paper-deep-reader/
├── SKILL.md                           # v2.5 main workflow (Source/Aid separation, obstacle diagnosis & QA)
├── agents/
│   └── openai.yaml                    # Explicit-invocation policy for Codex
├── assets/
│   ├── theme-morandi.css              # Warm Paper / Clean White / Dark themes, floating rail & clean print CSS
│   ├── widgets.js                     # Hover toggle, floating symbols & guides, highlights/notes, tables & Lightbox
│   ├── morandi-academic.mplstyle      # Harmonized Matplotlib academic style
│   └── katex/                         # Bundled compact offline WOFF2 KaTeX fonts & scripts (default)
├── references/
│   ├── academic-writing-guide.md      # Source/Aid writing rules, symbol accountability & collapsible walkthroughs
│   ├── diagram-and-layout-guide.md    # Figure reading guides, interactive demo standards & CSS quick-reference
│   └── plotting-guide.md              # Redraw vs. crop guidelines & chart self-check list
├── scripts/
│   ├── fetch_paper.py                 # Stdlib-only fetcher (arXiv / OA DOI / PDF URL / Zotero 7+)
│   ├── extract_pdf.py                 # PyMuPDF text extraction, 150 DPI page renderer & figure/table inventory
│   ├── assemble_html.py               # Single-file HTML bundler (fragments, inline SVG/images, offline KaTeX)
│   ├── qa_static.py                   # Static checks (KaTeX, IDs, bindings, figure/symbol coverage, JS syntax)
│   └── qa_browser_shots.py            # Headless browser 1440px slicer, interaction tests & layout checks
├── docs/images/                       # CN & EN README showcase screenshots & theme comparison banners
├── examples/
│   ├── vaswani-2017-attention-zh.html # Chinese offline standalone HTML demo (Attention Is All You Need, arXiv v7)
│   └── vaswani-2017-attention-en.html # English offline standalone HTML demo (Attention Is All You Need, arXiv v7)
├── requirements.txt
├── README.md                          # Simplified Chinese documentation (default)
├── README.en.md                       # English documentation
└── LICENSE                            # MIT
```

---

## FAQ

- **Why did a DOI return `PAYWALL_OR_NO_OA_PDF`?**  
  Subscription publishers do not expose full-text PDFs through public APIs. `fetch_paper.py` queries legal open-access sources only and stops rather than letting the model guess equations or tables from an abstract. Supply a local PDF or read via Zotero. Setting `UNPAYWALL_EMAIL=you@example.com` also enables Unpaywall lookups for repository/author-accepted versions.
- **How do I enable Zotero 7+ Local API?**  
  Open Zotero (7 / 8 / 9 / 10) → **Settings → Advanced** (General / Miscellaneous) → enable *"Allow other applications on this computer to communicate with Zotero"*. `fetch_paper.py` automatically bypasses system proxies and resolves custom ports, custom data folders, linked-attachment base directories, and `zotero://` URIs (override port via `ZOTERO_LOCAL_URL` or `--zotero-url` if needed).
- **Does the generated HTML work 100% offline?**  
  **Yes, by default.** All styles, interactive scripts, tables, vector charts, cropped figures, and compact KaTeX fonts are embedded directly inside the single `.html` file—just double-click in any browser with zero network or local server needed. Pass `--cdn-katex` to `scripts/assemble_html.py` only if you want smaller files for online web hosting.

---

## Credits & License

All templates, stylesheets, scripts, and guides in this repository are written from scratch under the [MIT License](LICENSE). Several ideas were inspired by open-source community work:
- Vector mechanism diagrams, linked highlighting, steppers, and selection-note workflows inspired by [`visual-explainer`](https://github.com/nicobailon/visual-explainer) (MIT).
- Concrete walkthroughs and evidence-boundary checks inspired by academic paper X-ray workflows.
- Visual-argument-first render–inspect–revise Matplotlib loops inspired by academic plotting workflows.
- Local library integration compatible with Zotero 7+ Local API and [`zotero-mcp`](https://github.com/54yyyu/zotero-mcp) (MIT).
