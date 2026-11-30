#!/usr/bin/env python3
"""Static quality-assurance checks for standalone paper-deep-reader HTML files (v2.5.0).

Checks:
  1. Unreplaced @@TOKEN@@ placeholders
  2. KaTeX math brace balance, unescaped '<', and complex/multi-row math crammed inside inline $...$
  3. Duplicate DOM/SVG IDs
  4. Forbidden QA-scaffold noise / bilingual AI-cliche strings / render-blocking Google Fonts
  5. Raw markdown backticks in prose, raw Unicode math super/subscripts in SVGs, and hardcoded pure-white/black colors in interactive widgets
  6. Figure zoom-button integrity, consecutive stacked figures, declarative stepper/view-switch/symbol checks
  7. Symbol-table KaTeX consistency & equation symbol coverage audit (.eq-box symbols vs data-sym-table + local .eq-note/adjacent prose)
  8. Inline JavaScript syntax verification via `node --check` (when Node.js is available)
  9. Optional source figure/table coverage audit against `--inventory source_inventory.json` via `data-src`
"""
import argparse
import html as html_lib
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


_LATEX_SKIP_CMDS = {
    "frac", "dfrac", "tfrac", "sqrt", "sum", "prod", "int", "oint", "iint", "iiint",
    "lim", "max", "min", "sup", "inf", "arg", "argmax", "argmin", "exp", "log", "ln",
    "sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh", "arcsin", "arccos", "arctan",
    "det", "dim", "ker", "Pr", "gcd", "deg", "hom", "mod", "bmod", "pmod",
    "left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "biggl", "biggr",
    "quad", "qquad", "enspace", "thinspace", "hspace", "vspace", "phantom", "hphantom", "vphantom",
    "cdot", "cdots", "ldots", "dots", "vdots", "ddots", "times", "div", "pm", "mp", "circ", "bullet",
    "sim", "simeq", "approx", "cong", "equiv", "propto", "neq", "ne", "le", "ge", "leq", "geq",
    "ll", "gg", "lesssim", "gtrsim", "prec", "succ", "preceq", "succeq", "asymp", "doteq",
    "to", "rightarrow", "leftarrow", "leftrightarrow", "Rightarrow", "Leftarrow", "Leftrightarrow",
    "longrightarrow", "longleftarrow", "Longrightarrow", "Longleftarrow", "iff", "implies", "mapsto",
    "in", "notin", "ni", "subset", "supset", "subseteq", "supseteq", "cup", "cap", "setminus", "emptyset", "varnothing",
    "forall", "exists", "neg", "lnot", "land", "lor", "wedge", "vee", "oplus", "otimes", "odot",
    "partial", "nabla", "infty", "ell", "Re", "Im", "aleph", "hbar", "angle", "triangle",
    "langle", "rangle", "lvert", "rvert", "lVert", "rVert", "lfloor", "rfloor", "lceil", "rceil", "mid",
    "text", "textbf", "textit", "textrm", "textsf", "texttt", "mathrm", "mathbf", "mathit", "mathsf",
    "mathtt", "mathcal", "mathbb", "mathfrak", "boldsymbol", "bm", "operatorname", "displaystyle", "textstyle",
    "scriptstyle", "scriptscriptstyle", "limits", "nolimits", "stackrel", "overset", "underset", "substack",
    "hat", "widehat", "bar", "overline", "tilde", "widetilde", "vec", "dot", "ddot", "check", "breve", "acute", "grave",
    "begin", "end", "aligned", "align", "array", "matrix", "pmatrix", "bmatrix", "vmatrix", "cases", "split",
    "label", "tag", "notag", "nonumber", "color", "textcolor", "boxed", "cancel", "not",
    "parallel", "perp", "ast", "star", "prime", "dagger", "ddagger", "top", "bot",
    "pi", "quad", "hfill",
}

