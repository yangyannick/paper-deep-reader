#!/usr/bin/env python3
"""Zero-dependency paper fetcher for arXiv, Open-Access DOI, direct PDF URLs, and Zotero 7+ local API.

Uses only the Python standard library so external users need zero extra packages or MCP servers
to fetch arXiv preprints, legal Open-Access DOI PDFs, or local Zotero 7+ attachments.
Paywalled DOIs without a legal Open-Access PDF never fall back to unauthorized sources;
they save verified bibliographic metadata and exit with code 2 so the caller can supply a local PDF.

Usage:
  python scripts/fetch_paper.py --source <arXiv_ID> --out temp/task
  python scripts/fetch_paper.py --source https://arxiv.org/abs/<arXiv_ID> --out temp/task
  python scripts/fetch_paper.py --source <DOI> --out temp/task
  python scripts/fetch_paper.py --source "zotero://open-pdf/library/items/<KEY>?page=1" --out temp/task
  python scripts/fetch_paper.py --zotero-query "<paper title>" --out temp/task
  python scripts/fetch_paper.py --zotero-key <ITEM_OR_ATTACHMENT_KEY> --out temp/task
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

USER_AGENT = "paper-deep-reader/1.0 (+https://github.com/yangyannick/paper-deep-reader)"
ARXIV_NEW_RE = re.compile(r"^(?:arxiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)$", re.IGNORECASE)
ARXIV_OLD_RE = re.compile(r"^(?:arxiv:)?([a-z\-]+(?:\.[a-z\-]+)?/\d{7}(?:v\d+)?)$", re.IGNORECASE)
ARXIV_URL_RE = re.compile(
    r"https?://(?:www\.|export\.)?arxiv\.org/(?:abs|pdf|html)/([^?#]+?)(?:\.pdf)?$",
    re.IGNORECASE,
)
DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)


def http_get(url: str, accept: str = "*/*", timeout: int = 25) -> tuple[bytes, dict[str, str]]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": accept,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        headers = {k.lower(): v for k, v in resp.headers.items()}
        return data, headers


def http_get_json(url: str, timeout: int = 20) -> dict[str, Any] | list[Any] | None:
    try:
        data, _ = http_get(url, accept="application/json", timeout=timeout)
        return json.loads(data.decode("utf-8", errors="replace"))
    except Exception:
        return None


def is_valid_pdf_bytes(data: bytes) -> bool:
    if len(data) < 4096:
        return False
    # Allow minor leading whitespace/BOM before %PDF-
    return b"%PDF-" in data[:1024]


def download_pdf(url: str, dest: Path, timeout: int = 60, retries: int = 2) -> bool:
    for _ in range(max(1, retries)):
        try:
            data, _ = http_get(url, accept="application/pdf,*/*;q=0.8", timeout=timeout)
            if not is_valid_pdf_bytes(data):
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            return True
        except Exception:
            continue
    return False


def slugify(text: str, max_len: int = 64) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("._-")
    return (s[:max_len] or "paper").rstrip("._-")


def strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def detect_arxiv_id(raw: str) -> str | None:
    s = raw.strip()
    m = ARXIV_URL_RE.match(s)
    if m:
        return m.group(1).strip("/")
    m = ARXIV_NEW_RE.match(s)
    if m:
        return m.group(1)
    m = ARXIV_OLD_RE.match(s)
    if m:
        return m.group(1)
    return None


def detect_doi(raw: str) -> str | None:
    s = raw.strip()
    s = re.sub(r"^doi:\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.IGNORECASE)
    m = DOI_RE.search(s)
    if m:
        return m.group(1).rstrip(".,;)")
    return None


def fetch_arxiv_metadata(arxiv_id: str) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "source_type": "arxiv",
        "arxiv_id": arxiv_id,
        "title": "",
        "authors": [],
        "year": None,
        "venue": "arXiv",
        "doi": None,
        "abstract": "",
        "url": f"https://arxiv.org/abs/{arxiv_id}",
        "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}.pdf",
    }
    api_url = f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(arxiv_id)}"
    try:
        raw, _ = http_get(api_url, accept="application/atom+xml", timeout=20)
        root = ET.fromstring(raw)
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }
        entry = root.find("atom:entry", ns)
        if entry is not None:
            title_el = entry.find("atom:title", ns)
            if title_el is not None and title_el.text:
                meta["title"] = re.sub(r"\s+", " ", title_el.text).strip()
            summary_el = entry.find("atom:summary", ns)
            if summary_el is not None and summary_el.text:
                meta["abstract"] = re.sub(r"\s+", " ", summary_el.text).strip()
            pub_el = entry.find("atom:published", ns)
            if pub_el is not None and pub_el.text and len(pub_el.text) >= 4:
                meta["year"] = int(pub_el.text[:4])
            authors = []
            for a in entry.findall("atom:author/atom:name", ns):
                if a.text:
                    authors.append(a.text.strip())
            meta["authors"] = authors
            doi_el = entry.find("arxiv:doi", ns)
            if doi_el is not None and doi_el.text:
                meta["doi"] = doi_el.text.strip()
            jref_el = entry.find("arxiv:journal_ref", ns)
            if jref_el is not None and jref_el.text:
                meta["venue"] = jref_el.text.strip()
    except Exception:
        pass
    return meta


def handle_arxiv(arxiv_id: str, out_dir: Path) -> int:
    meta = fetch_arxiv_metadata(arxiv_id)
    pdf_path = out_dir / f"arxiv_{slugify(arxiv_id)}.pdf"
    ok = download_pdf(meta["pdf_url"], pdf_path)
    meta["pdf_obtained"] = ok
    meta["pdf_path"] = str(pdf_path.resolve()) if ok else None
    meta["oa_source"] = "arxiv" if ok else None
    meta_path = out_dir / "paper_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    if ok:
        print(f"FETCH_OK | source=arxiv | pdf={pdf_path.resolve()} | meta={meta_path.resolve()}")
        return 0
    print(f"FETCH_FAILED | source=arxiv | arxiv_id={arxiv_id} | meta={meta_path.resolve()}")
    return 1


def fetch_crossref(doi: str) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    quoted = urllib.parse.quote(doi, safe="")
    data = http_get_json(f"https://api.crossref.org/works/{quoted}")
    meta: dict[str, Any] = {
        "source_type": "doi",
        "doi": doi,
        "title": "",
        "authors": [],
        "year": None,
        "venue": "",
        "volume": None,
        "issue": None,
        "pages": None,
        "abstract": "",
        "url": f"https://doi.org/{doi}",
    }
    candidates: list[tuple[str, str]] = []
    if not isinstance(data, dict) or "message" not in data:
        return meta, candidates
    msg = data["message"]
    titles = msg.get("title") or []
    if titles:
        meta["title"] = strip_html(titles[0])
    authors = []
    for a in msg.get("author") or []:
        given = (a.get("given") or "").strip()
        family = (a.get("family") or "").strip()
        full = f"{given} {family}".strip() or (a.get("name") or "").strip()
        if full:
            authors.append(full)
    meta["authors"] = authors
    for key in ("published-print", "published-online", "issued", "created"):
        parts = (msg.get(key) or {}).get("date-parts") or []
        if parts and parts[0]:
            meta["year"] = parts[0][0]
            break
    venues = msg.get("container-title") or []
    if venues:
        meta["venue"] = venues[0]
    meta["volume"] = msg.get("volume")
    meta["issue"] = msg.get("issue")
    meta["pages"] = msg.get("page")
    if msg.get("abstract"):
        meta["abstract"] = strip_html(msg["abstract"])
    for link in msg.get("link") or []:
        url = link.get("URL")
        ctype = (link.get("content-type") or "").lower()
        if url and ("pdf" in ctype or url.lower().endswith(".pdf")):
            candidates.append(("crossref", url))
    return meta, candidates


def collect_oa_candidates_openalex(doi: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    quoted = urllib.parse.quote(f"https://doi.org/{doi}", safe="")
    data = http_get_json(f"https://api.openalex.org/works/{quoted}")
    if not isinstance(data, dict):
        return out
    best = data.get("best_oa_location") or {}
    if best.get("pdf_url"):
        out.append(("openalex", best["pdf_url"]))
    for loc in data.get("locations") or []:
        if not isinstance(loc, dict):
            continue
        if loc.get("pdf_url"):
            out.append(("openalex", loc["pdf_url"]))
        lp = loc.get("landing_page_url") or ""
        ax = detect_arxiv_id(lp)
        if ax:
            out.append(("openalex-arxiv", f"https://arxiv.org/pdf/{ax}.pdf"))
    return out


def collect_oa_candidates_s2(doi: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    quoted = urllib.parse.quote(doi, safe="")
    url = (
        f"https://api.semanticscholar.org/graph/v1/paper/DOI:{quoted}"
        "?fields=openAccessPdf,externalIds"
    )
    data = http_get_json(url)
    if not isinstance(data, dict):
        return out
    oa = data.get("openAccessPdf") or {}
    if oa.get("url"):
        out.append(("semantic_scholar", oa["url"]))
    ext = data.get("externalIds") or {}
    ax = ext.get("ArXiv")
    if ax:
        out.append(("semantic_scholar-arxiv", f"https://arxiv.org/pdf/{ax}.pdf"))
    return out


def collect_oa_candidates_unpaywall(doi: str, email: str | None) -> list[tuple[str, str]]:
    if not email:
        return []
    out: list[tuple[str, str]] = []
    quoted = urllib.parse.quote(doi, safe="")
    url = f"https://api.unpaywall.org/v2/{quoted}?email={urllib.parse.quote(email)}"
    data = http_get_json(url)
    if not isinstance(data, dict):
        return out
    best = data.get("best_oa_location") or {}
    if best.get("url_for_pdf"):
        out.append(("unpaywall", best["url_for_pdf"]))
    for loc in data.get("oa_locations") or []:
        if isinstance(loc, dict) and loc.get("url_for_pdf"):
            out.append(("unpaywall", loc["url_for_pdf"]))
    return out


def collect_oa_candidates_europepmc(doi: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    q = urllib.parse.quote(f'DOI:"{doi}"')
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&format=json&resultType=core"
    data = http_get_json(url)
    if not isinstance(data, dict):
        return out
    results = (data.get("resultList") or {}).get("result") or []
    for item in results[:2]:
        if not isinstance(item, dict):
            continue
        for fu in (item.get("fullTextUrlList") or {}).get("fullTextUrl") or []:
            if not isinstance(fu, dict):
                continue
            if (fu.get("documentStyle") or "").lower() == "pdf" and (fu.get("availabilityCode") or "").upper() == "OA":
                if fu.get("url"):
                    out.append(("europepmc", fu["url"]))
        pmcid = item.get("pmcid")
        if pmcid and item.get("isOpenAccess") == "Y":
            out.append(("europepmc", f"https://europepmc.org/articles/{pmcid}?pdf=render"))
    return out


def handle_doi(doi: str, out_dir: Path, email: str | None) -> int:
    meta, cr_cands = fetch_crossref(doi)
    candidates: list[tuple[str, str]] = []
    candidates.extend(collect_oa_candidates_openalex(doi))
    candidates.extend(collect_oa_candidates_europepmc(doi))
    candidates.extend(collect_oa_candidates_s2(doi))
    candidates.extend(collect_oa_candidates_unpaywall(doi, email))
    candidates.extend(cr_cands)

    seen: set[str] = set()
    deduped: list[tuple[str, str]] = []
    for src, url in candidates:
        if url and url not in seen:
            seen.add(url)
            deduped.append((src, url))

    pdf_path = out_dir / f"doi_{slugify(doi)}.pdf"
    oa_source = None
    tried: list[dict[str, str]] = []
    for src, url in deduped:
        tried.append({"source": src, "url": url})
        if download_pdf(url, pdf_path):
            oa_source = src
            break

    meta["pdf_obtained"] = oa_source is not None
    meta["pdf_path"] = str(pdf_path.resolve()) if oa_source else None
    meta["oa_source"] = oa_source
    meta["oa_candidates_checked"] = tried
    meta_path = out_dir / "paper_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if oa_source:
        print(
            f"FETCH_OK | source={oa_source} | doi={doi} | "
            f"pdf={pdf_path.resolve()} | meta={meta_path.resolve()}"
        )
        return 0

    print(
        f"PAYWALL_OR_NO_OA_PDF | doi={doi} | title={meta.get('title') or 'Unknown'} | "
        f"meta={meta_path.resolve()} | "
        "Action: Provide a local PDF path or locate this item in your Zotero library."
    )
    return 2


def handle_direct_url(url: str, out_dir: Path) -> int:
    parsed = urllib.parse.urlparse(url)
    base = Path(parsed.path).name or "paper.pdf"
    if not base.lower().endswith(".pdf"):
        base = slugify(base) + ".pdf"
    pdf_path = out_dir / slugify(base)
    if not pdf_path.name.lower().endswith(".pdf"):
        pdf_path = pdf_path.with_suffix(".pdf")
    ok = download_pdf(url, pdf_path)
    meta = {
        "source_type": "url",
        "url": url,
        "pdf_obtained": ok,
        "pdf_path": str(pdf_path.resolve()) if ok else None,
    }
    meta_path = out_dir / "paper_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    if ok:
        print(f"FETCH_OK | source=url | pdf={pdf_path.resolve()} | meta={meta_path.resolve()}")
        return 0
    print(f"FETCH_FAILED | source=url | url={url} | Reason: Response was not a valid PDF.")
    return 1


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# Local Zotero API requests must always bypass system/env HTTP proxies (Clash, V2Ray, corporate proxies, etc.).
_LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_LOCAL_NO_REDIRECT_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoRedirectHandler,
)

ZOTERO_URI_RE = re.compile(
    r"^zotero://(?:open-pdf|select)/(library|users/[^/?#]+|groups/(\d+))/items/([A-Za-z0-9]+)",
    re.IGNORECASE,
)


def parse_zotero_uri(raw: str) -> tuple[str, str] | None:
    """Parse a zotero://open-pdf/... or zotero://select/... URI into (scope, item_key)."""
    m = ZOTERO_URI_RE.match((raw or "").strip())
    if not m:
        return None
    group_id = m.group(2)
    key = m.group(3)
    scope = f"groups/{group_id}" if group_id else "users/0"
    return scope, key


