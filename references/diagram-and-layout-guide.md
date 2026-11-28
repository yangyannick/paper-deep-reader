# Visual Design System, Figures & Interactive Contract (v2.1.0)

Single source of truth for **source figure presentation, `.diag-svg` craft, declarative `widgets.js` markup, bespoke interactive UX & subagent interface contract, and native CSS classes** across Simplified Chinese and English (`<html lang>`).

## 1. Warm Paper Morandi & Midnight Slate Palette Contract

Use CSS variables and `.diag-svg` helper classes inside custom diagrams and interactive widgets so they automatically adapt between Warm Paper Light and Midnight Slate Dark modes (never hardcode `#FFFFFF` / `#000000` backgrounds or inks inside custom SVGs):

| Role | Light Hex | Dark Hex | CSS Var / `.diag-svg` Class |
|---|---|---|---|
| Page Ground | `#F7F5F0` | `#1B2028` | `var(--paper)` |
| Card / Node Surface | `#FBF9F5` | `#272F3B` | `.d-card` (`--surface-tint` / `--border-strong`) |
| Primary / Muted Ink | `#1C1917` / `#6B655E` | `#ECF1F7` / `#8E9DB0` | `var(--ink)` / `.d-muted`, `.d-edge` |
| Scholarly Teal (Primary Focus / Active) | `#265867` (`#EEF5F7`) | `#7AB3C4` | `.d-teal` / `.d-edge-hot` |
| Muted Sage (Positive Effect / Verified) | `#2A7A68` (`#EFF8F5`) | `#7FB5A5` | `.d-sage` |
| Muted Terracotta (Risk / Trade-off / Contrast) | `#C85A3F` (`#FDF3F0`) | `#C98B7D` | `.d-terra` |
| Warm Ochre (Caution / Condition / Highlight) | `#A66E38` (`#FDF7EE`) | `#C5A77B` | `.d-ochre` |

*(Matplotlib SVGs and cropped raster images stay on light paper in light mode and receive a zero-reflow warm plate in dark mode via `theme-morandi.css`—never invert statistical charts.)*

---

## 2. Source Figure Forms, Numbering & `data-src` Coverage

Every source figure must appear **visibly** (in body or inside `<details class="deep-dive">`)—there is **no "omit" option**. Choose the presentation form strictly by **information nature**:

| Information Nature | Presentation Form | Title Format (ZH / EN) |
|---|---|---|
| **Data-reconstructable quantitative chart** (exact data available in tables/prose, and redrawing improves scale, legibility, or visual harmony) | Redraw in Morandi Matplotlib vector SVG (may split overly dense panels into `a`/`b`) | `原文图 N（重绘）· ...` / `Figure N (redrawn) · ...` |
| **Fidelity-dependent original figure** (any schematic, mechanism, structural diagram, experimental apparatus, pathway, map, micrograph, photograph, waveform, or dense un-tabulated curve where redrawing loses fidelity) | High-DPI crop (`220–300 DPI`) with `<img class="fig-img fig-zoomable">` (use `.fig-frame.is-compact` max `560px` for small simple illustrations; fold secondary/appendix galleries into `<details class="deep-dive">`). Add a flow-ordered **`.fig-guide`** whenever the image contains unfamiliar labels, multi-layer structure, or non-verbal visual encodings | `原文图 N · ...` / `Figure N · ...` |
| **Complementary source pair** | Combined multi-panel keeping each subfigure visible | Preserve every original subfigure number |
| **Added reading-aid visual** (custom explainer or derived chart revealing a non-obvious pattern) | Custom `.diag-svg` or Matplotlib SVG | `图解 A · ...` / `Explainer A · ...` |

- **Flow-ordered `.fig-guide` standard** (place beside portrait crops `H/W ≳ 1` via `.fig-split`, or directly below wide landscape crops inside `.fig-frame`; never summarize prose in unordered `.sm-grid` cards):
  1. **Follow visual flow**: Order entries along the diagram's natural reading path from start to finish without skipping boundary layers;
  2. **Anchor original labels**: When the monograph language differs from the figure language, map `<span class="fg-term">Original Label</span> → <strong>Target-Language Term</strong>` so readers can trace every box directly;
  3. **Decode non-verbal visual encodings**: Explicitly explain any meaning conveyed without prose labels—graphic symbols, line styles/directions/branches, color or shading regions, grouping/repetition markers, or spatial hierarchy—using `<li class="fg-sym">` where helpful.
  4. **No caption duplication**: When `.fig-guide` already walks through the figure, keep `<figcaption>` to a 1-line source provenance note (`原文图 N（第 X 页）。`).