_GREEK_TO_UNI = {
    "alpha": "α", "beta": "β", "gamma": "γ", "Gamma": "Γ", "delta": "δ", "Delta": "Δ",
    "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "θ", "Theta": "Θ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "Lambda": "Λ", "mu": "μ", "nu": "ν",
    "xi": "ξ", "Xi": "Ξ", "pi": "π", "Pi": "Π", "varpi": "ϖ", "rho": "ρ", "varrho": "ρ",
    "sigma": "σ", "varsigma": "σ", "Sigma": "Σ", "tau": "τ", "upsilon": "υ", "Upsilon": "Υ",
    "phi": "φ", "varphi": "φ", "Phi": "Φ", "chi": "χ", "psi": "ψ", "Psi": "Ψ", "omega": "ω", "Omega": "Ω",
    "parallel": "∥", "perp": "⊥", "ast": "*", "star": "*",
}

_GENERIC_SINGLE_SKIP = {"d", "i", "j", "f", "O", "C", "e"}


_UNI_SUB_SUP = str.maketrans("₀₁₂₃₄₅₆₇₈₉₊₋⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "0123456789+-0123456789+-")


def _norm_sym_token(s: str) -> str:
    """Normalize a LaTeX or Unicode/HTML math symbol into a comparable key."""
    import unicodedata
    t = unicodedata.normalize("NFD", s or "").translate(_UNI_SUB_SUP)
    t = t.replace("$", "")
    t = re.sub(r"<sub[^>]*>(.*?)</sub>", r"_\1", t, flags=re.I | re.S)
    t = re.sub(r"<sup[^>]*>(.*?)</sup>", r"^\1", t, flags=re.I | re.S)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"(?<!\\)\\(?:[,;:! ]|(?:q?quad|enspace|thinspace)\b)", "", t)
    t = re.sub(r"\\(?:mathrm|mathbf|boldsymbol|bm|textbf|text|mathit|mathcal|operatorname)\s*\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\(?:hat|widehat)\s*(?:\{([^}]*)\}|(\\[a-zA-Z]+|[A-Za-z]))", lambda m: (m.group(1) or m.group(2)) + "\ue001", t)
    t = re.sub(r"\\(?:bar|overline)\s*(?:\{([^}]*)\}|(\\[a-zA-Z]+|[A-Za-z]))", lambda m: (m.group(1) or m.group(2)) + "\ue002", t)
    t = re.sub(r"\\([a-zA-Z]+)", lambda m: _GREEK_TO_UNI.get(m.group(1), m.group(1)), t)
    t = t.replace("\u03d5", "φ").replace("\u03f5", "ε").replace("\u03f1", "ρ").replace("\u03d1", "θ")
    t = t.replace("\u2217", "*").replace("\u22c6", "*").replace("\u2212", "-").replace("\u2016", "∥")
    t = re.sub(r"[\u0302\u02c6]", "\ue001", t)
    t = re.sub(r"[\u0304\u02c9]", "\ue002", t)
    t = re.sub(r"[\s{}\\_^'`′]+", "", t)
    t = t.replace("\ue001", "^").replace("\ue002", "ˉ")
    return t.strip()


def _extract_braced(s: str, pos: int) -> tuple[str, int]:
    """Read a {...} group starting at pos (assuming s[pos]=='{'); return (inner, end_pos)."""
    depth = 0
    i = pos
    while i < len(s):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[pos + 1 : i], i + 1
        i += 1
    return s[pos + 1 :], len(s)