def local_http_get_json(url: str, timeout: int = 8) -> tuple[int, Any | None, str]:
    """GET JSON from local Zotero API bypassing system proxies; returns (status, data, detail)."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    try:
        with _LOCAL_OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw), ""
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:200].strip()
        except Exception:
            pass
        return e.code, None, detail
    except Exception as e:
        return 0, None, str(e)


def _is_wsl() -> bool:
    if os.name != "posix":
        return False
    try:
        return "microsoft" in Path("/proc/version").read_text(encoding="utf-8", errors="ignore").lower()
    except Exception:
        return False


def _wsl_host_ip() -> str | None:
    try:
        for line in Path("/etc/resolv.conf").read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^\s*nameserver\s+(\d+\.\d+\.\d+\.\d+)\s*$", line)
            if m and not m.group(1).startswith("127."):
                return m.group(1)
    except Exception:
        pass
    return None


def discover_zotero_prefs() -> dict[str, Any]:
    """Best-effort read-only discovery of local Zotero port, dataDir, and baseAttachmentPath from prefs.js."""
    info: dict[str, Any] = {
        "port": None,
        "data_dir": None,
        "base_attachment_dir": None,
        "local_api_enabled": None,
    }
    home = Path.home()
    roots: list[Path] = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        roots.append(Path(appdata) / "Zotero" / "Zotero" / "Profiles")
    roots.extend(
        [
            home / "Library" / "Application Support" / "Zotero" / "Profiles",
            home / ".zotero" / "zotero",
            home / ".var" / "app" / "org.zotero.Zotero" / "data" / "zotero",
        ]
    )
    prefs_files: list[Path] = []
    for r in roots:
        try:
            if r.exists():
                prefs_files.extend(p for p in r.glob("*/prefs.js") if p.is_file())
        except Exception:
            continue
    if not prefs_files:
        return info
    prefs_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    try:
        txt = prefs_files[0].read_text(encoding="utf-8", errors="replace")
    except Exception:
        return info

    def _read_pref(pref_name: str) -> Any:
        m = re.search(rf'user_pref\(\s*"{re.escape(pref_name)}"\s*,\s*(.+?)\s*\)\s*;', txt)
        if not m:
            return None
        try:
            return json.loads(m.group(1))
        except Exception:
            return None

    port_val = _read_pref("extensions.zotero.httpServer.port")
    if isinstance(port_val, int) and 1 <= port_val <= 65535:
        info["port"] = port_val
    use_data_dir = _read_pref("extensions.zotero.useDataDir")
    data_dir_val = _read_pref("extensions.zotero.dataDir")
    if isinstance(data_dir_val, str) and data_dir_val.strip() and use_data_dir is not False:
        info["data_dir"] = Path(data_dir_val.strip()).expanduser()
    base_att_val = _read_pref("extensions.zotero.baseAttachmentPath")
    if isinstance(base_att_val, str) and base_att_val.strip():
        info["base_attachment_dir"] = Path(base_att_val.strip()).expanduser()
    enabled_val = _read_pref("extensions.zotero.httpServer.localAPI.enabled")
    if isinstance(enabled_val, bool):
        info["local_api_enabled"] = enabled_val
    return info


def normalize_zotero_api_root(raw: str) -> str:
    """Normalize user-provided Zotero local URL into http(s)://host:port/api."""
    s = raw.strip().rstrip("/")
    if not re.match(r"^https?://", s, re.IGNORECASE):
        s = "http://" + s
    s = re.sub(r"/(?:users/[^/]+|groups/\d+)$", "", s, flags=re.IGNORECASE)
    if not s.lower().endswith("/api"):
        s = s + "/api"
    return s


