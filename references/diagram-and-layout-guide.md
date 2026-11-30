# Visual Design System, Figures & Interactive Contract (v2.5.0)

Single source of truth for **source figure presentation, `.diag-svg` craft, declarative `widgets.js` markup, Concept-First bespoke interactivity, and native Morandi CSS skin primitives** across Simplified Chinese and English (`<html lang>`).

## 1. Three-Theme Morandi Palette Contract (Warm Paper / Clean White / Midnight Slate)

Use CSS variables and `.diag-svg` helper classes inside custom diagrams and interactive widgets so they automatically adapt across **Warm Paper** (`#F7F5F0`, default), **Clean White** (`#FFFFFF`, `data-theme="white"`), and **Midnight Slate Dark** (`#1B2028`, `data-theme="dark"`) modes (never hardcode `#FFFFFF` / `#000000` backgrounds or inks inside custom SVGs):

| Role | Light Hex (Paper / White) | Dark Hex | CSS Var / `.diag-svg` Class |
|---|---|---|---|
| Page Ground | `#F7F5F0` / `#FFFFFF` | `#1B2028` | `var(--paper)` |
| Card / Node Surface | `#FBF9F5` / `#F7F8FA` | `#272F3B` | `.d-card` (`--surface-tint` / `--border-strong`) |
| Primary / Muted Ink | `#1C1917` / `#666059` | `#ECF1F7` / `#93A2B5` | `var(--ink)` / `.d-muted`, `.d-edge` |
| Scholarly Teal (Primary Focus / Active) | `#265867` (`#EEF5F7`) | `#7AB3C4` | `.d-teal` / `.d-edge-hot` |
| Muted Sage (Positive Effect / Verified) | `#246E5E` (`#EFF8F5`) | `#7FB5A5` | `.d-sage` |
| Muted Terracotta (Risk / Trade-off / Contrast) | `#B54B32` (`#FDF3F0`) | `#C98B7D` | `.d-terra` |
| Warm Ochre (Caution / Condition / Highlight) | `#925E2C` (`#FDF7EE`) | `#C5A77B` | `.d-ochre` |

*(Matplotlib SVGs and cropped raster images stay on light paper in light mode and receive a zero-reflow warm plate in dark mode via `theme-morandi.css`—never invert statistical charts.)*

---

## 2. Source Figure Forms, Numbering & `data-src` Coverage

Every body and core appendix figure must appear **visibly** (in body or inside `<details class="deep-dive">`)—never silently drop source figures. *(Escape valve for massive supplements with 15+ homogeneous supplementary plates: embed representative high-DPI crops and summarize the remaining numbered plates inside a folded `<details class="deep-dive">` tagged with their `data-src` IDs.)* Choose the presentation form strictly by **information nature**:

| Information Nature | Presentation Form | Title Format (ZH / EN) |
|---|---|---|
| **Data-reconstructable quantitative chart** (exact data available in tables/prose, and redrawing improves scale, legibility, or visual harmony) | Redraw in Morandi Matplotlib vector SVG (may split overly dense panels into `a`/`b`) | `原文图 N（重绘）· ...` / `Figure N (redrawn) · ...` |
| **Fidelity-dependent original figure** (any schematic, mechanism, structural diagram, experimental apparatus, pathway, map, micrograph, photograph, waveform, or dense un-tabulated curve where redrawing loses fidelity) | High-DPI crop (`220–300 DPI`) with `<img class="fig-img fig-zoomable">` (use `.fig-frame.is-compact` max `560px` for small simple illustrations; fold secondary/appendix galleries into `<details class="deep-dive">`). Default to pairing with a flow-ordered **`.fig-guide`** visual reading key whenever the image contains cross-language/unfamiliar labels, multi-part flow, or non-verbal visual encodings | `原文图 N · ...` / `Figure N · ...` |
| **Complementary source pair** | Combined multi-panel keeping each subfigure visible | Preserve every original subfigure number |
| **Added reading-aid visual** (custom explainer or derived chart revealing a non-obvious pattern) | Custom `.diag-svg` or Matplotlib SVG | `图解 A · ...` / `Explainer A · ...` |

