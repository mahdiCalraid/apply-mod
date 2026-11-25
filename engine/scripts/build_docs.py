#!/usr/bin/env python3
"""Build the upload files for one job folder (macOS, Windows or Linux).

Usage:
    python3 apply_mod/scripts/build_docs.py _applications/<folder>
    python3 apply_mod/scripts/build_docs.py --help

For each of <file_prefix>_Resume.md and <file_prefix>_Cover_Letter.md present in
the folder (file_prefix comes from apply_mod/config.json), writes:
  .html  styled page
  .pdf   headless Chrome, Chromium or Edge (print-to-pdf)
  .docx  macOS: textutil; otherwise pandoc if it is on PATH; otherwise a small
         built-in writer (no external tool needed)
No third-party Python packages. Prints the page count of each PDF and exits 1
if anything failed or a PDF is over its page limit.

Limits and paper come from `documents` in apply_mod/config.json (defaults in
brackets, which the user may change): resume_max_pages [2], letter_max_pages [1],
page_size "Letter" or "A4" ["Letter"], letter_words [250, 400] (a cover letter
outside that word range is a warning, not an error).

The look (fonts, sizes, colours) is a DEFAULT STYLE defined in CSS below; edit
it freely, or keep a past packet's design as SPEC.md describes.

Browser lookup: the CHROME_PATH environment variable first, then the usual
install locations for the platform, then google-chrome / chromium /
chromium-browser / microsoft-edge on PATH.
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

DEFAULT_DOCUMENTS = {"resume_max_pages": 2, "letter_max_pages": 1, "letter_words": [250, 400], "page_size": "Letter"}
PAGE_SIZES = {  # name -> (CSS size, DOCX width and height in twentieths of a point)
    "letter": ("Letter", 12240, 15840),
    "a4": ("A4", 11906, 16838),
}

# DEFAULT STYLE: a plain one-column layout. Change it to taste; @page size is
# filled in from documents.page_size.
CSS = """
@page { size: __PAGE_SIZE__; margin: 0.5in 0.55in; }
body { font-family: Calibri, 'Helvetica Neue', Arial, sans-serif; font-size: 10pt;
       line-height: 1.28; color: #111; }
h1 { font-size: 19pt; margin: 0 0 2pt; letter-spacing: .3pt; }
h2 { font-size: 10.5pt; text-transform: uppercase; letter-spacing: .8pt; color: #1f3a5f;
     border-bottom: 1px solid #1f3a5f; margin: 8pt 0 3pt; padding-bottom: 1pt; }
h3 { font-size: 10.5pt; margin: 5pt 0 0; }
p { margin: 2pt 0 4pt; }
ul { margin: 2pt 0 4pt 0; padding-left: 15pt; }
li { margin: 0 0 1pt; }
hr { display: none; }
a { color: #1f3a5f; text-decoration: none; }
.letter p { margin: 0 0 9pt; }
.letter { font-size: 11pt; line-height: 1.4; }
"""


def inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", out)
    return out


def md_to_html(md: str) -> str:
    parts: list[str] = []
    in_list = False
    para: list[str] = []

    def flush_para() -> None:
        if para:
            parts.append(f"<p>{'<br>'.join(inline(x) for x in para)}</p>")
            para.clear()

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            parts.append("</ul>")
            in_list = False

    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush_para()
            close_list()
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            flush_para()
            close_list()
            n = len(m.group(1))
            parts.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            continue
        if re.match(r"^-{3,}$", line.strip()):
            flush_para()
            close_list()
            parts.append("<hr>")
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            flush_para()
            if not in_list:
                parts.append("<ul>")
                in_list = True
            parts.append(f"<li>{inline(m.group(1))}</li>")
            continue
        close_list()
        para.append(line.strip())
    flush_para()
    close_list()
    return "\n".join(parts)


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        print(f"ERROR: {CONFIG_PATH} not found. The workspace is not set up yet; "
              "follow apply_mod/SETUP.md to create apply_mod/config.json.")
        sys.exit(1)
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: {CONFIG_PATH} is not valid JSON: {exc}. See apply_mod/SETUP.md.")
        sys.exit(1)
    if not str(cfg.get("file_prefix") or "").strip():
        print(f"ERROR: file_prefix is missing in {CONFIG_PATH}. See apply_mod/SETUP.md.")
        sys.exit(1)
    return cfg


def document_settings(cfg: dict) -> dict:
    """documents.* from config.json with the defaults filled in and checked."""
    docs = dict(DEFAULT_DOCUMENTS)
    raw = cfg.get("documents") or {}
    if isinstance(raw, dict):
        docs.update({k: v for k, v in raw.items() if v not in (None, "")})
    for key in ("resume_max_pages", "letter_max_pages"):
        try:
            docs[key] = max(1, int(docs[key]))
        except (TypeError, ValueError):
            print(f"WARNING: documents.{key}={docs[key]!r} is not a number; using {DEFAULT_DOCUMENTS[key]}")
            docs[key] = DEFAULT_DOCUMENTS[key]
    words = docs.get("letter_words")
    if not (isinstance(words, (list, tuple)) and len(words) == 2 and all(isinstance(w, int) for w in words)):
        print(f"WARNING: documents.letter_words={words!r} should be [min, max]; using {DEFAULT_DOCUMENTS['letter_words']}")
        words = DEFAULT_DOCUMENTS["letter_words"]
    docs["letter_words"] = [min(words), max(words)]
    size = str(docs.get("page_size") or "Letter").strip().lower()
    if size not in PAGE_SIZES:
        print(f"WARNING: documents.page_size={docs.get('page_size')!r} is not Letter or A4; using Letter")
        size = "letter"
    docs["page"] = PAGE_SIZES[size]
    return docs


def letter_word_count(md: str) -> int:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md)
    text = re.sub(r"[#*_>`|-]+", " ", text)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.,@/&-]*", text))


def find_browser() -> str | None:
    """Locate Chrome, Chromium or Edge. CHROME_PATH overrides everything."""
    override = os.environ.get("CHROME_PATH", "").strip()
    if override:
        if Path(override).exists():
            return override
        found = shutil.which(override)
        if found:
            return found
        print(f"WARNING: CHROME_PATH={override!r} does not exist; searching normally.")
    candidates: list[str] = []
    if sys.platform == "darwin":
        for app in ("Google Chrome", "Chromium", "Microsoft Edge", "Google Chrome Canary"):
            candidates.append(f"/Applications/{app}.app/Contents/MacOS/{app}")
            candidates.append(str(Path.home() / f"Applications/{app}.app/Contents/MacOS/{app}"))
    elif sys.platform.startswith("win"):
        bases = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        for base in filter(None, bases):
            candidates += [
                str(Path(base) / "Google/Chrome/Application/chrome.exe"),
                str(Path(base) / "Chromium/Application/chrome.exe"),
                str(Path(base) / "Microsoft/Edge/Application/msedge.exe"),
            ]
    for c in candidates:
        if Path(c).exists():
            return c
    for exe in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                "chrome", "microsoft-edge", "microsoft-edge-stable", "msedge"):
        found = shutil.which(exe)
        if found:
            return found
    return None


# ---------------------------------------------------------------- DOCX writers

W_NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')


def _attr(value: str) -> str:
    return xml_escape(value, {'"': "&quot;"})


def _runs(text: str, rels: list[str], base: str = "") -> str:
    """Convert inline markdown (links, bold, italic) to WordprocessingML runs."""
    out: list[str] = []
    pos = 0
    token = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)|\*\*(.+?)\*\*|(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])")

    def run(t: str, props: str = "") -> str:
        return f'<w:r><w:rPr>{base}{props}</w:rPr><w:t xml:space="preserve">{xml_escape(t)}</w:t></w:r>'

    for m in token.finditer(text):
        if m.start() > pos:
            out.append(run(text[pos:m.start()]))
        if m.group(1) is not None:
            rels.append(m.group(2))
            rid = f"rIdLink{len(rels)}"
            link_props = '<w:color w:val="1F3A5F"/><w:u w:val="single"/>'
            out.append(f'<w:hyperlink r:id="{rid}">{run(m.group(1), link_props)}</w:hyperlink>')
        elif m.group(3) is not None:
            out.append(run(m.group(3), "<w:b/>"))
        else:
            out.append(run(m.group(4), "<w:i/>"))
        pos = m.end()
    if pos < len(text):
        out.append(run(text[pos:]))
    return "".join(out)


def md_to_docx_parts(md: str, letter: bool) -> tuple[str, list[str]]:
    """Return (document.xml body, hyperlink targets) for a markdown document."""
    rels: list[str] = []
    body: list[str] = []
    para: list[str] = []

    def flush() -> None:
        if not para:
            return
        runs = '<w:r><w:br/></w:r>'.join(_runs(x, rels) for x in para)
        after = 180 if letter else 80
        body.append(f'<w:p><w:pPr><w:spacing w:after="{after}"/></w:pPr>{runs}</w:p>')
        para.clear()

    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush()
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            flush()
            n = len(m.group(1))
            body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading{n}"/></w:pPr>{_runs(m.group(2), rels)}</w:p>')
            continue
        if re.match(r"^-{3,}$", line.strip()):
            flush()
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m:
            flush()
            body.append('<w:p><w:pPr><w:pStyle w:val="ListBullet"/><w:numPr><w:ilvl w:val="0"/>'
                        f'<w:numId w:val="1"/></w:numPr></w:pPr>{_runs(m.group(1), rels)}</w:p>')
            continue
        para.append(line.strip())
    flush()
    return "".join(body), rels


def write_docx_builtin(md: str, out: Path, letter: bool, title: str,
                       page: tuple[str, int, int] = PAGE_SIZES["letter"]) -> None:
    """Write a minimal valid .docx using only zipfile (no external tool)."""
    body, links = md_to_docx_parts(md, letter)
    size = 22 if letter else 20  # half-points
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document {W_NS}><w:body>{body}'
        '<w:sectPr>' f'<w:pgSz w:w="{page[1]}" w:h="{page[2]}"/>'
        '<w:pgMar w:top="720" w:right="790" w:bottom="720" w:left="790" w:header="360" w:footer="360" w:gutter="0"/>'
        '</w:sectPr></w:body></w:document>'
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles {W_NS}>'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
        f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr></w:rPrDefault>'
        '<w:pPrDefault><w:pPr><w:spacing w:after="60" w:line="260" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
        '</w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
        '<w:pPr><w:keepNext/><w:spacing w:after="40"/></w:pPr><w:rPr><w:b/><w:sz w:val="38"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/>'
        '<w:pPr><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="1F3A5F"/></w:pBdr>'
        '<w:spacing w:before="160" w:after="60"/></w:pPr><w:rPr><w:b/><w:caps/><w:color w:val="1F3A5F"/><w:sz w:val="21"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/>'
        '<w:pPr><w:keepNext/><w:spacing w:before="100" w:after="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="21"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/>'
        '<w:pPr><w:spacing w:after="20"/></w:pPr></w:style>'
        '</w:styles>'
    )
    numbering = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:numbering {W_NS}>'
        '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
        '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="&#8226;"/>'
        '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="260"/></w:pPr></w:lvl></w:abstractNum>'
        '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'
    )
    rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rIdStyles" Type="{rel_ns}/styles" Target="styles.xml"/>'
        f'<Relationship Id="rIdNum" Type="{rel_ns}/numbering" Target="numbering.xml"/>'
        + "".join(
            f'<Relationship Id="rIdLink{i}" Type="{rel_ns}/hyperlink" Target="{_attr(u)}" TargetMode="External"/>'
            for i, u in enumerate(links, 1))
        + '</Relationships>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{rel_ns}/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '</Relationships>'
    )
    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:title>{xml_escape(title)}</dc:title></cp:coreProperties>'
    )
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/numbering.xml", numbering)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
        z.writestr("docProps/core.xml", core)


def make_docx(md: str, html_path: Path, docx_path: Path, letter: bool, title: str,
              page: tuple[str, int, int] = PAGE_SIZES["letter"]) -> tuple[bool, str]:
    """Write the .docx; returns (ok, method-or-error)."""
    if docx_path.exists():
        docx_path.unlink()
    textutil = shutil.which("textutil") if sys.platform == "darwin" else None
    if textutil:
        r = subprocess.run([textutil, "-convert", "docx", "-output", str(docx_path), str(html_path)],
                           capture_output=True, text=True)
        if r.returncode == 0 and docx_path.exists():
            return True, "textutil"
    pandoc = shutil.which("pandoc")
    if pandoc:
        r = subprocess.run([pandoc, "-f", "html", "-t", "docx", "-o", str(docx_path), str(html_path)],
                           capture_output=True, text=True)
        if r.returncode == 0 and docx_path.exists():
            return True, "pandoc"
    try:
        write_docx_builtin(md, docx_path, letter, title, page)
    except Exception as exc:  # noqa: BLE001
        return False, f"built-in writer failed: {exc}"
    return True, "built-in writer"


def pdf_pages(path: Path) -> int:
    data = path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page(?!s)", data))


def build(folder: Path, name: str, chrome: str, docs: dict) -> list[str]:
    errors: list[str] = []
    md_path = folder / f"{name}.md"
    if not md_path.exists():
        return errors
    md_text = md_path.read_text(encoding="utf-8")
    body = md_to_html(md_text)
    cls = "letter" if "Cover_Letter" in name else "resume"
    title = name.replace("_", " ")
    page = (
        f'<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>'
        f"<style>{CSS.replace('__PAGE_SIZE__', docs['page'][0])}</style></head><body class=\"{cls}\">{body}</body></html>"
    )
    html_path = folder / f"{name}.html"
    html_path.write_text(page, encoding="utf-8")

    pdf_path = folder / f"{name}.pdf"
    if pdf_path.exists():
        pdf_path.unlink()
    # Headless Chrome writes the PDF but sometimes never exits, so wait for
    # the file to appear and stop growing, then stop Chrome.
    with tempfile.TemporaryDirectory() as profile:
        proc = subprocess.Popen(
            [
                chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                "--no-first-run", "--no-default-browser-check",
                f"--user-data-dir={profile}", f"--print-to-pdf={pdf_path}",
                html_path.as_uri(),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        last, stable, deadline = -1, 0, time.time() + 60
        while time.time() < deadline:
            if proc.poll() is not None and pdf_path.exists():
                break
            size = pdf_path.stat().st_size if pdf_path.exists() else -1
            stable = stable + 1 if size > 0 and size == last else 0
            if stable >= 3:
                break
            last = size
            time.sleep(0.5)
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        errors.append(f"{name}.pdf: the browser did not produce a PDF ({chrome})")
    else:
        pages = pdf_pages(pdf_path)
        print(f"{name}.pdf: {pages} page(s)")
        limit = docs["resume_max_pages"] if cls == "resume" else docs["letter_max_pages"]
        if pages > limit:
            errors.append(f"{name}.pdf is {pages} pages; the limit is {limit} "
                          f"(documents.{cls}_max_pages in apply_mod/config.json)")
    if cls == "letter":
        lo, hi = docs["letter_words"]
        words = letter_word_count(md_text)
        print(f"{name}: about {words} words")
        if not lo <= words <= hi:
            print(f"WARNING: the cover letter is about {words} words; documents.letter_words is {lo}-{hi}")

    docx_path = folder / f"{name}.docx"
    ok, how = make_docx(md_text, html_path, docx_path, cls == "letter", title, docs["page"])
    if not ok:
        errors.append(f"{name}.docx: {how}")
    else:
        print(f"{name}.docx: written ({how})")
    return errors


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    cfg = load_config()
    settings = document_settings(cfg)
    prefix = str(cfg["file_prefix"]).strip()
    docs = [f"{prefix}_Resume", f"{prefix}_Cover_Letter"]
    folder = Path(sys.argv[1]).resolve()
    if not (folder / f"{docs[0]}.md").exists():
        print(f"No {docs[0]}.md in {folder}")
        return 1
    chrome = find_browser()
    if not chrome:
        print("ERROR: no Chrome, Chromium or Edge browser found (needed to make the PDF). "
              "Install Google Chrome, or set the CHROME_PATH environment variable to the "
              "browser executable and run this again.")
        return 1
    errors: list[str] = []
    for name in docs:
        errors += build(folder, name, chrome, settings)
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