def probe_zotero_api(explicit_url: str | None, prefs: dict[str, Any]) -> tuple[str | None, int, list[str]]:
    """Find a reachable Zotero 7+ local API root (bypassing proxies). Returns (api_root, status, tried)."""
    candidates: list[str] = []
    if explicit_url and explicit_url.strip():
        candidates.append(normalize_zotero_api_root(explicit_url))
    else:
        ports: list[int] = []
        if isinstance(prefs.get("port"), int):
            ports.append(prefs["port"])
        if 23119 not in ports:
            ports.append(23119)
        hosts = ["127.0.0.1", "localhost"]
        if _is_wsl():
            wip = _wsl_host_ip()
            if wip:
                hosts.append(wip)
        for port in ports:
            for host in hosts:
                cand = f"http://{host}:{port}/api"
                if cand not in candidates:
                    candidates.append(cand)

    tried: list[str] = []
    for api_root in candidates:
        tried.append(api_root)
        status, _, _ = local_http_get_json(f"{api_root}/users/0/items?limit=1", timeout=4)
        if status == 200:
            return api_root, 200, tried
        if status == 403:
            return api_root, 403, tried
    return None, 0, tried


def file_uri_to_path(uri: str) -> Path | None:
    def _parse_one(raw_uri: str) -> Path | None:
        parsed = urllib.parse.urlparse(raw_uri)
        if parsed.scheme.lower() != "file":
            return None
        raw_path = urllib.parse.unquote(parsed.path or "")
        # Windows file:///D:/path or file://localhost/D:/path -> D:/path
        if re.match(r"^/[A-Za-z]:/", raw_path):
            raw_path = raw_path[1:]
        # UNC path file://server/share/path
        if parsed.netloc and parsed.netloc.lower() != "localhost":
            raw_path = f"//{parsed.netloc}{raw_path}"
        p = Path(raw_path)
        if p.exists() and p.is_file():
            return p
        # WSL translating Windows drive path D:/... -> /mnt/d/...
        m_win = re.match(r"^([A-Za-z]):/(.*)$", raw_path)
        if m_win and os.name == "posix":
            wsl_p = Path(f"/mnt/{m_win.group(1).lower()}/{m_win.group(2)}")
            if wsl_p.exists() and wsl_p.is_file():
                return wsl_p
        return None

    res = _parse_one(uri)
    if res is not None:
        return res
    try:
        fixed = uri.encode("latin-1").decode("utf-8")
        if fixed != uri:
            return _parse_one(fixed)
    except Exception:
        pass
    return None


