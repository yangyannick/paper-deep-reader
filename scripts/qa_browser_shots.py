#!/usr/bin/env python3
"""Cross-platform Headless Chrome / Chromium / Edge visual QA slicer & DOM geometric auditor (v2.3.1).

Checks automatically during the headless DOM pass (inspired by visual-explainer's look.mjs):
  1. Runtime JavaScript errors & unhandled promise rejections
  2. Horizontal page overflow (scrollWidth > innerWidth)
  3. Broken <img> elements (naturalWidth === 0)
  4. KaTeX render count & .katex-error spans
  5. Hand-drawn (.diag-svg) & interactive (.lab-box) SVG geometry (initial + post-interaction):
     - Overlapping text labels (ink-box trimmed 22% top/bottom to avoid false positives)
     - Clipped text extending outside the SVG bounding box
     - Unreadably tiny rendered text (< 7.8px)
  6. Scoped interactive .lab-box smoke test + HTML DOM integrity audit after every state change:
     - Unescaped angle-bracket tokens parsed as HTMLUnknownElement (e.g., <T>, <tag>)
     - Blank visible <button> or non-corner <th> elements
     - Clipped text inside fixed-width buttons/headers
  7. Automatic stitched `lab_states.png` preview of non-default discrete modes (when present)

Usage:
  python scripts/qa_browser_shots.py --html output/paper.html --out workdir/qa_shots --width 1440
"""
import argparse
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image, ImageChops