def _extract_latex_symbols(latex: str, skip_lhs_def: bool = False) -> list[tuple[str, str]]:
    """Extract candidate (display_raw, norm_key) domain symbols from a LaTeX equation."""
    s = latex
    # Identify equation-local dummy indices (e.g. \sum_{i=1}, \prod_{k=1}, \lim_{x\to 0})
    dummies: set[str] = set()
    for dm in re.finditer(r"\\(?:sum|prod|lim|bigcup|bigcap)\s*_\s*\{?\s*([A-Za-z]|\\[a-zA-Z]+)\s*(?:=|\\in|\\to)", s):
        dummies.add(_norm_sym_token(dm.group(1)))

    # If the equation is a definition `LHS = RHS` (e.g. P_\nu = ..., lrate = ..., PE_{(pos,2i+1)} = ...),
    # record the standalone LHS token so defining equations don't self-flag their own target quantity.
    lhs_keys: set[str] = set()
    if skip_lhs_def:
        for clause in re.split(r"\\qquad|\\quad|\\\\|(?<!\\);", s):
            eq_m = re.match(r"^\s*([^=<>]+?)\s*(?:=|\\equiv|\\sim|\\simeq)\s*", clause)
            if eq_m:
                lhs = eq_m.group(1).strip()
                # Check top-level (outside {...}) for binary operators (+, -, \frac, \partial)
                lhs_top = re.sub(r"\{[^{}]*\}", "", lhs)
                if lhs and not re.search(r"[+\-]|\\(?:frac|partial|nabla|sum|int)\b", lhs_top) and len(lhs) <= 44:
                    lhs_nk = _norm_sym_token(lhs)
                    if lhs_nk:
                        lhs_keys.add(lhs_nk)

    # Strip \begin/\end, \text/\operatorname, \mathbb, and top-level multi-char \mathrm{Attention} (NOT inside subscripts/braces)
    s = re.sub(r"\\(?:begin|end)\s*\{[^}]*\}", " ", s)
    s = re.sub(r"\\(?:text|textbf|textit|textrm|operatorname)\s*\{[^}]*\}", " ", s)
    s = re.sub(r"\\mathbb\s*\{[^}]*\}", " ", s)
    s = re.sub(r"(?<![_^\{])\\mathrm\s*\{[A-Za-z]{2,}\}", " ", s)
    # Strip differential d<var> (e.g. d\theta, dt, dx, dr, dl) and \partial_x / \partial t
    s = re.sub(r"(?<![A-Za-z\\])d\s*(?:\\[a-zA-Z]+|[trxl])\b", " ", s)
    s = re.sub(r"\\partial\s*(?:_\s*\{?[A-Za-z]\}?|\s*[trxl]\b)", " ", s)

    found: list[tuple[str, str]] = []
    seen_keys: set[str] = set()
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        raw_base = ""
        is_accented = False
        if ch == "\\":
            m = re.match(r"\\([a-zA-Z]+)", s[i:])
            if not m:
                i += 1
                continue
            cmd = m.group(1)
            j = i + len(m.group(0))
            if cmd in ("hat", "widehat", "bar", "overline", "tilde", "widetilde", "vec", "boldsymbol", "mathbf", "mathcal"):
                while j < n and s[j].isspace():
                    j += 1
                if j < n and s[j] == "{":
                    inner, j = _extract_braced(s, j)
                    raw_base = f"\\{cmd}{{{inner}}}"
                    is_accented = cmd in ("hat", "widehat", "bar", "overline")
                elif j < n and s[j] == "\\":
                    m2 = re.match(r"\\([a-zA-Z]+)", s[j:])
                    if m2:
                        raw_base = f"\\{cmd}\\{m2.group(1)}"
                        j += len(m2.group(0))
                        is_accented = cmd in ("hat", "widehat", "bar", "overline")
                    else:
                        i = j
                        continue
                elif j < n and s[j].isascii() and s[j].isalpha():
                    raw_base = f"\\{cmd} {s[j]}"
                    j += 1
                    is_accented = cmd in ("hat", "widehat", "bar", "overline")
                else:
                    i = j
                    continue
                i = j
            elif cmd in ("delta", "Delta") and (i == 0 or s[i - 1] not in ("_", "{")):
                # Combine perturbation/difference prefix with immediate target symbol (\delta B, \Delta\sigma)
                k = j
                while k < n and s[k].isspace():
                    k += 1
                if k < n and s[k].isascii() and s[k].isalpha():
                    raw_base = f"\\{cmd} {s[k]}"
                    i = k + 1
                elif k < n and s[k] == "\\":
                    m2 = re.match(r"\\([a-zA-Z]+)", s[k:])
                    if m2 and m2.group(1) in _GREEK_TO_UNI:
                        raw_base = f"\\{cmd}\\{m2.group(1)}"
                        i = k + len(m2.group(0))
                    else:
                        raw_base = f"\\{cmd}"
                        i = j
                else:
                    raw_base = f"\\{cmd}"
                    i = j
            elif cmd in _LATEX_SKIP_CMDS:
                i = j
                continue
            elif cmd in _GREEK_TO_UNI:
                raw_base = f"\\{cmd}"
                i = j
            else:
                i = j
                continue
        elif ch.isascii() and ch.isalpha():
            m = re.match(r"[A-Za-z]+(?:\\_[A-Za-z]+)*", s[i:])
            tok = m.group(0)
            i += len(tok)
            if "\\_" in tok or tok in ("PE", "pos", "lrate", "exp"):
                raw_base = tok
            elif len(tok) >= 2:
                for lc in tok[:-1]:
                    if lc in _GENERIC_SINGLE_SKIP or lc in dummies:
                        continue
                    nk = _norm_sym_token(lc)
                    if nk and nk not in seen_keys and nk not in lhs_keys:
                        seen_keys.add(nk)
                        found.append((lc, nk))
                raw_base = tok[-1]
            else:
                raw_base = tok
        elif "\u0370" <= ch <= "\u03ff":
            raw_base = ch
            i += 1
        else:
            i += 1
            continue

        # Attach optional primes and immediate subscript/superscript (e.g. K'_\mu, P'_\mu, W_i^Q)
        raw_full = raw_base
        while i < n:
            k = i
            while k < n and s[k].isspace():
                k += 1
            if k < n and s[k] in ("'", "′"):
                raw_full += "'"
                i = k + 1
                continue
            if k < n and s[k] in ("_", "^"):
                kind = s[k]
                k += 1
                while k < n and s[k].isspace():
                    k += 1
                if k < n and s[k] == "{":
                    grp, k = _extract_braced(s, k)
                    piece = "{" + grp + "}"
                elif k < n and s[k] == "\\":
                    m2 = re.match(r"\\([a-zA-Z]+)", s[k:])
                    piece = m2.group(0) if m2 else s[k]
                    k += len(piece)
                elif k < n:
                    piece = s[k]
                    k += 1
                else:
                    break
                if kind == "_":
                    raw_full += "_" + piece
                else:
                    # Keep semantic superscripts (*, O, Q, K, V, prime) as part of identity; ignore numeric exponents
                    clean_sup = re.sub(r"[{}()\s]|\\mathrm", "", piece)
                    if clean_sup in ("*", "ast", "star", "Q", "K", "V", "O", "prime", "'") or re.fullmatch(r"[A-Z]{2,}", clean_sup):
                        raw_full += "^" + piece
                i = k
            else:
                break

        nk = _norm_sym_token(raw_full)
        if not nk or nk in dummies or nk in lhs_keys:
            continue
        if len(nk) == 1 and nk in _GENERIC_SINGLE_SKIP and not is_accented:
            continue
        if nk not in seen_keys:
            seen_keys.add(nk)
            found.append((raw_full, nk))
    return found


