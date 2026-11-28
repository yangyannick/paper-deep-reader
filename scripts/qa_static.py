#!/usr/bin/env python3
"""Static quality-assurance checks for standalone paper-deep-reader HTML files (v2.3.0).

Checks:
  1. Unreplaced @@TOKEN@@ placeholders
  2. KaTeX math brace balance, unescaped '<', and complex/multi-row math crammed inside inline $...$
  3. Duplicate DOM/SVG IDs
  4. Forbidden QA-scaffold noise / bilingual AI-cliche strings / render-blocking Google Fonts
  5. Raw markdown backticks in prose, raw Unicode math super/subscripts in SVGs, and hardcoded pure-white/black colors in interactive widgets
  6. Figure zoom-button integrity, consecutive stacked figures, declarative stepper/view-switch/symbol checks
  7. Inline JavaScript syntax verification via `node --check` (when Node.js is available)
  8. Optional source figure/table coverage audit against `--inventory source_inventory.json` via `data-src`
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

FORBIDDEN_NOISE = [
    "核验口径",
    "原文核验事实",
    "全量复核",
    "断言复核",
    "校验通过",
    "fonts.googleapis.com",
    "backdrop-filter",
]

AI_CLICHES = [
    "值得注意的是",
    "至关重要",
    "奠定了坚实基础",
    "深入探讨",
    "综上所述",
    "不言而喻",
    "毫无疑问",
]

AI_CLICHES_EN = [
    "delve into",
    "it is worth noting",
    "game-changer",
    "paradigm shift",
    "testament to",
    "tapestry of",
    "sheds light on",
]


def normalize_src_token(tok: str) -> str:
    t = re.sub(r"[\s._-]+", "", tok.strip().lower())
    t = re.sub(r"^(ed|s)?figure(?=[a-z]?\d+$)", r"\1fig", t)
    t = re.sub(r"^(ed|s)?table(?=[a-z]?\d+$)", r"\1tab", t)
    return t


def main() -> None:
    ap = argparse.ArgumentParser(description="Run static QA on a paper-deep-reader HTML output.")
    ap.add_argument("html", help="Path to standalone HTML file.")
    ap.add_argument("--strict-cliches", action="store_true", help="Fail on AI-cliche warnings too.")
    ap.add_argument(
        "--inventory",
        help="Optional path to source_inventory.json from extract_pdf.py to audit data-src coverage (WARN only).",
    )
    args = ap.parse_args()

    html_path = Path(args.html).expanduser().resolve()
    text = html_path.read_text(encoding="utf-8")
    errors = []
    warnings = []

    # 1. Placeholders
    tokens = re.findall(r"@@[A-Z0-9_]+@@", text)
    if tokens:
        errors.append(f"Unreplaced placeholders: {sorted(set(tokens))}")

    # 2. Forbidden QA noise & performance anti-patterns
    for phrase in FORBIDDEN_NOISE:
        if phrase in text:
            errors.append(f"Forbidden noise or perf anti-pattern found: '{phrase}'")

    # 3. Bilingual AI cliches (check against prose after stripping script/style)
    dom_only = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", text, flags=re.S)
    for phrase in AI_CLICHES:
        if phrase in dom_only:
            msg = f"AI cliche found: '{phrase}'"
            (errors if args.strict_cliches else warnings).append(msg)
    dom_lower = dom_only.lower()
    for phrase in AI_CLICHES_EN:
        if re.search(rf"\b{re.escape(phrase)}\b", dom_lower):
            msg = f"AI cliche (EN) found: '{phrase}'"
            (errors if args.strict_cliches else warnings).append(msg)

    # 4. Duplicate IDs across DOM + SVGs (ignore data-*-id attrs)
    all_ids = re.findall(r'(?<![\w-])id="([^"]+)"', dom_only)
    dups = {k: v for k, v in Counter(all_ids).items() if v > 1}
    if dups:
        errors.append(f"Duplicate DOM/SVG IDs ({len(dups)}): {list(dups.items())[:8]}")

    # 5. KaTeX math checks (strip script/style/svg/pre/code first)
    prose = re.sub(
        r"<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<pre\b.*?</pre>|<code\b.*?</code>",
        "",
        text,
        flags=re.S,
    )
    disp = re.findall(r"\$\$(.+?)\$\$", prose, flags=re.S)
    prose_no_disp = re.sub(r"\$\$.+?\$\$", "", prose, flags=re.S)
    inl = re.findall(r"\$([^$\n]+?)\$", prose_no_disp)
    for eq in disp + inl:
        if eq.count("{") != eq.count("}"):
            errors.append(f"Unbalanced KaTeX braces: {eq[:80]}")
        if re.search(r"<[a-zA-Z0-9]", eq):
            errors.append(f"Unescaped '<' inside KaTeX (use &lt;): {eq[:80]}")

    # 5a. Complex / multi-row / overly long multi-step equations crammed inside inline $...$
    inline_complex_samples: list[str] = []
    for eq in inl:
        eq_s = eq.strip()
        has_multirow = bool(re.search(r"\\begin\{|\\\\", eq_s))
        has_tall_stack = bool(re.search(r"\\(?:dfrac|displaystyle|stackrel|underset|overset|substack)\b", eq_s))
        rel_count = len(re.findall(r"(?:=|\\approx|\\equiv|\\le|\\ge|\\leq|\\geq|\\to|\\rightarrow|\\iff|\\implies)", eq_s))
        too_long_chain = len(eq_s) > 140 and rel_count >= 2
        if has_multirow or has_tall_stack or too_long_chain:
            inline_complex_samples.append(eq_s[:72])
            if len(inline_complex_samples) >= 4:
                break
    if inline_complex_samples:
        warnings.append(
            f"Complex or multi-row formula(s) placed inside inline $...$ may wrap awkwardly or crowd line height "
            f"(promote to display math $$...$$): {inline_complex_samples}"
        )

    # 6. Raw markdown backticks in visible prose & raw Unicode super/subscripts in embedded SVGs
    visible = re.sub(r"<[^>]+>", " ", prose)
    if "`" in visible:
        warnings.append("Raw backtick (`) found in prose; use <code>...</code> instead.")

    svg_tofu_samples: list[str] = []
    for sm in re.finditer(r"<svg\b[^>]*>.*?</svg>", dom_only, flags=re.S):
        for tm in re.finditer(r"<text\b[^>]*>(.*?)</text>", sm.group(0), flags=re.S):
            tclean = re.sub(r"<[^>]+>", "", tm.group(1)).strip()
            if re.search(r"[\u2070-\u209f]", tclean):
                svg_tofu_samples.append(tclean[:36])
                if len(svg_tofu_samples) >= 4:
                    break
        if len(svg_tofu_samples) >= 4:
            break
    if svg_tofu_samples:
        warnings.append(
            f"Raw Unicode math super/subscript(s) in embedded <svg> text may render as tofu boxes under CJK fonts "
            f"(use Matplotlib $...$ mathtext or SVG <tspan>): {svg_tofu_samples}"
        )

    # 6a. Hardcoded pure-white/black shapes/backgrounds or dark ink text in bespoke interactive widget code (Dark Mode safety)
    dark_color_re = re.compile(
        r"""(?:<(?:rect|circle|ellipse|polygon|path)\b[^>]*?\bfill\s*=\s*["'](?:#fff(?:fff)?|#000(?:000)?|white|black)["']"""
        r"""|<text\b[^>]*?\bfill\s*=\s*["'](?:#000(?:000)?|#111(?:111)?|#222(?:222)?|#333(?:333)?|black)["']"""
        r"""|background(?:-color)?\s*:\s*(?:#fff(?:fff)?|#000(?:000)?|white|black)\b)""",
        re.I,
    )
    widget_color_hits: list[str] = []
    # Check custom widget <script> blocks (exclude built-in widgets.js and offline KaTeX)
    for sm in re.finditer(r"<script(?:\s+([^>]*))?>(.*?)</script>", text, flags=re.S):
        attrs, body = sm.group(1) or "", sm.group(2)
        if "data-katex-offline" in attrs or "window.__pdrSidebar" in body or "paper-deep-reader" in body[:240]:
            continue
        for cm in dark_color_re.finditer(body):
            tok = cm.group(0).strip()
            if tok not in widget_color_hits:
                widget_color_hits.append(tok)
            if len(widget_color_hits) >= 4:
                break
        if len(widget_color_hits) >= 4:
            break
    if not widget_color_hits:
        for lm in re.finditer(r'<div\b[^>]*class="[^"]*\blab-box\b[^"]*"[^>]*>.*?(?=<section\b|</section>|$)', dom_only, flags=re.S):
            for cm in dark_color_re.finditer(lm.group(0)[:8000]):
                tok = cm.group(0).strip()
                if tok not in widget_color_hits:
                    widget_color_hits.append(tok)
                if len(widget_color_hits) >= 4:
                    break
            if len(widget_color_hits) >= 4:
                break
    if widget_color_hits:
        warnings.append(
            f"Hardcoded pure white/black fill or background in interactive widget code may break Dark Mode "
            f"(use var(--surface)/var(--ink) tokens): {widget_color_hits}"
        )

    # 6b. Figure integrity, consecutive stacked figures, declarative steppers & view switches
    for idx, fm in enumerate(re.finditer(r"<figure\b[^>]*>.*?</figure>", text, flags=re.S), start=1):
        block = fm.group(0)
        if "data-zoom-btn" in block and not re.search(r"<svg\b|<img\b", block):
            errors.append(f"Figure #{idx} has data-zoom-btn but no zoomable <svg> or <img> inside.")
        if re.search(r'\bfig-steps\b', block):
            has_notes = bool(re.search(r'<ol\b[^>]*class="[^"]*\bsteps-notes\b[^"]*"[^>]*>.*?<li\b', block, flags=re.S))
            has_steps = bool(re.search(r'\bdata-step="[^"]+"', block))
            if not has_notes:
                errors.append(f"Figure #{idx} uses .fig-steps but is missing <ol class=\"steps-notes\"><li>...</li></ol>.")
            if not has_steps:
                warnings.append(f"Figure #{idx} uses .fig-steps but has no [data-step] elements inside.")
        view_btns = set(re.findall(r'data-set-view="([^"]+)"', block))
        if view_btns:
            view_panels = set()
            for vp in re.findall(r'data-view-panel="([^"]+)"', block):
                view_panels.update(vp.strip().split())
            missing = sorted(view_btns - view_panels)
            if missing:
                errors.append(f"Figure #{idx} has data-set-view button(s) {missing} with no matching data-view-panel.")
            for ptag in re.findall(r'<[^>]*\bdata-view-panel="[^"]+"[^>]*>', block):
                has_inline_none = bool(
                    re.search(r'(?<![\w-])style=(["\'])(?:(?!\1).)*?\bdisplay\s*:\s*none\b', ptag, flags=re.I | re.S)
                )
                has_hidden_attr = bool(
                    re.search(r'(?<![\w-])hidden(?:\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+))?(?=[\s/>])', ptag, flags=re.I)
                )
                if has_inline_none or has_hidden_attr:
                    warnings.append(
                        f"Figure #{idx} [data-view-panel] has inline display:none or hidden; omit it and let widgets.js manage visibility."
                    )
                    break

    fig_parts = re.split(r"(<figure\b.*?</figure>)", text, flags=re.S)
    consec_figs = 0
    for i in range(1, len(fig_parts) - 2, 2):
        between = fig_parts[i + 1]
        if "<p" not in between and "<h" not in between and len(re.sub(r"\s+", "", between)) < 40:
            consec_figs += 1
    if consec_figs:
        warnings.append(
            f"Found {consec_figs} back-to-back <figure> transition(s) with no bridging prose; add transition/analysis paragraphs."
        )

    # 6c. Symbol hover integrity (data-sym should resolve to data-sym-def / data-sym-table or data-sym-tip)
    sym_refs = set(re.findall(r'\bdata-sym="([^"]+)"', prose))
    if sym_refs:
        has_sym_table = bool(re.search(r'\bdata-sym-table\b|\bdata-sym-def=', text))
        for tag_m in re.finditer(r'<[^>]*\bdata-sym="([^"]+)"[^>]*>', prose):
            tag = tag_m.group(0)
            if not has_sym_table and "data-sym-tip=" not in tag:
                warnings.append(f"Symbol ref data-sym=\"{tag_m.group(1)}\" has no data-sym-table/data-sym-def or data-sym-tip.")
                break

    # 6d. Sidebar TOC link integrity
    if re.search(r'class="[^"]*\bsidebar\b[^"]*"', dom_only) and not re.search(r'id="toc-list"|class="[^"]*\btoc-list\b[^"]*"', dom_only):
        warnings.append("Sidebar found without #toc-list / .toc-list; collapsible figure/equation drawers will not attach.")

    # 6e. Optional source coverage audit against source_inventory.json (WARN only)
    cov_status = ""
    if args.inventory:
        inv_path = Path(args.inventory).expanduser().resolve()
        if not inv_path.exists():
            warnings.append(f"Inventory file not found: {inv_path}")
        else:
            inv = json.loads(inv_path.read_text(encoding="utf-8"))
            expected_ids = [
                normalize_src_token(it["id"])
                for it in (inv.get("figures", []) + inv.get("tables", []))
                if it.get("id")
            ]
            expected_set = set(expected_ids)
            found_src = set()
            for raw_attr in re.findall(r'\bdata-src="([^"]+)"', dom_only):
                for tok in re.split(r"[\s,]+", raw_attr.strip()):
                    if tok:
                        found_src.add(normalize_src_token(tok))
            missing = [cid for cid in expected_ids if cid not in found_src]
            unknown = sorted(
                cid
                for cid in found_src
                if cid not in expected_set and re.fullmatch(r"(?:ed|s)?(?:fig|tab)[a-z]?\d+", cid)
            )
            covered = len(expected_ids) - len(missing)
            cov_status = f" | Coverage: {covered}/{len(expected_ids)}"
            if missing:
                warnings.append(
                    f"Source coverage — {', '.join(missing)} not accounted for via data-src "
                    f"(add missing items or verify false positive in {inv_path.name})."
                )
            if unknown:
                warnings.append(
                    f"Source coverage — data-src reference(s) not in {inv_path.name}: {', '.join(unknown)}."
                )

    # 7. Inline JS syntax via node --check
    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", text, flags=re.S)
    inline_js = [s for s in scripts if s.strip()]
    node_bin = shutil.which("node")
    js_status = "none" if not inline_js else "skipped (node not found)"
    if inline_js and node_bin:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write("\n;\n".join(inline_js))
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            if res.returncode != 0:
                errors.append(f"Inline JS syntax error: {res.stderr.strip()}")
                js_status = "FAIL"
            else:
                js_status = f"OK ({len(inline_js)} blocks)"
        finally:
            tmp_js.unlink(missing_ok=True)

    print(
        f"FILE: {html_path.name} ({len(text.encode('utf-8')):,} B) | "
        f"Math: {len(disp)} display + {len(inl)} inline | IDs: {len(all_ids)} | JS: {js_status}{cov_status}"
    )
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  FAIL: {e}")

    if errors:
        sys.exit(1)
    print("QA_STATIC_PASSED")


if __name__ == "__main__":
    main()