- **Flow-ordered `.fig-guide` standard** (place beside portrait crops `H/W ≳ 1` via `.fig-split`, or directly below wide landscape crops inside `.fig-frame`; never summarize prose in unordered `.sm-grid` cards). Treat `.fig-guide` as a **visual reading key** anchored to the figure itself—never a 1–2 sentence high-level overview:
  1. **Follow visual flow**: Order entries along the diagram's natural reading path from start to finish without skipping boundary layers;
  2. **Anchor original labels**: Put the figure's literal label inside `<span class="fg-term">` (when the monograph language differs from the figure language, map `<span class="fg-term">Original Label</span> → <strong>Target-Language Term</strong>`; do not merge `<strong>` onto `.fg-term` with a vague section name);
  3. **Decode non-verbal visual encodings & callouts**: Explicitly explain meaning conveyed without prose labels—graphic symbols, line styles/directions/branches, color or shading legends, grouping/repetition markers, and what zoomed/highlighted comparison boxes actually show (name the concrete visual defect or contrast rather than telling the reader to inspect rows themselves)—using `<li class="fg-sym">` where helpful;
  4. **Complement `<figcaption>` cleanly**: When `.fig-guide` already walks through the figure, keep `<figcaption>` to a 1-line source provenance note (`原文图 N（第 X 页）。` / `Figure N (p. X).`); if a simple self-explanatory image omits `.fig-guide`, write a brief explanatory `<figcaption>` instead of leaving a bare page-number stub.

```html
<div class="fig-guide">
  <div class="fig-guide-head">Reading Guide</div>
  <ol class="fig-guide-list">
    <li><span class="fg-step">1</span><span class="fg-term">Original Label</span> → <strong>Target-Language Term</strong>: role and input/output along the visual flow.</li>
    <li class="fg-sym"><span class="fg-step">★</span><span class="fg-term">Color / Dashed Box / Icon</span>: meaning of non-verbal visual encoding or callout contrast.</li>
  </ol>
</div>
```
- **Mandatory `data-src`**: Tag `<figure>`, `.table-wrap`, or `<details class="deep-dive">` with `data-src="fig1"`, `data-src="tab2"`, or `data-src="fig3 fig4"` matching `source_inventory.json` IDs so `qa_static.py --inventory` verifies coverage.
- **Cropping pipeline**: `extract_pdf.py --crop PAGE:x0,y0,x1,y1:name.png` (`220–300 DPI`) → `assemble_html.py --img TOKEN=path`.

---

## 3. Custom Explainer Diagrams (`.diag-svg`)

Create a custom `.diag-svg` **only** when spatializing a relationship makes it substantially clearer than linear prose—whether evolution/process order, side-by-side structural contrast, hierarchy/dependency structure, or state transitions. Annotate nodes and edges with the domain's decisive constraints (dimensions, units, conditions, thresholds, or equation links). Use `data-set-view` only when contrasting views share identical coordinates/topology; draw a whole-paper panorama (`data-jump`) only for non-linear papers lacking an overview figure.

**Vector craft rules**: ≥32–44px gaps between stage boxes; anchor arrows at box edge midpoints; route return/feedback lines cleanly outside boxes; since KaTeX ignores `<svg>`, write subscripts/superscripts inside custom SVGs with `<tspan dy="3" font-size="78%">i</tspan>` / `<tspan dy="-4" font-size="75%">2</tspan>` (or compact ASCII such as `x_i`)—**never** raw Unicode super/subscripts (`U+2070–U+209F` like `xᵢ`, `10⁻³`) which clash with CJK fonts and trigger static QA warnings; match connector geometry strictly to real topology; apply `style="paint-order:stroke;stroke:var(--surface);stroke-width:4px;stroke-linejoin:round;"` behind labels that cross lines; write labels in the target language (keeping standard acronyms/symbols).

---

## 4. Declarative Interactive Toolkit (Zero Bespoke JS)

### 4.1 Flowchart Stepper (`.fig-steps`)
Opens on the **final state (`N / N`)**; Play replays `1 → N`. Stage cards carrying non-zero `data-step` inside `.fig-steps` SVGs automatically get hover preview (120ms debounce; updates `.step-vals`, `.steps-notes`, and preview badge without moving the slider or dimming `.step-vals`) and click-to-jump (or Enter/Space; multi-step cards like `0 5 6` cycle `5 ↔ 6`; does not open Lightbox or hijack `[data-jump]`), synced live inside the zoomed Lightbox. Use `class="step-only" data-step="k"` for transient badges; cap `data-flow` to ≤1 figure/page.

