# Academic Writing & Content Architecture Guide (v2.5.0)

Single source of truth for **content architecture, Source vs. Mentor layer separation, difficulty-weighted pacing, anti-repetition, and cross-language academic prose** in `paper-deep-reader`.

## 1. North-Star Principle: Two Distinct Layers

Every page must **(1) fully replace reading the source PDF** and **(2) be genuinely clearer and lower-friction to understand than the original paper**. Keep two visually distinct layers throughout:

- **Source Layer (white/paper ground — replaceability)**: Faithful, plain, concise account of what the authors actually did, derived, measured, and claimed. Every section, core definition/theorem, numbered equation, figure, table, appendix, and substantive footnote is accounted for with traceable original numbering. Fold secondary bulk (long proofs, 30+ row raw tables, appendix galleries) into `<details class="deep-dive">`—folded is kept, never dropped.
- **Mentor & Reading-Aid Layer (warm-ochre `.aside-note` + `.aside-tag`, walkthroughs, visuals, interactive widgets — clarity)**: Explains *why* a design/step exists, flags what matters vs. what can be skimmed quickly, and builds intuition where static text creates friction. Never blur mentor opinions into the Source Layer, and never repeat what the Source Layer already makes obvious.

### Three-Part Page Flow (No Fixed Boilerplate)
1. **Entry**: Optional Hero Highlights (`.kpi-grid`, 0–4 picks when warranted, direct child of `.hero-card`) → Structured Core Abstract (`.exec-summary`) → **Collapsed** Symbol Table drawer (`<details class="deep-dive">` wrapping `<table data-sym-table>`, when notation warrants; never dump a long unfolded symbol table onto the opening screen). Add a Whole-Paper Panorama **only** when the paper's structure is genuinely non-linear.
2. **Body**: Follows the paper's own logical spine, weighting length and visual aids strictly by **comprehension difficulty**, not original page count.
3. **Closing**: Author conclusion (concise, no repetition) → Evidence-grounded Limitations & Scope Boundaries → Optional Extensions/Implications (only when warranted or requested) → `.sources-box`.

### Internal Pre-Draft `reading_plan.md` (Compact Tables & Keywords Only — Never in HTML)
Write `<workdir>/reading_plan.md` once right after page inspection and upfront numeric grounding. Keep it **compact** (tables and crisp keywords—never pre-draft prose paragraphs or abstract text), while preserving full source coverage and terminology consistency:

```markdown
# Reading Plan (Internal)
- Edition: <journal / preprint version, page count, Appendix/Supplement scope>
- Key Claims Lock (headline claims entering Hero, Abstract, or Conclusion; count follows the paper):
  | Claim | Essential Scope & Conditions | Source |
  | <claim or value> | <task/domain, comparator, premise, or exception that changes meaning/strength> | <§ / Tab. / Thm. / p.> |
- Glossary Lock: <Term -> Fixed Translation>; Keep Original: <standard names, metrics, operators>
- Section Weighting: Core Obstacles (<§...>) | Standard (<§...>) | Routine/Fold (<§...>)
- Coverage Map:
  | Source Item | Target Section / Drawer | Form |
  | §2.1 / Eq. (1) | 02 Core Mechanism | .eq-box + collapsed walkthrough |
  | Fig. 1 | 02 Core Mechanism | High-DPI crop + .fig-guide |
  | Table 2 | 04 Results | Interactive table |
  | Appendix Fig. S1–S2 | 05 Appendix | Crops in deep-dive |
- Obstacle -> Aid Diagnosis (Three-Tier: Source / Optional Public Web / Local):
  | Comprehension Obstacle | Source § | Best-Fit Aid(s) (walkthrough / diagram / interactive / aside) | Signal |
  | <Paper's core proposed mechanism> | §... | <orthogonal role(s) — e.g., collapsed walkthrough + gated interactive when each adds distinct value> | Source |
  | <Counter-intuitive design or community pain point> | §... | <best-fit form(s)> | Public Web / Local |
```