AUDIT_PROBE_JS = r"""
<style data-pdr-qa-probe>body *{content-visibility:visible!important;}</style>
<script data-pdr-qa-probe>
(function() {
  var errs = [];
  window.addEventListener('error', function(e) {
    errs.push((e && e.message) ? String(e.message) : 'Script error');
  });
  window.addEventListener('unhandledrejection', function(e) {
    errs.push('PromiseRejection: ' + String(e && e.reason || 'unknown'));
  });
  function runAudit() {
    var report = {
      js_errors: errs.slice(0, 8),
      overflow_px: Math.max(0, Math.round(document.documentElement.scrollWidth - window.innerWidth)),
      overflow_culprit: '',
      broken_imgs: [],
      katex_spans: document.querySelectorAll('.katex').length,
      katex_errors: document.querySelectorAll('.katex-error').length,
      scroll_height: Math.max(
        document.documentElement.scrollHeight || 0,
        document.body ? document.body.scrollHeight : 0
      ),
      svg_overlaps: [],
      svg_clipped: [],
      svg_tiny_text: [],
      lab_dom_issues: [],
      lab_dom_warns: [],
      lab_smoke_actions: 0,
      lab_smoke_errors: [],
      alt_rounds: []
    };
    if (report.overflow_px > 2) {
      var vw = window.innerWidth;
      var els = document.querySelectorAll('body *');
      for (var i = 0; i < els.length; i++) {
        var r = els[i].getBoundingClientRect();
        if (r.right > vw + 4 && r.width > 0 && r.height > 0) {
          var tag = els[i].tagName.toLowerCase();
          var cls = (typeof els[i].className === 'string' && els[i].className.trim())
            ? '.' + els[i].className.trim().split(/\s+/).slice(0, 2).join('.')
            : '';
          report.overflow_culprit = tag + (els[i].id ? '#' + els[i].id : '') + cls + ' (+' + Math.round(r.right - vw) + 'px)';
          break;
        }
      }
    }
    var imgs = document.querySelectorAll('img');
    for (var j = 0; j < imgs.length; j++) {
      if (imgs[j].complete && imgs[j].naturalWidth === 0) {
        report.broken_imgs.push(imgs[j].getAttribute('alt') || (imgs[j].getAttribute('src') || '').slice(0, 48));
      }
    }
    // Audit hand-drawn semantic diagrams (.diag-svg) & interactive widget SVGs (.lab-box svg)
    // (Matplotlib chart SVGs inside .fig-svg-wrap without .diag-svg are inspected directly as PNGs)
    var seenOverlaps = new Set(), seenClipped = new Set(), seenTiny = new Set();
    function auditSvgs(phaseTag) {
      var svgs = document.querySelectorAll('main svg.diag-svg, .article-main svg.diag-svg, figure svg.diag-svg, .lab-box svg');
      var seenSvgs = new Set();
      for (var s = 0; s < svgs.length; s++) {
        var svg = svgs[s];
        if (seenSvgs.has(svg)) continue;
        seenSvgs.add(svg);
        var sr = svg.getBoundingClientRect();
        if (sr.width < 40 || sr.height < 24) continue;
        var texts = Array.from(svg.querySelectorAll('text')).filter(function(t) {
          if (!t.textContent || !t.textContent.trim()) return false;
          if (t.closest('defs, clipPath, marker, symbol, .is-view-hidden')) return false;
          var cs = getComputedStyle(t);
          if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return false;
          var b = t.getBoundingClientRect();
          return b.width > 1 && b.height > 1;
        });
        if (!texts.length) continue;

        var fig = svg.closest('figure');
        var labBox = svg.closest('.lab-box');
        var figTitle = (fig && fig.querySelector('.fig-title'))
          ? fig.querySelector('.fig-title').textContent.trim().slice(0, 32)
          : ((labBox && labBox.querySelector('.lab-title'))
            ? labBox.querySelector('.lab-title').textContent.trim().slice(0, 32)
            : ('SVG#' + (s + 1)));

        var boxes = [];
        for (var k = 0; k < texts.length; k++) {
          var t = texts[k];
          var txt = t.textContent.replace(/\s+/g, ' ').trim().slice(0, 26);
          var cs = getComputedStyle(t);
          var m = t.getScreenCTM ? t.getScreenCTM() : null;
          var scale = m ? Math.hypot(m.a, m.b) : 1;
          var px = parseFloat(cs.fontSize) * (scale > 0 ? scale : 1);
          if (px > 0 && px < 7.8 && report.svg_tiny_text.length < 6) {
            var tk = figTitle + ':' + txt;
            if (!seenTiny.has(tk)) {
              seenTiny.add(tk);
              report.svg_tiny_text.push(figTitle + phaseTag + ': "' + txt + '" (' + px.toFixed(1) + 'px)');
            }
          }
          var br = t.getBoundingClientRect();
          if (sr.width > 20 && (br.left < sr.left - 6 || br.right > sr.right + 6 || br.top < sr.top - 6 || br.bottom > sr.bottom + 6)) {
            if (report.svg_clipped.length < 6) {
              var ck = figTitle + ':' + txt;
              if (!seenClipped.has(ck)) {
                seenClipped.add(ck);
                report.svg_clipped.push(figTitle + phaseTag + ': "' + txt + '" extends outside SVG box');
              }
            }
          }
          // Trim 22% em-box vertical padding (matches visual-explainer look.mjs) to avoid false overlaps
          var dy = br.height * 0.22;
          boxes.push({
            txt: txt,
            l: br.left + 1,
            r: br.right - 1,
            t: br.top + dy,
            b: br.bottom - dy
          });
        }
        for (var a = 0; a < boxes.length; a++) {
          for (var b = a + 1; b < boxes.length; b++) {
            var A = boxes[a], B = boxes[b];
            var ow = Math.min(A.r, B.r) - Math.max(A.l, B.l);
            var oh = Math.min(A.b, B.b) - Math.max(A.t, B.t);
            if (ow > 2 && oh > 2) {
              if (report.svg_overlaps.length < 6) {
                var ok = figTitle + ':' + A.txt + '|' + B.txt;
                if (!seenOverlaps.has(ok)) {
                  seenOverlaps.add(ok);
                  report.svg_overlaps.push(figTitle + phaseTag + ': "' + A.txt + '" overlaps "' + B.txt + '"');
                }
              }
            }
          }
        }
      }
    }
    var seenDomIssues = new Set(), seenDomWarns = new Set();
    function auditLabDom(lab, labLabel, phaseTag) {
      var unknownEl = typeof HTMLUnknownElement !== 'undefined' ? HTMLUnknownElement : null;
      if (unknownEl) {
        var allNodes = lab.querySelectorAll('*');
        for (var ui = 0; ui < allNodes.length; ui++) {
          var nd = allNodes[ui];
          if (nd instanceof unknownEl) {
            var ukey = labLabel + ':unk:' + nd.tagName;
            if (!seenDomIssues.has(ukey) && report.lab_dom_issues.length < 8) {
              seenDomIssues.add(ukey);
              report.lab_dom_issues.push(labLabel + phaseTag + ': unknown HTML tag <' + nd.tagName.toLowerCase() + '> (unescaped angle brackets in innerHTML?)');
            }
          }
        }
      }
      var controls = lab.querySelectorAll('button, th');
      for (var ci = 0; ci < controls.length; ci++) {
        var el = controls[ci];
        if (el.hidden) continue;
        var cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) continue;
        var r = el.getBoundingClientRect();
        if (r.width < 4 || r.height < 4) continue;
        var txt = (el.textContent || '').replace(/\u00a0/g, ' ').trim();
        var hasMedia = !!el.querySelector('svg, img, canvas, input');
        var hasAria = !!(el.getAttribute('aria-label') || '').trim();
        var bef = (getComputedStyle(el, '::before').content || 'none').replace(/^["']|["']$/g, '').trim();
        var aft = (getComputedStyle(el, '::after').content || 'none').replace(/^["']|["']$/g, '').trim();
        var hasPseudo = (bef && bef !== 'none' && bef !== 'normal') || (aft && aft !== 'none' && aft !== 'normal');
        if (!txt && !hasMedia && !hasAria && !hasPseudo) {
          var tag = el.tagName.toLowerCase();
          var isBlankCorner = (tag === 'th' && el.cellIndex === 0 && el.parentElement && el.parentElement.rowIndex === 0 && el.children.length === 0);
          if (!isBlankCorner) {
            var bkey = labLabel + ':blank:' + tag + ':' + (el.cellIndex || 0);
            if (!seenDomIssues.has(bkey) && report.lab_dom_issues.length < 8) {
              seenDomIssues.add(bkey);
              report.lab_dom_issues.push(labLabel + phaseTag + ': blank visible <' + tag + '> (missing text or unescaped tag?)');
            }
          }
        } else if (txt && (cs.overflowX === 'hidden' || cs.overflowX === 'clip') && el.scrollWidth > el.clientWidth + 6) {
          var ckey = labLabel + ':clip:' + txt.slice(0, 18);
          if (!seenDomWarns.has(ckey) && report.lab_dom_warns.length < 6) {
            seenDomWarns.add(ckey);
            report.lab_dom_warns.push(labLabel + phaseTag + ': clipped <' + el.tagName.toLowerCase() + '> text "' + txt.slice(0, 24) + '"');
          }
        }
      }
    }

    auditSvgs('');
    // Scoped interactive smoke test strictly inside .lab-box (never touches lightbox, copy/CSV, or nav jumps)
    var skipBtnRe = /copy|clipboard|download|export|print|复制|导出|下载/i;
    var skipModeRe = /copy|clipboard|download|export|print|reset|clear|play|pause|replay|step|prev|next|复制|导出|下载|重置|清空|播放|暂停|上一步|下一步/i;
    var preSmokeErrs = errs.length;
    var labs = document.querySelectorAll('.lab-box');
    var round1 = [], round2 = [];
    for (var pl = 0; pl < labs.length; pl++) {
      var plab = labs[pl];
      var plabel = (plab.id || ('lab#' + (pl + 1)));
      auditLabDom(plab, plabel, '');
      // Plan up to 2 non-default discrete mode previews per .lab-box (from .lab-seg / tablist groups)
      var allLabBtns = Array.from(plab.querySelectorAll('button'));
      var segGroups = Array.from(plab.querySelectorAll('.lab-seg, [role="tablist"]'));
      var picked = [];
      for (var gi = 0; gi < segGroups.length && picked.length < 2; gi++) {
        var gBtns = Array.from(segGroups[gi].querySelectorAll('button:not([disabled]), [role="tab"]:not([disabled])'));
        if (gBtns.length < 2) continue;
        for (var gb = 0; gb < gBtns.length && picked.length < 2; gb++) {
          var cand = gBtns[gb];
          var isDef = cand.classList.contains('is-active') || cand.classList.contains('active') || cand.getAttribute('aria-selected') === 'true' || cand.getAttribute('aria-pressed') === 'true';
          if (isDef) continue;
          var ctxt = (cand.textContent || '').replace(/\s+/g, ' ').trim();
          if (!ctxt || skipModeRe.test(ctxt)) continue;
          var bIdx = allLabBtns.indexOf(cand);
          if (bIdx >= 0) picked.push({ labIdx: pl, labId: plabel, btnIdx: bIdx, label: ctxt.slice(0, 36) });
        }
      }
      if (picked.length >= 1) round1.push(picked[0]);
      if (picked.length >= 2) round2.push(picked[1]);
    }
    if (round1.length) report.alt_rounds.push(round1);
    if (round2.length) report.alt_rounds.push(round2);

    var exercised = 0;
    for (var li = 0; li < labs.length && exercised < 48; li++) {
      var lab = labs[li];
      var labLabel = (lab.id || ('lab#' + (li + 1)));
      var btns = lab.querySelectorAll('button:not([disabled]):not([data-zoom-btn]):not([data-jump])');
      for (var bi = 0; bi < btns.length && exercised < 48; bi++) {
        var btn = btns[bi];
        var btxt = ((btn.textContent || '') + ' ' + (btn.getAttribute('aria-label') || '')).trim();
        if (skipBtnRe.test(btxt)) continue;
        try {
          btn.click();
          exercised++;
          var tagStr = ' [after "' + (btxt.slice(0, 18) || ('btn#' + bi)) + '"]';
          auditLabDom(lab, labLabel, tagStr);
          if (btn.closest('.lab-seg, [role="tablist"]')) auditSvgs(tagStr);
        }
        catch (ex) { report.lab_smoke_errors.push(labLabel + ' button("' + btxt.slice(0, 24) + '"): ' + String(ex)); }
      }
      var sliders = lab.querySelectorAll('input[type="range"]:not([disabled])');
      for (var ri = 0; ri < sliders.length && exercised < 48; ri++) {
        var sl = sliders[ri];
        var mn = parseFloat(sl.min || '0'), mx = parseFloat(sl.max || '100'), cur = parseFloat(sl.value || '0');
        var step = parseFloat(sl.step || '1') || 1;
        var nextVal = (cur + step <= mx) ? (cur + step) : (cur - step >= mn ? (cur - step) : mx);
        try {
          sl.value = String(nextVal);
          sl.dispatchEvent(new Event('input', { bubbles: true }));
          sl.dispatchEvent(new Event('change', { bubbles: true }));
          exercised++;
          auditLabDom(lab, labLabel, ' [after slider]');
        } catch (ex) {
          report.lab_smoke_errors.push(labLabel + ' range(' + (sl.id || ri) + '): ' + String(ex));
        }
      }
      var selects = lab.querySelectorAll('select:not([disabled])');
      for (var si = 0; si < selects.length && exercised < 48; si++) {
        var sel = selects[si];
        if (sel.options && sel.options.length > 1) {
          try {
            sel.selectedIndex = (sel.selectedIndex + 1) % sel.options.length;
            sel.dispatchEvent(new Event('change', { bubbles: true }));
            exercised++;
            auditLabDom(lab, labLabel, ' [after select]');
          } catch (ex) {
            report.lab_smoke_errors.push(labLabel + ' select(' + (sel.id || si) + '): ' + String(ex));
          }
        }
      }
    }
    report.lab_smoke_actions = exercised;
    setTimeout(function() {
      if (exercised > 0) {
        auditSvgs(' [after interaction]');
      }
      if (errs.length > preSmokeErrs) {
        var extra = errs.slice(preSmokeErrs, preSmokeErrs + 8);
        for (var ei = 0; ei < extra.length; ei++) {
          if (report.lab_smoke_errors.length < 8) report.lab_smoke_errors.push(extra[ei]);
        }
      }
      document.documentElement.dataset.pdrQaReport = JSON.stringify(report);
    }, 60);
  }
  window.addEventListener('load', function() { setTimeout(runAudit, 180); });
})();
</script>
"""