def _extract_tag_block(html: str, tag: str, start_pos: int) -> tuple[str, int]:
    """Return balanced <tag ...>...</tag> slice starting at start_pos."""
    depth = 0
    pat = re.compile(rf"<{tag}\b[^>]*>|</{tag}>", flags=re.I)
    for m in pat.finditer(html[start_pos:]):
        if m.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                end = start_pos + m.end()
                return html[start_pos:end], end
        else:
            depth += 1
    return html[start_pos : start_pos + 8000], min(len(html), start_pos + 8000)


def _extract_div_block(html: str, start_pos: int) -> tuple[str, int]:
    """Return balanced <div ...>...</div> slice starting at start_pos."""
    return _extract_tag_block(html, "div", start_pos)


def _strip_div_by_class(chunk: str, class_re: str) -> str:
    """Remove all balanced <div class="...<class_re>..."> blocks from chunk."""
    out: list[str] = []
    pos = 0
    pat = re.compile(rf'<div\b[^>]*class="[^"]*\b(?:{class_re})\b[^"]*"[^>]*>', flags=re.I)
    while True:
        m = pat.search(chunk, pos)
        if not m:
            out.append(chunk[pos:])
            break
        out.append(chunk[pos : m.start()])
        _, end = _extract_div_block(chunk, m.start())
        pos = end
    return "".join(out)