**Three-Tier Obstacle Diagnosis & Fact Firewall**:
1. **Tier 1 · Source structural diagnosis (every paper)**: Examine (a) the paper's **core proposed mechanism/structure**, (b) **counter-intuitive design choices**, and (c) **multi-dimensional or multi-step static bottlenecks**. Map each obstacle to the orthogonal reading-aid role(s) in §5 (Static Clarity, Collapsible Concrete Minimal Walkthrough, and strictly gated Dynamic Interactive Modules).
2. **Tier 2 · Optional public web calibration (open-ended queries only)**: **Only** when the source carries a public identifier (arXiv ID, DOI, or published venue) and web search is available, run at most 1–2 concise queries (snippets only) to check where human readers actually get stuck. Use **open-ended queries** containing only the paper title plus generic pain-point terms (e.g., `confusing`, `intuition`, `walkthrough`, `explained`)—**never pre-seed specific sub-mechanism or equation names into the query**, which induces confirmation bias; never query private or unpublished manuscript titles.
3. **Tier 3 · Local domain-mentor fallback**: When offline, unindexed, or newly posted, ask which points an adjacent-field graduate student would interrupt to clarify in a lab seminar.
4. **Fact Firewall**: External search and prior knowledge serve **strictly** to spot comprehension obstacles and pick reading aids—never to substitute or override Source Layer claims, equations, or numbers. Any helpful non-PDF context or later convention goes strictly inside `.aside-note`.

---

## 2. Entry Layer: Authoritative Orientation

- **Hero Highlights (`.kpi-grid`, `On-demand`, 0–4 cells)**: Placed directly under `.hero-body` inside `.hero-card` (full-bleed bottom strip) **when the paper has 2–4 irreplaceable quantitative breakthroughs or crisp standalone propositions**. Omit `.kpi-grid` cleanly on theoretical, proof-centered, or survey papers where highlight tiles would feel forced.
- **Structured Core Abstract (`.exec-summary`)**: A complete, dignified, self-contained summary of the paper itself—**1 framing paragraph** (`<p>`) + **concise bullets** (`<ul>`) structured along the paper's own genre (e.g., empirical: problem → method → findings → boundary; theoretical: question → main theorem → proof idea → assumptions; survey: scope → taxonomy → consensus & open tensions)—never force an empirical 4-slot template onto a non-empirical paper.
  - **Claim scope fidelity (Entry, Body & Closing)**: Every qualifier that changes a claim's meaning or evidential strength must travel with the claim and be verified against the source before delivery. High-compression claims must hold when read standalone: treat each KPI card as one unit (value + label + sub-caption together carrying its essential scope); when a paragraph or adjacent clauses list multiple tasks, populations, or conditions, keep any strong comparison's scope, comparator, premise, or exception inside the same sentence rather than letting a narrow result inherit a broader subject.
  - **Hard red lines**: Never put webpage reading instructions ("how to skim this page") or minor secondary discrepancies into Entry; avoid copying Hero numbers verbatim unless essential for coherence.
- **Whole-Paper Panorama (`On-demand`, NOT default)**: Draw a clickable overview diagram **only** when the paper's structure is non-linear (where the left outline cannot convey parallel branches, dependency graphs, or multi-module coupling, and the paper lacks its own overview diagram). Skip it on standard linear papers.

---

## 3. Difficulty Weighting & The One-Place Rule (Anti-Repetition)

Before drafting, classify every section into three weights so the reader immediately feels what is hard and what is routine:
1. **Core Obstacles**: Invest walkthroughs, diagrams, interactive widgets, and concise `.aside-note` intuition here.
2. **Standard Content**: Explain clearly and concisely in plain prose.
3. **Routine Setup / Configuration**: Compress into one clean table (or compact list) plus a 1-line `.aside-note` highlighting the few non-default details that actually matter.

**The One-Place Rule (Deduplicate by Cognitive Job, Never by Topic)**:
- **Never discard complementary aids on the same concept**: Anti-repetition forbids restating the same facts or performing the same explanatory job twice—it does **not** forbid pairing orthogonal aids on one hard concept (such as a formal definition, a concise static minimal walkthrough, and a dynamic interactive module), because each answers a fundamentally different reader question.
- **Every key number or result has one primary home** (usually Hero + its source table/figure). Prose states the qualitative takeaway, comparison, or exception—never re-dictates table rows or repeats the same figure across summary, body, caption, and conclusion.
- **Do not duplicate a clean table with a redundant chart** (and vice versa): only add a derived chart beside a source table when the table is too dense to scan visually and the chart reveals a curve, inflection, or trade-off the eye misses in cells.
- **Do not duplicate `.fig-guide` inside `<figcaption>`**: when `.fig-guide` already unpacks an original figure item by item, `<figcaption>` carries only a 1-line source provenance note (e.g., `原文图 1（第 3 页）。` / `Figure 1 (p. 3).`).
- **One clean aside per friction point**: Keep each `.aside-note` brief and high-signal (typically a few crisp sentences or short bullets). Use a natural `<span class="aside-tag">` fitting the discipline and target language—never force a fixed tag enum and never stack two `.aside-note` blocks back-to-back.