- **Mandatory `data-src`**: Tag `<figure>`, `.table-wrap`, or `<details class="deep-dive">` with `data-src="fig1"`, `data-src="tab2"`, or `data-src="fig3 fig4"` matching `source_inventory.json` IDs so `qa_static.py --inventory` verifies coverage.
- **Cropping pipeline**: `extract_pdf.py --crop PAGE:x0,y0,x1,y1:name.png` (`220–300 DPI`) → `assemble_html.py --img TOKEN=path`.

---

## 3. Custom Explainer Diagrams (`.diag-svg`)

Create a custom `.diag-svg` **only** when spatializing a relationship makes it substantially clearer than linear prose—whether evolution/process order, side-by-side structural contrast, hierarchy/dependency structure, or state transitions. Annotate nodes and edges with the domain's decisive constraints (dimensions, units, conditions, thresholds, or equation links). Use `data-set-view` only when contrasting views share identical coordinates/topology; draw a whole-paper panorama (`data-jump`) only for non-linear papers lacking an overview figure.

**Vector craft rules**: ≥32–44px gaps between stage boxes; anchor arrows at box edge midpoints; route return/feedback lines cleanly outside boxes; use Unicode subscripts/superscripts (`xₜ`, `x̂`) since KaTeX ignores `<svg>`; match connector geometry strictly to real topology; apply `style="paint-order:stroke;stroke:var(--surface);stroke-width:4px;stroke-linejoin:round;"` behind labels that cross lines; write labels in the target language (keeping standard acronyms/symbols).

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
- **`<table data-sym-table>`**: Columns `[Symbol, Value/Domain, Meaning]` (optional `tr[data-sym-def="x, x_i"]`). Auto-binds hover quick-cards onto rendered KaTeX (`$$...$$` and `$...$`) plus the rail-aligned / left-dockable `Σ 符号` sheet.
- **`<table data-interactive>`**: Inside `.table-wrap[data-src="tab1"][data-table-title="原文表 1 · ..."]`. Auto-adds search, row count, CSV copy, and sort (pins `.row-total`; skips merged headers or `<5` rows). Add `th[data-better="high"|"low"]` **only** on comparable common-scale metrics.
- **Drawers, Asides & Jumps**: `<details class="deep-dive"><summary>标题 <span class="pill">附录</span></summary><div class="deep-dive-body">...</div></details>`; `<div class="aside-note"><span class="aside-tag">直觉</span>...</div>`; `<a class="xref" href="#eq-1">式 (1)</a>`; `data-jump="#sec-02"`.

---

## 5. Bespoke Interactive Components & Modular Authoring Contract

### Trigger Principle (Best-Fit Aid, Zero Count Quota)
Prioritize diagnosing the paper's **core proposed mechanism/structure**, counter-intuitive design choices, and multi-step bottlenecks—not just equations with obvious scalar parameters. For each obstacle, choose the **best-fit aid** (concrete walkthrough, `.fig-steps` diagram, or interactive widget). Build a bespoke interactive component whenever **letting the reader take one action—changing a condition, advancing a process, switching a perspective, or selecting a local element—builds intuition that static visuals and prose cannot**. Do **not** skip an interactive explorer solely because the paper includes a static block diagram: when a core mechanism relies on parallel branches, dimensional or structural splitting, or multi-path state routing, letting the reader toggle branches or inspect the split directly often yields more insight than plotting a secondary scaling curve. Never cap widget counts by number (0, 1, 3, or more are all valid), and never force interactivity onto routine tables or proofs where static exposition is clearer.