```html
<figure class="fig-frame fig-steps" id="fig-walk" data-lightbox-title="图解 A · 关键流程数值推演">
  <div class="fig-header">
    <div class="fig-title">图解 A · 关键流程数值推演</div>
    <div class="fig-actions"><button class="btn-zoom" type="button" data-zoom-btn>⤢ 放大</button></div>
  </div>
  <div class="fig-svg-wrap fig-zoomable">
    <svg class="diag-svg" viewBox="0 0 860 240" role="img" aria-label="关键流程步进推演图">
      <g class="svg-node" data-ref-node="s1" data-step="0 1">
        <rect class="d-teal" x="24" y="44" width="180" height="72" rx="10" stroke-width="1.6"/>
        <text x="114" y="76" text-anchor="middle" font-size="14" font-weight="700">步骤 1 · 输入变换</text>
        <text class="d-muted" x="114" y="98" text-anchor="middle" font-size="11.5">式 (1): u = f(x)</text>
      </g>
      <path class="d-edge-hot" pathLength="1" data-step="2" data-flow="teal" data-every="1300" d="M204 80 H292"/>
      <g class="step-vals" font-family="monospace" font-size="12">
        <text data-step="1" x="114" y="146" text-anchor="middle">输入 x = 2.0 → u = 1.41</text>
        <text data-step="2" x="114" y="146" text-anchor="middle">输出 y = 0.82（收敛）</text>
      </g>
      <g class="flow-dots" aria-hidden="true"></g>
    </svg>
  </div>
  <ol class="steps-notes">
    <li><strong>输入变换：</strong>将原始输入按式 (1) 映射至中间量 u = 1.41。</li>
    <li><strong>状态更新：</strong>经核心算子收敛得到输出 y = 0.82。</li>
  </ol>
</figure>
```

### 4.2 View Toggle (`data-set-view`), Linking (`data-ref`), Symbols (`data-sym-table`) & Tables (`data-interactive`)
- **`data-set-view`**: Put `data-view="after"` on `<figure>`, `.view-switch` buttons with `data-set-view="before"|"after"`, and matching `[data-view-panel="before"|"after"]` SVG `<g>` or wrapper `<div>`s. Never put inline `style="display:none"` or `hidden` on `[data-view-panel]`.
- **`data-ref` / `data-ref-node`**: Pair prose `<span class="ref-term" data-ref="k">` with SVG `data-ref-node="k"`. Prose hover highlights SVG only (never triggers stepper preview).
- **`<table data-sym-table>` (Complete Collapsed Entry Drawer)**: Always wrap the Entry symbol table inside a **collapsed `<details class="deep-dive">`** drawer (`<details class="deep-dive"><summary>全文符号速查表 <span class="pill">Σ</span></summary><div class="deep-dive-body"><div class="table-wrap"><table data-sym-table>...</table></div></div></details>`), with columns `[Symbol, Value/Domain, Meaning]` (optional `tr[data-sym-def="..."]`). Write Symbol cells in **KaTeX `$...$`** matching the exact LaTeX used in equations (never raw HTML `<sub>` substitutes), covering every recurring or cross-section equation symbol; when a source overloads a single bare letter across sections, list all meanings in that row so hover cards never mislabel another section. Keeping it collapsed avoids flooding the opening screen while `widgets.js` auto-binds toggleable hover quick-cards onto rendered KaTeX (`$$...$$` and `$...$`) plus the rail-aligned / left-dockable `Σ 符号` sheet.
- **`<table data-interactive>`**: Inside `.table-wrap[data-src="tab1"][data-table-title="原文表 1 · ..."]`. Auto-adds search, row count, CSV copy, and sort (pins `.row-total`; skips merged headers or `<5` rows). Add `th[data-better="high"|"low"]` **only** on comparable common-scale metrics. Across all non-symbol academic tables, `widgets.js` automatically keeps the first column left-aligned and centers numeric or compact-value columns (both `<th>` and `<td>` synced, while long-prose columns stay left-aligned; override any cell/column with `.col-l` / `.col-c` or `table[data-align="manual"]`).
- **Drawers, Asides & Jumps**: `<details class="deep-dive"><summary>标题 <span class="pill">附录</span></summary><div class="deep-dive-body">...</div></details>`; `<div class="aside-note"><span class="aside-tag">直觉</span>...</div>`; `<a class="xref" href="#eq-1">式 (1)</a>`; `data-jump="#sec-02"`.