---

## 4. Source Layer Rules

- **Headings**: Follow the paper's arc in plain, direct language (questions or clear topic phrases); tag corresponding source sections with `<span class="src-sec">§3</span>` inside `<h2>` / `<h3>`.
- **Claims & Background**: Translate definitions, hypotheses, theorems, and central claims faithfully with exact qualifiers intact. Background prose may be tightened without dropping citations or claims; avoid adding duplicate summary tables if a source table later covers the same comparison.
- **Equations (`.eq-box`, Complete Notation Accountability & Math Typography)**: Include all numbered source equations preserving exact numbers (`式 (N)` / `Eq. (N)`). Extracted unnumbered prose relations receive descriptive semantic labels—never fake equation numbers. Cross-link naturally via `<a class="xref">`.
  - **Complete Notation Accountability (Zero Undefined Symbols)**: A monograph meant to be clearer than the source PDF must never inherit a terse paper's unspoken specialist shorthand or assume a reader remembers symbols from earlier sections. Every non-trivial physical, mathematical, or domain symbol appearing in a core equation—including geometric parameters, structural weights/biases, coordinates, and physical constants left implicit by the source—must be accounted for in **both** of two coordinated ways: (1) unpack every newly introduced symbol concisely at first appearance right next to that equation (in `.eq-note` or the immediately adjacent sentence, with role and units/dimensions where helpful), and (2) include every recurring or cross-section equation symbol in the collapsed `<table data-sym-table>` so any reader can verify any symbol anywhere in one hover or glance—never leave an equation symbol unexplained in *both* local context and the symbol table. Exclude only pure syntactic dummy counters (e.g., summation/integration indices) and universal operators. Use `.eq-note` to clarify symbol roles and structural meaning without duplicating the adjacent paragraph.
  - **Uniform KaTeX & Display vs. Inline Math**: Write inline mathematical symbols consistently in KaTeX (`$...$`) across body prose, `.eq-note`, and `<table data-sym-table>` (never downgrade symbols to raw Unicode/HTML `<sub>` substitutes when equations use LaTeX, which breaks both typography and automatic symbol-card binding). Reserve inline math (`$...$`) strictly for brief single-line symbols, short expressions, or compact inline relations that sit comfortably within normal line height; promote any complex, multi-row, tall, or multi-step equation to display math (`$$...$$`)—in body prose, `.eq-box`, and `.aside-note` alike—so formulas never break awkwardly mid-equation or crowd adjacent lines.
- **Tables (`.table-wrap`)**: Preserve all source tables inline where discussed (`<table data-interactive>` when ≥5 comparable rows); fold 30+ row listings into `<details class="deep-dive">`.
- **Figures**: Account for every source figure visibly (zero silent omissions); see `references/diagram-and-layout-guide.md` §2 for forms and mandatory `data-src` tagging.
- **Appendices & Footnotes**: Cover appendices (collapsible in `deep-dive`). Fold substantive footnotes inline beside the claim they justify (e.g., an inline derivation, exclusion criterion, or measurement caveat).
- **Naming**: Chinese `原文图 N` / `原文图 N（重绘）` / `图解 A` / `原文表 N` / `式 (N)`; English `Figure N` / `Figure N (redrawn)` / `Explainer A` / `Table N` / `Eq. (N)`.

---

## 5. Three Orthogonal Reading-Aid Roles (Add Only Where a Barrier Exists)

Every reading aid belongs to one of **three distinct cognitive roles**. Because these roles answer different reader questions, orthogonal roles may complement one another on the same hard concept—never discard one role merely because another touches the same topic, and never pad any role where no comprehension barrier exists:

1. **Role 1 · Static Clarity (*What & Structure*)**:
   - **Complete Collapsed Symbol Drawer** *(whenever the paper uses recurring or domain-specific notation)*: `<details class="deep-dive">` wrapping `<table data-sym-table>` containing **every** recurring, cross-section, or domain-specific symbol appearing in the paper's equations (including geometric, physical, parameter, and structural symbols—not only a handful of headline quantities; exclude only self-evident words and pure dummy counters). Write col 0 in KaTeX `$...$` matching the exact LaTeX notation used in equations; when the source paper overloads a bare letter with different meanings across sections, state all contexts cleanly in that row rather than letting one section's definition mislabel another. Kept collapsed at Entry since the top-bar `Σ` sheet and toggleable formula hover quick-cards make every entry reachable anywhere on the page.
   - **Spatial & Empirical Visuals**: High-DPI original crops + flow-ordered `.fig-guide` for fidelity-dependent figures; Morandi Matplotlib vector redraws for obscured data charts; `.diag-svg` explainers or clickable panoramas *(only on genuinely non-linear papers lacking an overview)*; `.sm-grid` / comparison tables for contrasting regimes; concise `.aside-note` intuition; collapsed `<details class="deep-dive">` for domain prerequisite primers (3–6 lines), lengthy proofs, raw tables, or extended appendices.

