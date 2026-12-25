import re

from videopanel_qt.config_models_pydantic import URLRotationItem
from videopanel_qt.tm_script import load_tm_script, parse_header, resolve_script_path

SCRIPT = """// ==UserScript==
// @name  Demo
// @match https://*.example.com/a/*
// @include /^https://foo\\.org/
// @exclude https://www.example.com/a/skip*
// @run-at document-start
// @noframes
// ==/UserScript==
console.log(1);
"""


def test_parse_header():
    meta = parse_header(SCRIPT)
    assert meta["name"] == ["Demo"]
    assert "noframes" in meta


def test_load_script(tmp_path):
    f = tmp_path / "demo.user.js"
    f.write_text(SCRIPT, encoding="utf-8")
    tm = load_tm_script(f)
    assert tm.name == "Demo"
    assert tm.injection_point == "DocumentCreation"
    assert "console.log(1);" in tm.source


def test_script_without_header_defaults(tmp_path):
    f = tmp_path / "plain.js"
    f.write_text("alert(1)", encoding="utf-8")
    tm = load_tm_script(f)
    assert tm.name == "plain"
    assert tm.injection_point == "Deferred"


def test_match_regex(tmp_path):
    f = tmp_path / "demo.js"
    f.write_text(SCRIPT, encoding="utf-8")
    import json
    info = json.loads(re.search(r"var __tm = (\{.*?\});\n", load_tm_script(f).source).group(1))
    inc = [re.compile(x) for x in info["includes"]]
    assert any(r.match("https://www.example.com/a/b") for r in inc)
    assert any(r.match("https://example.com/a/b") for r in inc)
    assert not any(r.match("http://other.com/a/b") for r in inc)
    assert any(r.match("https://foo.org/x") for r in inc)
    assert re.match(info["excludes"][0], "https://www.example.com/a/skip1")


def test_missing_file_returns_none(tmp_path):
    assert load_tm_script(tmp_path / "nope.js") is None
    assert resolve_script_path("nope.js", [tmp_path]) is None


def test_resolve_relative(tmp_path):
    (tmp_path / "s.js").write_text("x")
    assert resolve_script_path("s.js", [None, tmp_path]) == (tmp_path / "s.js").resolve()


def test_layout_option():
    item = URLRotationItem(DurationSeconds=5, URL="https://a.b", TMScript="x.js")
    assert item.tm_script == "x.js"