### Four UX & Integrity Laws
1. **Self-Explanatory & Grounded**: Answers a concrete body question cleanly without verbose "how to use this widget" paragraphs; keeps controls unmistakable (real segmented buttons, sliders, clickable nodes—never static-looking badges).
2. **Zero Dead Controls**: Initializes at the paper's actual setup **and** visibly updates on every control interaction. If a quantity remains invariant under the paper's default setting, render the contrasting condition side-by-side so the invariance itself becomes immediately visible.
3. **JS-Computed Initial Values**: Put only structural markup and neutral placeholders (`—`) in `widget_N.html`; compute and populate every initial metric and SVG readout inside `widget_N.js` on load so static HTML fallback numbers can never drift from live calculation.
4. **Honest Scope Footnote**: Use exact paper equations, models, or measured data whenever available; when part of a visual uses an illustrative example to demonstrate a mechanism, state that cleanly in a single `.lab-caption` line at the bottom of `.lab-box`—never conflate illustrative values with measured paper results.

### Canonical `.lab-box` HTML Skeleton *(use exact native classes—do not invent `.lab-k`/`.lab-v`)*
`assets/theme-morandi.css` natively provides `.lab-box`, `.lab-head`, `.lab-title`, `.lab-cue`, `.lab-toolbar`, `.lab-seg`, `.lab-btn`, `.lab-sliders`, `.lab-slider-item`, `.lab-svg-wrap`, `.lab-readout` *(auto-balanced `2×2` when 4 cards, `1 col` on `<560px`)*, `.lab-metric`, `.lab-m-k`, `.lab-m-v` (`.lab-v-teal`/`.lab-v-terra`/`.lab-v-sage`/`.lab-v-ochre`), `.lab-m-sub`, and `.lab-caption`:

```html
<div class="lab-box" id="lab-w1">
  <div class="lab-head"><span class="lab-title">Interactive Lab · Short Question</span><span class="pill pill-teal">§3.2</span></div>
  <div class="lab-cue">One-line cue naming the core trade-off being explored.</div>
  <div class="lab-toolbar"><div class="lab-seg"><button type="button" class="lab-btn is-active" data-mode="a">Mode A</button><button type="button" class="lab-btn" data-mode="b">Mode B</button></div></div>
  <div class="lab-sliders"><label class="lab-slider-item"><span>Param <strong id="lab-w1-pv">—</strong></span><input type="range" id="lab-w1-p" min="1" max="10" value="4"></label></div>
  <div class="lab-svg-wrap"><svg id="lab-w1-svg" viewBox="0 0 720 260" role="img" aria-label="..."></svg></div>
  <div class="lab-readout">
    <div class="lab-metric"><span class="lab-m-k">Metric 1</span><span class="lab-m-v lab-v-teal" id="lab-w1-m1">—</span><span class="lab-m-sub" id="lab-w1-s1">—</span></div>
    <div class="lab-metric"><span class="lab-m-k">Metric 2</span><span class="lab-m-v lab-v-terra" id="lab-w1-m2">—</span><span class="lab-m-sub" id="lab-w1-s2">—</span></div>
  </div>
  <div class="lab-caption">Computed from Eq. (1); illustrative inputs where noted.</div>
</div>
```