---

## 5. Bespoke Interactive Components (Concept-First, Strictly Gated)

### Three Hard Gates (All Three Must Pass — Otherwise Use Static Visuals or a Collapsible Walkthrough)
1. **Grounded & Verifiable (Never Fabricate)**: Every interactive response and visual state change must execute a **verifiable rule, concept mechanism, equation, algorithm, structural constraint, or data relationship actually supported by the paper**—never invent ungrounded proxy behavior merely to make a claim clickable.
2. **Irreplaceable Interactive Gain**: Direct manipulation must let the reader observe, test, or verify something about the paper's mechanism that static prose, a static figure, or a linear walkthrough cannot cleanly convey on its own—never build an interactive module that merely restates prose, wraps static table/body results, or duplicates an adjacent static visual.
3. **Demand-Driven, Distinct & Self-Contained (Zero Quota, Zero Artificial Cap, Zero Implicit Context)**: Let the paper's genuine comprehension barriers and reader needs dictate how many interactive modules exist (never build to hit an imagined quota, and never cap arbitrarily when a dense paper genuinely warrants more). Each module unlocks a **distinct** dynamic barrier (merge tightly coupled facets of one dynamic mechanism; keep static linear walkthroughs decoupled inside their own collapsible `<details class="deep-dive">` drawer rather than bloating an interactive canvas with opaque step-by-step bookkeeping). Every state—and every state transition triggered by a control—must make sense *cold* to a first-time reader without unstated assumptions carried only in the author's head.

### Four Craft & Integrity Standards
1. **Form Follows Concept (Zero Fixed Shell Mold)**: Let the concept's own native structure dictate controls, manipulable objects, canvas aspect ratio, and visual hierarchy (clickable diagram/graph/matrix, linked multi-view canvas, continuous parameter workbench, or hybrid HTML+SVG); answer a concrete body question cleanly without verbose "how to use this widget" paragraphs, and keep interactive controls unmistakable (real buttons, sliders, clickable nodes/cells—never static-looking badges).
2. **Zero Dead Controls**: Initialize at the paper's actual setup and produce clear visual feedback on every action (when demonstrating an invariance or robustness property, include a reference baseline or contrasting condition so stability itself becomes visually clear).
3. **JS-Computed Dynamic Values**: Compute all formula-derived numbers inside `widget_N.js` on load rather than hardcoding calculated figures in HTML, preventing drift between markup and live math (keep structural labels readable in HTML).
4. **Honest Scope Footnote**: Use exact paper equations, models, or measured data whenever available; when part of a visual uses an illustrative example alongside a real rule/model, state that cleanly in a single `.lab-caption` line at the bottom of `.lab-box`—never conflate illustrative values with measured paper results.

### Zero-Mold Morandi Skin Primitives *(Optional Lego Palette — Use Only What the Concept Needs)*
The **only** shared outer wrapper is `<div class="lab-box" id="lab-wN">` with `.lab-head` (`.lab-title`, optional `.pill`) and optional `.lab-caption`. **Everything inside is completely free-form**—pick only the optional built-in `theme-morandi.css` skin classes that actually fit the concept. Place essential live readouts directly inside the visual canvas (axis tags, node annotations, hover callouts, or a compact inline status line beside controls) rather than stacking separate multi-line KPI card grids beneath the canvas:

| Optional Primitive | Exact Native Classes | When to Use |
|---|---|---|
| Mode / branch / case toggles | `.lab-toolbar`, `.lab-seg`, `.lab-btn` (`.is-active`) | Only when switching discrete regimes, views, or modes |
| Continuous controls | `.lab-sliders`, `.lab-slider-item` | Only when sweeping continuous/ordered parameters |
| Vector canvas(es) | `.lab-svg-wrap` *(any count, height, or layout)* | Interactive diagrams, plots, linked or stacked canvases |
| Custom concept-native UI | Semantic HTML + minimal scoped `widget_N.css` | Clickable nodes/matrices/tables, multi-layer panels, compact inline status strips, custom interaction surfaces; reuse Morandi CSS variables for automatic Light/White/Dark adaptation |

### Modular Main-Thread Authoring (Default) & Opt-In Subagent Fallback
1. **Main-thread modular authoring (default)**: Leave `@@WIDGET_N@@` placeholders in `body.html` and keep widget JS out of `body.html`'s write turn. Author each heavy interactive widget in its own files (`<workdir>/widget_N.html`, `widget_N.js`, optional minimal `widget_N.css`) in a dedicated turn (tiny lightweight widgets may share a turn), stitching via `assemble_html.py --frag WIDGET_N=... --extra-js ... [--extra-css ...]`.
2. **Self-contained code & temp-script verification**: Wrap `widget_N.js` in a self-invoking IIFE (zero global pollution, handles both `loading` and already-ready DOM), use zero external JS libraries, dark-mode safe CSS variables (`var(--teal)`, `var(--ochre)`, `var(--sage)`, `var(--terra)`, `var(--surface)`, `var(--surface-tint)`, `var(--ink)`, `var(--muted)`, `var(--border)`—never hardcoded `#fff`/`#000` fills or surfaces), SVG `<tspan>` instead of raw Unicode `U+2070–U+209F` super/subscripts, and zero overlapping SVG text (when labels move or cluster dynamically across interactive states, adaptively merge or thin labels by runtime pixel spacing rather than hardcoding fixed offsets for the default state alone). Run numerical ground-truth or syntax checks via short temporary script files (`<workdir>/check_wN.py` / `.mjs`) instead of multi-line inline shell quoting. Stage 4 `qa_browser_shots.py` automatically runs a scoped `.lab-box` smoke test, SVG geometry + HTML DOM integrity checks across clicked states, and emits `lab_states.png` for non-default discrete modes in headless Chrome.
3. **Opt-in subagent fallback only**: Dispatch standalone `.lab-box` widgets to parallel `inherit` subagents *only* on tight-context hosts (~200k on long papers) or when the user explicitly requests parallel speedup (never for static SVGs or `.fig-steps`). Pass all verified formulas, exact cases, target language, unique ID prefix, optional `.lab-*` skin classes, and output paths in the brief—subagents must never re-read the source PDF.

---

## 6. Canonical Shell, Native Classes & Built-In `widgets.js` Features

```html
<div id="scroll-progress" aria-hidden="true"></div>
<header class="masthead">
  <div class="masthead-inner">
    <div class="masthead-title"><span class="masthead-dot"></span><span>短标题</span></div>
    <div class="masthead-meta"><span class="pill pill-teal">Venue Year</span></div>
  </div>
</header>
<div class="page-shell">
  <aside class="sidebar" aria-label="文章导航">
    <nav class="toc-card">
      <div class="toc-heading">目录</div>
      <ul class="toc-list" id="toc-list">
        <li><a href="#sec-exec">核心摘要</a></li>
        <li><a href="#sec-01">01 · 引言</a></li>
      </ul>
    </nav>
  </aside>
  <main class="article-main">...</main>
</div>
```

### Morandi Native Class Quick-Reference *(use directly—no need to read `theme-morandi.css`)*