def resolve_zotero_file_api(base: str, att_key: str, out_dir: Path) -> Path | None:
    """Resolve local PDF path via Zotero 7+ /items/<key>/file endpoint (works for custom data & linked dirs)."""
    if not att_key:
        return None
    url = f"{base}/items/{urllib.parse.quote(att_key)}/file"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with _LOCAL_NO_REDIRECT_OPENER.open(req, timeout=10) as resp:
            data = resp.read()
            if is_valid_pdf_bytes(data):
                dest = out_dir / f"zotero_{slugify(att_key)}.pdf"
                dest.write_bytes(data)
                return dest
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            loc = e.headers.get("Location") or ""
            p = file_uri_to_path(loc)
            if p is not None:
                return p
    except Exception:
        return None
    return None


def _is_pdf_attachment(att_data: dict[str, Any]) -> bool:
    if att_data.get("itemType") != "attachment":
        return False
    if (att_data.get("contentType") or "").lower() == "application/pdf":
        return True
    fname = (att_data.get("filename") or att_data.get("path") or "").lower()
    return fname.endswith(".pdf")


def resolve_zotero_attachment_pdf(
    base: str,
    att_data: dict[str, Any],
    att_key: str,
    zotero_dirs: list[Path],
    base_attachment_dir: Path | None,
    out_dir: Path,
) -> Path | None:
    via_api = resolve_zotero_file_api(base, att_key, out_dir)
    if via_api is not None:
        return via_api
    link_mode = att_data.get("linkMode", "")
    raw_path = (att_data.get("path") or "").strip()
    if link_mode == "linked_file" and raw_path:
        if raw_path.startswith("attachments:"):
            rel = raw_path[len("attachments:") :].lstrip("/\\")
            if base_attachment_dir is not None:
                cand = base_attachment_dir / rel
                if cand.exists() and cand.is_file():
                    return cand
            p = Path(rel).expanduser()
            if p.exists() and p.is_file():
                return p
        else:
            p = Path(raw_path).expanduser()
            if p.exists() and p.is_file():
                return p
    fname = (att_data.get("filename") or "").strip()
    if not fname and raw_path.startswith("storage:"):
        fname = raw_path[len("storage:") :].strip()
    for zdir in zotero_dirs:
        storage_dir = zdir / "storage" / att_key
        if not storage_dir.exists():
            continue
        if fname:
            exact = storage_dir / fname
            if exact.exists() and exact.is_file():
                return exact
        pdfs = sorted(storage_dir.glob("*.pdf"))
        if pdfs:
            return pdfs[0]
    return None