ALT_STATE_SHOT_TEMPLATE = r"""
<style data-pdr-alt-css>
*,*::before,*::after{transition:none!important;animation:none!important;}
body *{content-visibility:visible!important;}
html.pdr-alt-mode .masthead,html.pdr-alt-mode .sidebar,html.pdr-alt-mode .margin-rail,html.pdr-alt-mode #scroll-progress{display:none!important;}
html.pdr-alt-mode .page-shell{display:block!important;max-width:860px!important;margin:0 auto!important;padding:16px 20px!important;}
html.pdr-alt-mode .article-main{max-width:820px!important;margin:0 auto!important;}
html.pdr-alt-mode section{margin-top:0!important;}
.pdr-alt-tag{margin:-0.35rem 0 0.65rem;padding:0.24rem 0.6rem;border-radius:6px;background:var(--teal-soft);border:1px solid var(--teal-border);color:var(--teal-deep);font-family:var(--font-mono);font-size:0.74rem;font-weight:700;}
</style>
<script data-pdr-alt-js>
(function() {
  var targets = __ALT_TARGETS__;
  window.addEventListener('load', function() {
    setTimeout(function() {
      var labs = document.querySelectorAll('.lab-box');
      var kept = [];
      for (var i = 0; i < targets.length; i++) {
        var t = targets[i];
        var lab = labs[t.labIdx];
        if (!lab) continue;
        var btn = lab.querySelectorAll('button')[t.btnIdx];
        if (btn) { try { btn.click(); } catch (e) {} }
        var tag = document.createElement('div');
        tag.className = 'pdr-alt-tag';
        tag.textContent = t.labId + ' \u2192 ' + t.label;
        lab.insertBefore(tag, lab.firstChild);
        kept.push(lab);
      }
      if (!kept.length) return;
      document.documentElement.classList.add('pdr-alt-mode');
      var keepSet = new Set();
      kept.forEach(function(el) {
        var p = el;
        while (p && p !== document.body) {
          keepSet.add(p);
          p = p.parentElement;
        }
      });
      keepSet.forEach(function(p) {
        if (!p.parentElement) return;
        Array.from(p.parentElement.children).forEach(function(ch) {
          if (!keepSet.has(ch) && ch.tagName !== 'SCRIPT' && ch.tagName !== 'STYLE') {
            ch.style.setProperty('display', 'none', 'important');
          }
        });
      });
    }, 180);
  });
})();
</script>
"""


