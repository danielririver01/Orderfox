"""The review prototype must not mix an old app bundle with a new catalog."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


PROTOTYPE = Path(__file__).resolve().parents[1] / "docs/05-MARKETPLACE/prototipo"


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "src" in attrs:
            self.urls.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.urls.append(attrs["href"])


def test_prototype_resources_have_consistent_cache_versions():
    parser = Resources()
    parser.feed((PROTOTYPE / "index.html").read_text(encoding="utf-8"))
    resources = {urlsplit(url).path: parse_qs(urlsplit(url).query) for url in parser.urls}
    expected = {"app.js", "catalogo.js", "styles.css", "refinements.css", "marketplace.css"}
    assert expected <= resources.keys()
    versions = {tuple(resources[name].get("v", [])) for name in expected}
    assert len(versions) == 1
    version, = versions
    assert len(version) == 1 and version[0]
    for name in expected:
        assert (PROTOTYPE / name).is_file()


def test_prototype_explains_failed_javascript_load():
    html = (PROTOTYPE / "index.html").read_text(encoding="utf-8")
    assert 'class="load-placeholder"' in html
    assert "actualiza esta página" in html