### Modular Main-Thread Authoring (Default) & Opt-In Subagent Fallback
1. **Main-thread modular turns (default)**: Leave `@@WIDGET_N@@` placeholders in `body.html`, then author **each interactive widget in its own files (`<workdir>/widget_N.html`, `widget_N.js`, optional minimal `widget_N.css`) in a dedicated turn** (never crammed into the same write turn as `body.html`), and stitch via `assemble_html.py --frag WIDGET_N=... --extra-js ... [--extra-css ...]`.
2. **Self-contained code & temp-script verification**: Wrap `widget_N.js` in a self-invoking IIFE (zero global pollution, handles both `loading` and already-ready DOM), use zero external JS libraries, dark-mode safe CSS tokens (`var(--teal)`, `var(--ochre)`, `var(--sage)`, `var(--terra)`, `var(--surface)`, `var(--surface-tint)`, `var(--ink)`, `var(--muted)`, `var(--border)`), and zero overlapping SVG text. When verifying ground-truth ranges before coding or JS syntax/math after coding, write a short temporary script file (`<workdir>/check_wN.py` / `.mjs`) instead of fragile multi-line inline shell quoting. Stage 4 `qa_browser_shots.py` automatically runs a scoped `.lab-box` click/slider smoke test in headless Chrome.
3. **Opt-in subagent fallback only**: Dispatch standalone `.lab-box` widgets to parallel `inherit` subagents *only* on tight-context hosts (~200k on long papers) or when the user explicitly requests parallel speedup (never for static SVGs or `.fig-steps`). Pass all verified formulas, exact cases, target language, unique ID prefix, canonical `.lab-*` classes, and output paths in the brief—subagents must never re-read the source PDF.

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
| **Hero & Highlights** | `<section class="hero-card">` → `.hero-accent-bar` + `.hero-body` (`.hero-kicker`, `h1`, `.hero-subtitle`, `.meta-ribbon` → `.meta-item` `span`/`strong`) + **sibling** `.kpi-grid` *(full-bleed 2–4 elastic cols outside `.hero-body`)* → `.kpi-cell` (`.kpi-num` + `.kpi-teal`/`.kpi-sage`/`.kpi-ochre`/`.kpi-terra`, `.kpi-label`, `.kpi-sub`) |
| **Structured Abstract** | `.exec-summary` → `.exec-summary-title` + `<p>` + `<ul><li>` |
| **Headings** | `<section id="sec-01">` → `<h2><span class="sec-idx">01</span> Title <span class="src-sec">§2</span></h2>`; `<h3>Sub <span class="src-sec">§2.1</span></h3>` |
| **Equation / Mentor Aside** | `.eq-box[id]` → `.eq-label` + `$$...$$` + optional `.eq-note`; Mentor aside: `.aside-note` → `<span class="aside-tag">...</span>` + concise prose or short `<ul>` |
| **Figure Frame** | `<figure class="fig-frame [is-compact] [fig-steps]" id="fig-1" data-src="fig1" data-lightbox-title="...">` → `.fig-header` (`.fig-title`, `.fig-actions` → `button.btn-zoom[data-zoom-btn]`) + `.fig-svg-wrap.fig-zoomable` (or `img.fig-img.fig-zoomable`) + optional `figcaption.fig-caption` |
| **Figure Reading Guide** | Portrait original: `.fig-split` → `.fig-svg-wrap` (left) + `.fig-guide` (right); Landscape original: `.fig-guide` directly below `.fig-svg-wrap`. Inside `.fig-guide`: `.fig-guide-head` + `ol.fig-guide-list` → `li[.fg-sym]` (`span.fg-step` + `span.fg-term` + `strong` + concise explanation) |
| **Table Frame** | `.table-wrap[id][data-src][data-table-title]` → `table[data-interactive\|data-sym-table][.compact-table]` (`.num`, `tr.row-total`, `.delta-pos`/`.delta-neg`/`.delta-neu`, `th[data-better]`) |
| **Interactive Lab** | `.lab-box[id]` → `.lab-head` (`.lab-title`, `.pill`) + optional `.lab-cue` + `.lab-toolbar` (`.lab-seg`, `.lab-btn`) + `.lab-sliders` (`.lab-slider-item`) + `.lab-svg-wrap` + `.lab-readout` (`.lab-metric` → `.lab-m-k`, `.lab-m-v`, `.lab-m-sub`) + optional `.lab-caption` |
| **Cases / Limits / Sources** | `.sm-grid` *(2–3 col)* or `.sm-grid.is-vertical` → `.sm-card`; `.audit-grid` → `.audit-card` (`.sev-high`/`.sev-mid`/`.sev-scope`/`.sev-sys`, `.audit-title`, `<p>`); optional `.transfer-grid` → `.transfer-card`; `.sources-box` (`<h3>` + `<ul>` + optional `<p class="errata-note">`); `.pill` + `.pill-teal`/`.pill-sage`/`.pill-ochre`/`.pill-terra` |

**Built-in automatically via `widgets.js` (v2.1.0)**: Zero-reflow instant Light/Dark toggle, `A−`/`A+`, collapsible sidebar (`☰`, auto-reclaiming right margin notes on `1025–1239px`), symmetric fluid 3-col layout (`>=1240px`), right-gutter full-width `Σ` symbol sheet (auto left-dock on `<1240px`, with dock/pop-out toggle), persistent left-sidebar `Notes` index when ≥1 note, language-aware truncated quote headers on all note cards, filtered `Notes` modal + Markdown export, KaTeX-safe 3-color highlighter, 120fps pan/zoom Lightbox preserving `.fig-steps` & `data-set-view`, and clean `@media print`.