def _clean_claim_text(frag: str) -> str:
    t = re.sub(r"<svg\b.*?</svg>", " ", frag, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html_lib.unescape(t)
    return re.sub(r"\s+", " ", t).strip()


def _extract_claim_check_lines(dom_only: str) -> list[str]:
    """Extract rendered high-compression claims (KPI, abstract, optional data-claim-review, conclusion)."""
    lines: list[str] = []
    seen: set[str] = set()

    def _add(tag: str, txt: str) -> None:
        norm = re.sub(r"\s+", " ", txt).strip()
        if not norm or norm in seen:
            return
        seen.add(norm)
        lines.append(f"[{tag}] {norm}")

    # 1. Hero KPI cards (each card as one unit: num | label | sub)
    for km in re.finditer(r'<(div|article|li)\b[^>]*class="[^"]*\bkpi-cell\b[^"]*"[^>]*>', dom_only, flags=re.I):
        cell, _ = _extract_tag_block(dom_only, km.group(1), km.start())
        parts: list[str] = []
        for cls in ("kpi-num", "kpi-label", "kpi-sub"):
            pm = re.search(rf'<(div|span|p)\b[^>]*class="[^"]*\b{cls}\b[^"]*"[^>]*>', cell, flags=re.I)
            if pm:
                pblk, _ = _extract_tag_block(cell, pm.group(1), pm.start())
                pt = _clean_claim_text(pblk)
                if pt:
                    parts.append(pt)
        _add("KPI", " | ".join(parts) if parts else _clean_claim_text(cell))

    # 2. Structured Core Abstract (.exec-summary on <div> or <section>: complete paragraphs and list items)
    for em in re.finditer(r'<(div|section|article)\b[^>]*class="[^"]*\bexec-summary\b[^"]*"[^>]*>', dom_only, flags=re.I):
        blk, _ = _extract_tag_block(dom_only, em.group(1), em.start())
        for im in re.finditer(r"<(p|li)\b[^>]*>(.*?)</\1>", blk, flags=re.S | re.I):
            _add("ABSTRACT", _clean_claim_text(im.group(2)))

    # 3. Optional explicit [data-claim-review] elements (conclusion, figure captions, or key claim blocks)
    for cm in re.finditer(r"<([a-zA-Z0-9]+)\b[^>]*\bdata-claim-review\b[^>]*>", dom_only, flags=re.I):
        tag = cm.group(1).lower()
        blk, _ = _extract_tag_block(dom_only, tag, cm.start())
        if tag in ("p", "li", "figcaption"):
            _add("CLAIM", _clean_claim_text(blk))
        else:
            trimmed = _strip_div_by_class(blk, r"audit-grid|sources-box|transfer-grid|table-wrap|lab-box")
            trimmed = re.sub(r"<details\b.*?</details>", " ", trimmed, flags=re.S | re.I)
            items = list(re.finditer(r"<(p|li|figcaption)\b[^>]*>(.*?)</\1>", trimmed, flags=re.S | re.I))
            if items:
                for im in items:
                    _add("CLAIM", _clean_claim_text(im.group(2)))
            else:
                _add("CLAIM", _clean_claim_text(trimmed))

    # 4. Auto-located Conclusion section paragraphs (backward-compatible with pages without data-claim-review)
    concl_heading_re = re.compile(r"结论|总结|结语|展望|conclusion|concluding|takeaway", flags=re.I)
    preferred_items: list[str] = []
    fallback_items: list[str] = []
    pos = 0
    sec_re = re.compile(r"<section\b[^>]*>", flags=re.I)
    while True:
        sm = sec_re.search(dom_only, pos)
        if not sm:
            break
        sblk, end = _extract_tag_block(dom_only, "section", sm.start())
        pos = end
        open_tag = sm.group(0)
        if re.search(r'\bhero-card\b', open_tag, flags=re.I) or re.search(r'\bexec-summary\b', sblk, flags=re.I):
            continue
        cleaned = _strip_div_by_class(sblk, r"audit-grid|sources-box|transfer-grid|table-wrap|lab-box|aside-note")
        cleaned = re.sub(r"<(?:details|figure|table)\b.*?</(?:details|figure|table)>", " ", cleaned, flags=re.S | re.I)
        # Keep prose before a Limitations/Scope subheading inside a combined Closing section
        lim_split = re.split(
            r"<h[23]\b[^>]*>[^<]*(?:局限|边界|限制|limitations?|scope\s+boundar|caveats?)[^<]*</h[23]>",
            cleaned,
            maxsplit=1,
            flags=re.I,
        )
        lead_prose = lim_split[0]
        ps = [_clean_claim_text(m.group(2)) for m in re.finditer(r"<(p|li)\b[^>]*>(.*?)</\1>", lead_prose, flags=re.S | re.I)]
        ps = [p for p in ps if p]
        if not ps:
            continue
        head_m = re.search(r"<h[23]\b[^>]*>(.*?)</h[23]>", sblk, flags=re.S | re.I)
        head_txt = _clean_claim_text(head_m.group(1)) if head_m else ""
        if concl_heading_re.search(head_txt):
            preferred_items = ps
        else:
            fallback_items = ps

    for ptxt in (preferred_items or fallback_items):
        _add("CONCLUSION", ptxt)

    return lines


def _audit_equation_symbols(dom_only: str) -> tuple[list[str], list[str]]:
    """Audit (1) KaTeX consistency in data-sym-table and (2) undefined symbols in .eq-box."""
    warns: list[str] = []
    # 1. Inspect <table data-sym-table> (ONLY col 0 + data-sym-def count as defined symbols!)
    global_syms: set[str] = set()
    sym_table_matches = list(re.finditer(r"<table\b[^>]*\bdata-sym-table\b[^>]*>.*?</table>", dom_only, flags=re.S | re.I))
    has_disp_math = bool(re.search(r"\$\$.+?\$\$", dom_only, flags=re.S))
    for tm in sym_table_matches:
        tbl_html = tm.group(0)
        rows = re.findall(r"<tr\b([^>]*)>(.*?)</tr>", tbl_html, flags=re.S | re.I)
        col0_total = 0
        col0_katex = 0
        for rattrs, rbody in rows:
            tds = re.findall(r"<td\b[^>]*>(.*?)</td>", rbody, flags=re.S | re.I)
            if not tds:
                continue
            col0_total += 1
            c0 = tds[0]
            if "$" in c0:
                col0_katex += 1
            for part in re.split(r"[,，、;]", c0):
                lhs = re.split(r"[=∈:]", part)[0]
                nk = _norm_sym_token(lhs)
                if nk:
                    global_syms.add(nk)
                for _, sk in _extract_latex_symbols(lhs):
                    global_syms.add(sk)
            dm = re.search(r'data-sym-def="([^"]+)"', rattrs)
            if dm:
                for tok in re.split(r"[,，\s]+", dm.group(1)):
                    nk = _norm_sym_token(tok)
                    if nk:
                        global_syms.add(nk)
        if has_disp_math and col0_total >= 3 and col0_katex < col0_total * 0.5:
            warns.append(
                f"Symbol table col 0 uses plain text/HTML instead of KaTeX $...$ ({col0_katex}/{col0_total} rows); "
                f"write symbols in $...$ matching equations so hover cards and typography stay aligned."
            )

    # 2. Audit each .eq-box against global symbol table + local .eq-note + immediately adjacent prose
    missing_by_eq: list[str] = []
    for em in re.finditer(r'<div\b[^>]*class="[^"]*\beq-box\b[^"]*"[^>]*>', dom_only, flags=re.I):
        block, end_pos = _extract_div_block(dom_only, em.start())
        id_m = re.search(r'\bid="([^"]+)"', em.group(0))
        eq_id = id_m.group(1) if id_m else f"eq@{em.start()}"

        note_m = re.search(r'<div\b[^>]*class="[^"]*\beq-note\b[^"]*"[^>]*>', block, flags=re.I)
        note_html = ""
        formula_html = block
        if note_m:
            note_html, _ = _extract_div_block(block, note_m.start())
            formula_html = block.replace(note_html, " ")
        formula_html = re.sub(r'<div\b[^>]*class="[^"]*\beq-label\b[^"]*"[^>]*>.*?</div>', " ", formula_html, flags=re.S | re.I)

        eq_maths = re.findall(r"\$\$(.+?)\$\$", formula_html, flags=re.S)
        if not eq_maths:
            continue

        # Local prose context: .eq-note + immediately preceding/following <p> only (never bleed from neighboring .eq-box $$)
        prev_slice = dom_only[max(0, em.start() - 1200) : em.start()]
        prev_ps = list(re.finditer(r"<p\b[^>]*>.*?</p>", prev_slice, flags=re.S | re.I))
        prev_ctx = prev_ps[-1].group(0) if prev_ps and "<div" not in prev_slice[prev_ps[-1].end() :] else ""
        next_slice = dom_only[end_pos : min(len(dom_only), end_pos + 1200)]
        next_m = re.match(r"\s*(<p\b[^>]*>.*?</p>)", next_slice, flags=re.S | re.I)
        next_ctx = next_m.group(1) if next_m else ""
        local_raw = re.sub(r"\$\$.+?\$\$", " ", note_html + "\n" + prev_ctx + "\n" + next_ctx, flags=re.S)
        local_plain = re.sub(r"<sub[^>]*>(.*?)</sub>", r"_\1", local_raw, flags=re.I | re.S)
        local_plain = re.sub(r"<sup[^>]*>(.*?)</sup>", r"^\1", local_plain, flags=re.I | re.S)
        local_plain = re.sub(r"<[^>]+>", " ", local_plain)
        local_syms: set[str] = set()
        for m_in in re.findall(r"\$([^$\n]+?)\$", local_raw):
            for _, sk in _extract_latex_symbols(m_in):
                local_syms.add(sk)
        for tok in re.findall(r"[A-Za-z\u0370-\u03ff∥⊥][A-Za-z0-9_^\u0302\u0304₀-₉₊₋\u0370-\u03ff∥⊥*±]*", local_plain):
            nk = _norm_sym_token(tok)
            if nk:
                local_syms.add(nk)
                # Expand r_± -> r_+ and r_-
                if "±" in nk:
                    local_syms.add(nk.replace("±", "+"))
                    local_syms.add(nk.replace("±", "-"))

        eq_missing: list[str] = []
        seen_miss: set[str] = set()
        for math_expr in eq_maths:
            for raw_sym, nk in _extract_latex_symbols(math_expr, skip_lhs_def=True):
                if nk in global_syms or nk in local_syms:
                    continue
                base_nk = re.sub(r"[*′']+$", "", nk)
                if base_nk and (base_nk in global_syms or base_nk in local_syms):
                    continue
                # Skip indexed vector components like q_i, k_i when vector q/k is locally introduced
                if len(nk) == 2 and nk[1] in ("i", "j", "t") and nk[0] in local_syms:
                    continue
                if nk not in seen_miss:
                    seen_miss.add(nk)
                    eq_missing.append(raw_sym)
        if eq_missing:
            missing_by_eq.append(f"{eq_id}({', '.join(eq_missing[:6])})")

    if missing_by_eq:
        warns.append(
            f"Equation symbol coverage — symbol(s) in .eq-box not found in data-sym-table or adjacent .eq-note/prose "
            f"(unpack locally or add to symbol table): {'; '.join(missing_by_eq[:8])}"
            + (f" (+{len(missing_by_eq) - 8} more)" if len(missing_by_eq) > 8 else "")
        )
    return warns, missing_by_eq


def main() -> None:
    ap = argparse.ArgumentParser(description="Run static QA on a paper-deep-reader HTML output.")
    ap.add_argument("html", help="Path to standalone HTML file.")
    ap.add_argument("--strict-cliches", action="store_true", help="Fail on AI-cliche warnings too.")
    ap.add_argument(
        "--inventory",
        help="Optional path to source_inventory.json from extract_pdf.py to audit data-src coverage (WARN only).",
    )
    ap.add_argument(
        "--claim-check",
        action="store_true",
        help="Echo rendered KPI, abstract, conclusion, and optional data-claim-review blocks for source verification (read-only).",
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
        if re.search(r"<img\b", block, flags=re.I) and not re.search(r'\bfig-guide\b', block):
            cap_m = re.search(r"<figcaption\b[^>]*>(.*?)</figcaption>", block, flags=re.S | re.I)
            cap_plain = re.sub(r"<[^>]+>", " ", cap_m.group(1)).strip() if cap_m else ""
            cap_sub = re.sub(
                r"^(?:(?:原文|附录|补充材料)?图\s*[A-Za-z0-9.-]+|(?:Supplementary\s+|Extended\s+Data\s+)?Fig(?:ure|\.)\s*[A-Za-z0-9.-]+)",
                "",
                cap_plain,
                flags=re.I,
            )
            cap_sub = re.sub(
                r"(?:原文|论文|主文|附录|补充材料)?\s*第\s*\d+(?:\s*[-–—]\s*\d+)?\s*页|\bp{1,2}\.?\s*\d+(?:\s*[-–—]\s*\d+)?",
                "",
                cap_sub,
                flags=re.I,
            )
            cap_sub = re.sub(r"[\s.,;:·—–\-。，；：、（）()\[\]]+", "", cap_sub)
            cjk_len = len(re.findall(r"[\u4e00-\u9fff]", cap_sub))
            if cjk_len < 8 and len(cap_sub) < 20:
                fid_m = re.search(r'\bid="([^"]+)"', block)
                flabel = f"#{fid_m.group(1)}" if fid_m else f"#{idx}"
                warnings.append(
                    f"Cropped source figure {flabel} has neither .fig-guide nor a substantive <figcaption> "
                    f"(add .fig-guide for labels/flow/visual encodings, or write a brief explanatory <figcaption>)."
                )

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

    # 6c. Symbol hover integrity & equation symbol coverage audit
    sym_refs = set(re.findall(r'\bdata-sym="([^"]+)"', prose))
    if sym_refs:
        has_sym_table = bool(re.search(r'\bdata-sym-table\b|\bdata-sym-def=', text))
        for tag_m in re.finditer(r'<[^>]*\bdata-sym="([^"]+)"[^>]*>', prose):
            tag = tag_m.group(0)
            if not has_sym_table and "data-sym-tip=" not in tag:
                warnings.append(f"Symbol ref data-sym=\"{tag_m.group(1)}\" has no data-sym-table/data-sym-def or data-sym-tip.")
                break
    sym_warns, _ = _audit_equation_symbols(dom_only)
    warnings.extend(sym_warns)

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

    if args.claim_check:
        claims = _extract_claim_check_lines(dom_only)
        print("CLAIM_CHECK (verify numbers, comparators & essential scope/conditions directly against the source paper):")
        for cl in claims:
            print(f"  {cl}")

    if errors:
        sys.exit(1)
    print("QA_STATIC_PASSED")


if __name__ == "__main__":
    main()
