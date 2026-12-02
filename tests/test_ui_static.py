"""R3 and C10 checked on the UI sources instead of trusted."""
import re
from pathlib import Path

UI = Path(__file__).resolve().parent.parent / "jumpback" / "ui"
FORBIDDEN = ["innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setAttribute(\"on",
             "srcdoc", "DOMParser", "createContextualFragment"]
SVG_NS = "http://www.w3.org/2000/svg"


def sources():
    return {p.name: p.read_text() for p in UI.iterdir() if p.suffix in (".js", ".html", ".css")}


def test_no_html_parsing_api():
    for name, text in sources().items():
        for word in FORBIDDEN:
            assert word not in text, f"{word} in {name}"


def test_no_external_resource():
    for name, text in sources().items():
        urls = set(re.findall(r"https?://[^\s\"')]+", text)) - {SVG_NS}
        assert not urls, f"external URL in {name}: {urls}"
        if name.endswith(".css"):
            assert "@import" not in text and "url(" not in text


def test_csp_blocks_inline_scripts_and_remote_sources():
    html = (UI / "index.html").read_text()
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', html).group(1)
    assert "default-src 'none'" in csp and "'unsafe-inline'" not in csp and "http" not in csp
    assert "<script>" not in html
    assert not re.search(r"<[^>]+\son[a-z]+=", html)