2. **Role 2 · Concrete Minimal Walkthrough (*How It Works Once* — Collapsible First-Class Aid)**:
   - Whenever the paper's core contribution relies on an abstract formula, algorithm, protocol, or multi-step derivation chain, provide a **self-contained, step-by-step minimal walkthrough** inside a **collapsed `<details class="deep-dive">`** drawer (keeps main prose scannable while letting any reader expand and verify every step in ~30 seconds).
   - **Hard standard**: Show an **explicit minimal input or premise → explicit intermediate values/states/substitutions → final output or conclusion** that a reader can trace and check mentally (e.g., tiny clean numbers for computational/algorithmic mechanisms, explicit step-by-step substitution/scaling trace for theoretical derivations, or a minimal representative case/counterexample). Never pass off a one-sentence prose summary as a walkthrough, and never drop it simply because an interactive module covers the same concept.

3. **Role 3 · Dynamic Interactive Module (*Irreplaceable Interactive Gain* — Strictly Gated)**:
   - Build bespoke `.lab-box` modules **only** when direct manipulation delivers genuine comprehension value that static prose, static visuals, and a collapsible walkthrough cannot convey on their own—and strictly passes all **Three Hard Gates** in `references/diagram-and-layout-guide.md` §5 (**Grounded & Verifiable**, **Irreplaceable Interactive Gain**, **Demand-Driven & Self-Contained** with zero count quota and zero artificial cap).

---

## 6. Closing Layer

1. **Author Conclusion (concise)**: State the paper's closing takeaway and author-noted future directions without re-listing results already shown, preserving each claim's essential scope and conditions.
2. **Limitations & Scope Boundaries (always present)**: Grounded strictly in the paper's text, tables, figures, and footnotes (unverified assumptions, scaling/sample limits, methodological caveats, unmeasured trade-offs, external-validity bounds), ordered by severity in `.audit-grid`. Place non-substantive edition or typographical discrepancies in a quiet `.errata-note` inside `.sources-box` rather than inflating them into a top-level limitation card.
3. **Extensions / Implications (`On-demand`)**: Include only when the user asks a transfer/application question or the paper draws independent practical/theoretical implications not already stated in the body.
4. **Sources Box (`.sources-box`, 2–4 lines)**: Full citation, DOI / arXiv / official repository or data link, exact edition read, and optional `.errata-note`.

---

## 7. Prose Register, Cross-Language Fidelity & Zero Page Self-Talk

- **Plain, Restrained Academic Register (Double-Ended Guardrail)**:
  - *Test*: Every rewritten sentence should be **easier to understand than the corresponding original sentence**—short clauses, one main idea per sentence, concrete before abstract.
  - *Avoid both extremes*: Never pile stiff four-character AI-jargon noun clusters (e.g., empty `……性/……化/……度` stacks or inflated pseudo-academic coinages), **and** never slide into casual tech-blog slang, hype, or conversational clickbait.
- **Zero Webpage Self-Introduction**: Never write meta-instructions explaining the webpage itself ("how to read this page", "hover cards to preview", "click image to zoom", "collapses vertically on narrow screens", "click column headers to sort"). Let clear UI affordances speak for themselves.
- **Zero Backstage Noise & Zero AI Clichés**: Never print QA metadata (`核验口径`, `全量复核`, `[原文核验事实]`, `校验通过`, script mentions) or filler clichés (`值得注意的是`, `至关重要`, `奠定了坚实基础`, `深入探讨`, `综上所述`).
- **Cross-Language Single-Pass Rules** (when target language differs from source):
  1. Lock recurring terminology and retain-original whitelist in `reading_plan.md`; introduce key terms once as `学科通行译名（Original Term, ACRONYM）`.
  2. Break stacked pre-modifiers into natural active clauses; preserve exact causal direction, control qualifiers, and hedging strength (`suggests`, `under these conditions`, `up to`)—never over-claim.
  3. Keep full discipline fidelity on symbols, units, experimental controls, school-specific constructs, and uniform target-language figure labels.
- **Clean Visual Rhythm**: Always bridge consecutive `<figure>` blocks with prose; introduce a figure briefly beforehand and avoid redundant three-pass restatement across prose, caption, and guide.