| Component | Class Structure (`assets/theme-morandi.css`) |
|---|---|
| **Hero & Highlights** | `<section class="hero-card">` → `.hero-accent-bar` + `.hero-body` (`.hero-kicker`, `h1`, `.hero-subtitle`, `.meta-ribbon` → `.meta-item` `span`/`strong`) + optional **sibling** `.kpi-grid` *(full-bleed 0–4 elastic cols outside `.hero-body`, omit when forced)* → `.kpi-cell` (`.kpi-num` + `.kpi-teal`/`.kpi-sage`/`.kpi-ochre`/`.kpi-terra`, `.kpi-label`, `.kpi-sub`) |
| **Structured Abstract** | `.exec-summary` → `.exec-summary-title` + `<p>` + `<ul><li>` |
| **Headings** | `<section id="sec-01">` → `<h2><span class="sec-idx">01</span> Title <span class="src-sec">§2</span></h2>`; `<h3>Sub <span class="src-sec">§2.1</span></h3>` |
| **Equation / Aside / Walkthrough** | `.eq-box[id]` → `.eq-label` + `$$...$$` + `.eq-note` *(unpack any undefined domain symbols)*; Mentor aside: `.aside-note` → `<span class="aside-tag">...</span>` + concise prose/short `<ul>`/display `$$...$$`; Collapsible walkthrough or drawer: `<details class="deep-dive"><summary>Title <span class="pill">...</span></summary><div class="deep-dive-body">...</div></details>` |
| **Figure Frame** | `<figure class="fig-frame [is-compact] [fig-steps]" id="fig-1" data-src="fig1" data-lightbox-title="...">` → `.fig-header` (`.fig-title`, `.fig-actions` → `button.btn-zoom[data-zoom-btn]`) + `.fig-svg-wrap.fig-zoomable` (or `img.fig-img.fig-zoomable`) + optional `figcaption.fig-caption` |
| **Figure Reading Guide** | Portrait original: `.fig-split` → `.fig-svg-wrap` (left) + `.fig-guide` (right); Landscape original: `.fig-guide` directly below `.fig-svg-wrap`. Inside `.fig-guide`: `.fig-guide-head` + `ol.fig-guide-list` → `li[.fg-sym]` (`span.fg-step` + `span.fg-term` + `strong` + concise explanation) |
| **Table / Symbol Drawer** | `.table-wrap[id][data-src][data-table-title]` → `table[data-interactive][.compact-table]` (`.num`, `.col-c`/`.col-l`, `tr.row-total`, `.delta-pos`/`.delta-neg`/`.delta-neu`, `th[data-better]`); Entry symbol table: collapsed `<details class="deep-dive">` → `.deep-dive-body` → `.table-wrap` → `table[data-sym-table]` |
| **Interactive Module** | Outer shell `.lab-box[id]` → `.lab-head` (`.lab-title`, optional `.pill`) + optional `.lab-cue` + **free-form concept-native interior** *(optional skin primitives: `.lab-toolbar`/`.lab-seg`/`.lab-btn`, `.lab-sliders`/`.lab-slider-item`, `.lab-svg-wrap`, or custom HTML + `widget_N.css`)* + optional `.lab-caption` |
| **Cases / Limits / Sources** | `.sm-grid` *(2–3 col)* or `.sm-grid.is-vertical` → `.sm-card`; `.audit-grid` → `.audit-card` (`.sev-high`/`.sev-mid`/`.sev-scope`/`.sev-sys`, `.audit-title`, `<p>`); optional `.transfer-grid` → `.transfer-card`; `.sources-box` (`<h3>` + `<ul>` + optional `<p class="errata-note">`); `.pill` + `.pill-teal`/`.pill-sage`/`.pill-ochre`/`.pill-terra` |

**Built-in automatically via `widgets.js` (v2.5.0)**: Zero-reflow instant 3-theme switch (Warm Paper / Clean White / Midnight Slate), root-synced `A−`/`A+`, Masthead symbol-hover popup toggle (default ON, cleanly hides dotted underlines & popups when OFF), academic table auto-alignment (first column left, numeric/compact columns centered with synced headers), collapsible sidebar (`☰`, auto-reclaiming right margin notes on `1025–1239px`), symmetric fluid 3-col layout (`>=1240px`), right-gutter full-width `Σ` symbol sheet (auto left-dock on `<1240px`, with dock/pop-out toggle), right-gutter / draggable floating figure reading guide (`📌 说明` / `📌 Guide` on every `.fig-frame` with `.fig-guide`, plus Lightbox side-drawer), persistent left-sidebar `Notes` index when ≥1 note, language-aware truncated quote headers on all note cards, filtered `Notes` modal + Markdown export, level uniform prose+KaTeX 3-color highlighter, 120fps pan/zoom Lightbox preserving `.fig-steps`, `data-set-view`, and `.fig-guide`, and clean `@media print` (safe from any active theme).