def find_browser() -> str | None:
    candidates = [
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("chrome"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Capture 1440px full-page slices & run DOM geometric audit.")
    ap.add_argument("html_pos", nargs="?", help="Optional positional path to standalone HTML file.")
    ap.add_argument("out_pos", nargs="?", help="Optional positional directory to write QA PNG slices.")
    ap.add_argument("--html", dest="html_opt", help="Path to standalone HTML file.")
    ap.add_argument("--out", dest="out_opt", help="Directory to write QA PNG slices.")
    ap.add_argument("--width", type=int, default=1440, help="Viewport width (default: 1440).")
    ap.add_argument(
        "--max-height",
        type=int,
        default=0,
        help="Capture canvas height in px (default: 0 = auto-fit full page scrollHeight up to 28000px).",
    )
    ap.add_argument("--slice-height", type=int, default=2500, help="Per-slice height in px (default: 2500).")
    ap.add_argument("--wait-ms", type=int, default=8000, help="CDN KaTeX warmup budget in ms (default: 8000).")
    ap.add_argument("--skip-katex-check", action="store_true", help="Skip KaTeX CDN render check.")
    ap.add_argument("--skip-audit", action="store_true", help="Skip headless DOM geometric & JS runtime audit.")
    ap.add_argument("--skip-lab-states", action="store_true", help="Skip stitched lab_states.png preview of non-default modes.")
    args = ap.parse_args()

    html_arg = args.html_opt or args.html_pos
    out_arg = args.out_opt or args.out_pos
    if not html_arg or not out_arg:
        ap.error("provide --html HTML --out OUT (or positional HTML OUT)")

    browser = find_browser()
    if not browser:
        print("QA_BROWSER_SKIPPED: No local Chrome, Chromium, or Edge executable found.")
        sys.exit(0)

    html_path = Path(html_arg).expanduser().resolve()
    out_dir = Path(out_arg).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    url = html_path.as_uri()
    full_png = out_dir / "full_page.png"
    profile_dir = out_dir / "_chrome_profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    probe_html = out_dir / "_qa_probe.html"
    alt_html = out_dir / "_qa_alt_state.html"
    alt_tmp_pngs: list[Path] = []
    base_flags = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-crash-reporter",
        "--disable-background-networking",
        f"--user-data-dir={profile_dir}",
    ]

    try:
        src_txt = html_path.read_text(encoding="utf-8", errors="ignore")
        is_offline_katex = "data-katex-offline" in src_txt
        prose_only = re.sub(
            r"<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<pre\b.*?</pre>|<code\b.*?</code>",
            "",
            src_txt,
            flags=re.S,
        )
        has_math = bool(re.search(r"\$\$[^$]+\$\$|\$[^$\n]+\$", prose_only))

        katex_note = ""
        smoke_note = ""
        states_note = ""
        audit_issues: list[str] = []
        audit_warns: list[str] = []
        detected_height = 0
        alt_rounds: list[list[dict]] = []

        # 1. Automated DOM Geometric & Runtime Audit (also warms CDN KaTeX cache before screenshot!)
        if not args.skip_audit:
            base_href = html_path.parent.as_uri().rstrip("/") + "/"
            probe_inject = f'<base href="{html_lib.escape(base_href, quote=True)}">' + AUDIT_PROBE_JS
            if re.search(r"<head\b[^>]*>", src_txt, flags=re.I):
                probed = re.sub(
                    r"(<head\b[^>]*>)",
                    lambda m: m.group(1) + probe_inject,
                    src_txt,
                    count=1,
                    flags=re.I,
                )
            else:
                probed = probe_inject + src_txt
            probe_html.write_text(probed, encoding="utf-8")
            audit_budget = 2200 if (is_offline_katex or not has_math) else args.wait_ms
            dom_cmd = [
                *base_flags,
                f"--window-size={args.width},2600",
                f"--virtual-time-budget={audit_budget}",
                "--dump-dom",
                probe_html.as_uri(),
            ]
            try:
                dom_res = subprocess.run(
                    dom_cmd,
                    capture_output=True,
                    text=True,
                    timeout=50,
                    encoding="utf-8",
                    errors="replace",
                )
                dom_txt = dom_res.stdout or ""
                m = re.search(r'data-pdr-qa-report="([^"]+)"', dom_txt)
                if m:
                    rep = json.loads(html_lib.unescape(m.group(1)))
                    detected_height = int(rep.get("scroll_height") or 0)
                    for je in rep.get("js_errors", []):
                        audit_issues.append(f"JS runtime error: {je}")
                    if rep.get("overflow_px", 0) > 2:
                        audit_issues.append(
                            f"Horizontal overflow +{rep['overflow_px']}px ({rep.get('overflow_culprit', '')})"
                        )
                    for bi in rep.get("broken_imgs", []):
                        audit_issues.append(f"Broken <img> (naturalWidth=0): {bi}")
                    for ov in rep.get("svg_overlaps", []):
                        audit_issues.append(f"SVG text overlap: {ov}")
                    for cl in rep.get("svg_clipped", []):
                        audit_warns.append(f"SVG text clipped: {cl}")
                    for tn in rep.get("svg_tiny_text", []):
                        audit_warns.append(f"SVG tiny label (<7.8px): {tn}")
                    for se in rep.get("lab_smoke_errors", []):
                        audit_issues.append(f"Lab smoke error: {se}")
                    for di in rep.get("lab_dom_issues", []):
                        audit_issues.append(f"Lab DOM defect: {di}")
                    for dw in rep.get("lab_dom_warns", []):
                        audit_warns.append(f"Lab DOM warn: {dw}")
                    alt_rounds = rep.get("alt_rounds") or []
                    lab_acts = int(rep.get("lab_smoke_actions") or 0)
                    if lab_acts > 0:
                        smoke_note = f" | lab_smoke={lab_acts}"
                    if rep.get("katex_errors", 0) > 0:
                        audit_issues.append(f"KaTeX render errors (.katex-error): {rep['katex_errors']}")
                    k_spans = rep.get("katex_spans", 0)
                    if has_math and not args.skip_katex_check:
                        if k_spans == 0:
                            audit_warns.append(
                                "KATEX_CDN_TIMEOUT (0 rendered spans — check network/proxy, use --offline-katex, or increase --wait-ms)"
                            )
                        else:
                            katex_note = f" | katex_spans={k_spans}" + ("(offline)" if is_offline_katex else "")
                else:
                    audit_warns.append("DOM audit probe did not finish within budget")
            except Exception as exc:
                audit_warns.append(f"DOM audit skipped: {exc}")

        # 2. Capture full-page 1440px screenshot using the same warmed profile
        if args.max_height > 0:
            capture_height = args.max_height
        elif detected_height > 0:
            capture_height = min(max(detected_height + 160, 2500), 28000)
        else:
            capture_height = 22000
        shot_budget = 2200 if (is_offline_katex or not has_math) else (2800 if not args.skip_audit else args.wait_ms)
        cmd = [
            *base_flags,
            f"--virtual-time-budget={shot_budget}",
            "--hide-scrollbars",
            f"--window-size={args.width},{capture_height}",
            f"--screenshot={full_png}",
            url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not full_png.exists():
            print(f"QA_BROWSER_FAILED (exit={res.returncode}): {res.stderr[:400]}")
            sys.exit(1)

        img = Image.open(full_png)
        w, h = img.size
        saved = 0
        for idx, y0 in enumerate(range(0, h, args.slice_height), start=1):
            y1 = min(y0 + args.slice_height, h)
            crop = img.crop((0, y0, w, y1))
            lo, hi = crop.convert("L").getextrema()
            if lo == hi and idx > 1:
                break
            out_p = out_dir / f"panel_{idx:02d}.png"
            crop.save(out_p)
            saved += 1

        # 3. Capture stitched lab_states.png preview for non-default discrete interactive modes
        if alt_rounds and not args.skip_audit and not args.skip_lab_states:
            base_href = html_path.parent.as_uri().rstrip("/") + "/"
            round_crops: list[Image.Image] = []
            for r_idx, targets in enumerate(alt_rounds, start=1):
                alt_payload = json.dumps(targets, ensure_ascii=False).replace("</", "<\\/")
                alt_inject = (
                    f'<base href="{html_lib.escape(base_href, quote=True)}">'
                    + ALT_STATE_SHOT_TEMPLATE.replace("__ALT_TARGETS__", alt_payload)
                )
                if re.search(r"<head\b[^>]*>", src_txt, flags=re.I):
                    alt_doc = re.sub(
                        r"(<head\b[^>]*>)",
                        lambda m: m.group(1) + alt_inject,
                        src_txt,
                        count=1,
                        flags=re.I,
                    )
                else:
                    alt_doc = alt_inject + src_txt
                alt_html.write_text(alt_doc, encoding="utf-8")
                tmp_png = out_dir / f"_lab_alt_{r_idx}.png"
                alt_tmp_pngs.append(tmp_png)
                alt_h = min(max(len(targets) * 950 + 300, 1400), 4200)
                alt_cmd = [
                    *base_flags,
                    f"--virtual-time-budget={min(shot_budget, 2200)}",
                    "--hide-scrollbars",
                    f"--window-size={args.width},{alt_h}",
                    f"--screenshot={tmp_png}",
                    alt_html.as_uri(),
                ]
                alt_res = subprocess.run(alt_cmd, capture_output=True, text=True, timeout=45)
                if alt_res.returncode == 0 and tmp_png.exists():
                    with Image.open(tmp_png) as aimg:
                        rgb = aimg.convert("RGB")
                        bg_color = rgb.getpixel((4, 4))
                        bg = Image.new("RGB", rgb.size, bg_color)
                        bbox = ImageChops.difference(rgb, bg).getbbox()
                        if bbox:
                            pad = 22
                            x0 = max(0, bbox[0] - pad)
                            y0 = max(0, bbox[1] - pad)
                            x1 = min(rgb.width, bbox[2] + pad)
                            y1 = min(rgb.height, bbox[3] + pad)
                            round_crops.append(rgb.crop((x0, y0, x1, y1)).copy())

            if round_crops:
                max_w = max(im.width for im in round_crops)
                gap = 16
                total_h = sum(im.height for im in round_crops) + gap * (len(round_crops) - 1)
                bg_rgb = round_crops[0].getpixel((2, 2))
                stitched = Image.new("RGB", (max_w, total_h), bg_rgb)
                cy = 0
                for im in round_crops:
                    stitched.paste(im, ((max_w - im.width) // 2, cy))
                    cy += im.height + gap
                states_path = out_dir / "lab_states.png"
                stitched.save(states_path)
                n_states = sum(len(r) for r in alt_rounds)
                states_note = f" | lab_states={n_states}(lab_states.png)"

        audit_tag = (
            f" | audit=PASS"
            if (not args.skip_audit and not audit_issues)
            else (f" | audit={len(audit_issues)} issue(s)" if not args.skip_audit else "")
        )
        print(
            f"QA_BROWSER_OK | browser={os.path.basename(browser)} | height={h}px | slices={saved}{katex_note}{smoke_note}{states_note}{audit_tag} -> {out_dir}"
        )
        for wmsg in audit_warns:
            print(f"  WARN: {wmsg}")
        for imsg in audit_issues:
            print(f"  ISSUE: {imsg}")
    finally:
        probe_html.unlink(missing_ok=True)
        alt_html.unlink(missing_ok=True)
        for tp in alt_tmp_pngs:
            tp.unlink(missing_ok=True)
        for _ in range(4):
            shutil.rmtree(profile_dir, ignore_errors=True)
            if not profile_dir.exists():
                break
            time.sleep(0.3)


if __name__ == "__main__":
    main()