def handle_zotero_local(
    out_dir: Path,
    zotero_key: str | None,
    zotero_query: str | None,
    zotero_dir: Path | None,
    zotero_url: str | None = None,
    zotero_group: str | None = None,
) -> int:
    scope = f"groups/{zotero_group}" if zotero_group else "users/0"
    if zotero_key:
        parsed_uri = parse_zotero_uri(zotero_key)
        if parsed_uri is not None:
            scope, zotero_key = parsed_uri

    prefs = discover_zotero_prefs()
    api_root, status, tried = probe_zotero_api(zotero_url, prefs)
    if status == 403:
        print(
            f"ZOTERO_LOCAL_API_DISABLED | Zotero is running at {api_root}, but Local API is disabled. "
            "Enable Settings -> Advanced -> 'Allow other applications on this computer to communicate with Zotero'."
        )
        return 3
    if not api_root:
        print(
            f"ZOTERO_UNREACHABLE | Could not connect to Zotero 7+ local API (tried: {', '.join(tried)}). "
            "Start Zotero 7+ with Local API enabled, or pass --zotero-url / ZOTERO_LOCAL_URL if using a custom port."
        )
        return 3

    base = f"{api_root}/{scope}"
    item: dict[str, Any] | None = None
    if zotero_key:
        st, res, _ = local_http_get_json(f"{base}/items/{urllib.parse.quote(zotero_key)}", timeout=8)
        if st == 200 and isinstance(res, dict) and "data" in res:
            item = res
        elif st == 404 and scope == "users/0":
            # Auto-fallback across Zotero group libraries if caller passed a bare group item key
            gst, groups, _ = local_http_get_json(f"{api_root}/users/0/groups", timeout=6)
            if gst == 200 and isinstance(groups, list):
                for grp in groups:
                    gid = grp.get("id")
                    if gid is None:
                        continue
                    cand_base = f"{api_root}/groups/{gid}"
                    st2, res2, _ = local_http_get_json(f"{cand_base}/items/{urllib.parse.quote(zotero_key)}", timeout=6)
                    if st2 == 200 and isinstance(res2, dict) and "data" in res2:
                        base = cand_base
                        scope = f"groups/{gid}"
                        item = res2
                        break
    elif zotero_query:
        q = urllib.parse.urlencode({"q": zotero_query, "itemType": "-attachment", "limit": 10})
        st, res, _ = local_http_get_json(f"{base}/items?{q}", timeout=8)
        if st == 200 and isinstance(res, list) and res:
            item = res[0]
            if len(res) > 1:
                print(
                    f"ZOTERO_INFO | matched={len(res)} items for query={zotero_query!r}; "
                    f"using top hit key={item.get('key')} title={item.get('data', {}).get('title', '')!r}"
                )
    else:
        print("ZOTERO_ERROR: Provide --zotero-key, --zotero-query, or a zotero:// URI.")
        return 1

    if item is None:
        target = zotero_key or zotero_query or ""
        print(
            f"ZOTERO_NOT_FOUND | Connected to Zotero local API at {api_root}, "
            f"but no item matched {target!r} in {scope}."
        )
        return 3

    # Build deduplicated fallback data directories: explicit --zotero-dir > prefs.js dataDir > ~/Zotero
    zotero_dirs: list[Path] = []
    for cand_dir in (zotero_dir, prefs.get("data_dir"), Path.home() / "Zotero"):
        if isinstance(cand_dir, Path) and cand_dir not in zotero_dirs:
            zotero_dirs.append(cand_dir)
    base_att_dir = prefs.get("base_attachment_dir") if isinstance(prefs.get("base_attachment_dir"), Path) else None

    # Handle attachment / note / annotation keys seamlessly by resolving parent item metadata
    requested_att_key: str | None = None
    pdf_src: Path | None = None
    item_data = item.get("data") or {}
    item_type = item_data.get("itemType", "")

    if item_type in ("note", "annotation") and item_data.get("parentItem"):
        for _ in range(2):
            p_key = (item.get("data") or {}).get("parentItem")
            if not p_key:
                break
            st_p, p_res, _ = local_http_get_json(f"{base}/items/{urllib.parse.quote(p_key)}", timeout=8)
            if st_p == 200 and isinstance(p_res, dict) and "data" in p_res:
                item = p_res
                item_data = item.get("data") or {}
                item_type = item_data.get("itemType", "")
                if item_type not in ("note", "annotation"):
                    break

    if item_type == "attachment":
        requested_att_key = item.get("key") or ""
        if _is_pdf_attachment(item_data):
            pdf_src = resolve_zotero_attachment_pdf(
                base, item_data, requested_att_key, zotero_dirs, base_att_dir, out_dir
            )
        parent_key = item_data.get("parentItem")
        if parent_key:
            st_p, p_res, _ = local_http_get_json(f"{base}/items/{urllib.parse.quote(parent_key)}", timeout=8)
            if st_p == 200 and isinstance(p_res, dict) and "data" in p_res:
                item = p_res
                item_data = item.get("data") or {}

    key = item.get("key") or ""
    d = item_data
    children: list[Any] = []
    if d.get("itemType") != "attachment":
        st_c, ch_res, _ = local_http_get_json(f"{base}/items/{urllib.parse.quote(key)}/children", timeout=8)
        if st_c == 200 and isinstance(ch_res, list):
            children = ch_res

    pdf_attachments: list[dict[str, Any]] = []
    notes: list[str] = []
    for ch in children:
        cd = ch.get("data") or {}
        ckey = ch.get("key", "")
        if _is_pdf_attachment(cd):
            cand = resolve_zotero_attachment_pdf(base, cd, ckey, zotero_dirs, base_att_dir, out_dir)
            if cand is not None:
                entry = {
                    "key": ckey,
                    "title": cd.get("title", ""),
                    "filename": cd.get("filename") or cand.name,
                    "path": str(cand.resolve()),
                    "size_bytes": cand.stat().st_size,
                }
                pdf_attachments.append(entry)
                if pdf_src is None:
                    pdf_src = cand
        elif cd.get("itemType") == "note" and cd.get("note"):
            notes.append(strip_html(cd["note"]))

    if requested_att_key and pdf_src is not None and not any(a["key"] == requested_att_key for a in pdf_attachments):
        pdf_attachments.insert(
            0,
            {
                "key": requested_att_key,
                "title": d.get("title", ""),
                "filename": pdf_src.name,
                "path": str(pdf_src.resolve()),
                "size_bytes": pdf_src.stat().st_size,
            },
        )

    creators = []
    for c in d.get("creators") or []:
        full = f"{c.get('firstName', '')} {c.get('lastName', '')}".strip() or c.get("name", "")
        if full:
            creators.append(full)

    meta = {
        "source_type": "zotero_local_api",
        "zotero_api_root": api_root,
        "zotero_scope": scope,
        "zotero_key": key,
        "requested_attachment_key": requested_att_key,
        "title": d.get("title", ""),
        "authors": creators,
        "date": d.get("date", ""),
        "venue": d.get("publicationTitle") or d.get("proceedingsTitle") or "",
        "doi": d.get("DOI", ""),
        "url": d.get("url", ""),
        "tags": [t.get("tag") for t in d.get("tags") or [] if t.get("tag")],
        "notes": notes,
        "pdf_obtained": pdf_src is not None,
        "pdf_path": str(pdf_src.resolve()) if pdf_src else None,
        "pdf_attachments": pdf_attachments,
    }
    meta_path = out_dir / "paper_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if len(pdf_attachments) > 1 and not requested_att_key:
        alt_desc = ", ".join(f"{a['key']}({a['filename']})" for a in pdf_attachments)
        print(f"ZOTERO_INFO | multiple_pdfs={len(pdf_attachments)} | candidates={alt_desc}")

    if pdf_src:
        print(f"FETCH_OK | source=zotero_local_api | key={key} | pdf={pdf_src.resolve()} | meta={meta_path.resolve()}")
        return 0
    checked_str = ", ".join(str(p) for p in zotero_dirs)
    print(
        f"ZOTERO_NO_LOCAL_PDF | key={key} | title={meta['title']!r} | meta={meta_path.resolve()} | "
        f"Checked storage under [{checked_str}]. Ensure the PDF attachment is synced locally or pass --zotero-dir."
    )
    return 2


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Fetch paper metadata & PDF from arXiv, Open-Access DOI, direct PDF URL, or Zotero 7+ local API."
    )
    ap.add_argument("--source", help="Local PDF path, arXiv ID/URL, DOI, direct PDF URL, or zotero:// URI.")
    ap.add_argument("--zotero-key", help="Zotero item/attachment key or zotero:// URI (requires Zotero 7+ local API).")
    ap.add_argument("--zotero-query", help="Search query against Zotero 7+ local API.")
    ap.add_argument(
        "--zotero-url",
        default=os.environ.get("ZOTERO_LOCAL_URL") or os.environ.get("ZOTERO_LOCAL_API"),
        help="Optional custom Zotero local API base URL (default: auto-detect from prefs.js / localhost:23119).",
    )
    ap.add_argument(
        "--zotero-group",
        help="Optional Zotero group library ID (auto-detected from zotero://groups/<id>/... URIs).",
    )
    ap.add_argument(
        "--zotero-dir",
        default=None,
        help="Optional fallback Zotero data directory if /file API lookup fails (auto-detected from prefs.js / ~/Zotero).",
    )
    ap.add_argument(
        "--email",
        default=os.environ.get("UNPAYWALL_EMAIL"),
        help="Optional email for Unpaywall API (or set UNPAYWALL_EMAIL env var).",
    )
    ap.add_argument("--out", required=True, help="Temporary working directory for metadata and downloaded PDF.")
    args = ap.parse_args()

    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    explicit_zdir = Path(args.zotero_dir).expanduser() if args.zotero_dir else None

    if args.zotero_key or args.zotero_query:
        sys.exit(
            handle_zotero_local(
                out_dir=out_dir,
                zotero_key=args.zotero_key,
                zotero_query=args.zotero_query,
                zotero_dir=explicit_zdir,
                zotero_url=args.zotero_url,
                zotero_group=args.zotero_group,
            )
        )

    if not args.source:
        ap.error("Provide either --source, --zotero-key, or --zotero-query.")

    src = args.source.strip()
    if parse_zotero_uri(src) is not None:
        sys.exit(
            handle_zotero_local(
                out_dir=out_dir,
                zotero_key=src,
                zotero_query=None,
                zotero_dir=explicit_zdir,
                zotero_url=args.zotero_url,
                zotero_group=args.zotero_group,
            )
        )

    local_p = Path(src).expanduser()
    if local_p.exists() and local_p.is_file():
        data = local_p.read_bytes()
        if not is_valid_pdf_bytes(data):
            print(f"FETCH_FAILED | source=local | path={local_p.resolve()} | Not a valid PDF file.")
            sys.exit(1)
        meta = {
            "source_type": "local",
            "pdf_obtained": True,
            "pdf_path": str(local_p.resolve()),
        }
        meta_path = out_dir / "paper_meta.json"
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"FETCH_OK | source=local | pdf={local_p.resolve()} | meta={meta_path.resolve()}")
        sys.exit(0)

    arxiv_id = detect_arxiv_id(src)
    if arxiv_id:
        sys.exit(handle_arxiv(arxiv_id, out_dir))

    doi = detect_doi(src)
    if doi:
        sys.exit(handle_doi(doi, out_dir, args.email))

    if src.lower().startswith(("http://", "https://")):
        sys.exit(handle_direct_url(src, out_dir))

    print(f"FETCH_FAILED | Unrecognized source: {src!r}. Pass a local PDF, arXiv ID/URL, DOI, or PDF URL.")
    sys.exit(1)


if __name__ == "__main__":
    main()
