"""Tampermonkey-style user script support for URLRotation pages.

A script is a normal .js file with an optional ``// ==UserScript==`` header, so it can be
developed in a browser with Tampermonkey first and then pointed at from layout.yaml (TMScript).

Supported header keys: @name, @match, @include, @exclude, @exclude-match, @run-at, @noframes.
Supported API: unsafeWindow, GM_addStyle, GM_log, GM_getValue, GM_setValue, GM_deleteValue,
GM_listValues, GM_info. Not supported (a warning is logged): @require, @resource,
GM_xmlhttpRequest and other GM_* functions.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

logger = logging.getLogger(__name__)

_HEADER_RE = re.compile(r"//\s*==UserScript==(.*?)//\s*==/UserScript==", re.S)
_META_RE = re.compile(r"^\s*//\s*@([\w:-]+)(?:[ \t]+(.*?))?\s*$")
_UNSUPPORTED_KEYS = ("require", "resource")
_SUPPORTED_GM = {"GM_addStyle", "GM_log", "GM_getValue", "GM_setValue", "GM_deleteValue", "GM_listValues", "GM_info"}

# Maps @run-at to the QML WebEngineScript injection point name
_RUN_AT = {
    "document-start": "DocumentCreation",
    "document-body": "DocumentReady",
    "document-end": "DocumentReady",
    "document-idle": "Deferred",
}


@dataclass
class TMScript:
    name: str
    source: str  # complete code to inject (wrapper + user script)
    injection_point: str  # DocumentCreation | DocumentReady | Deferred
    path: Path
    meta: Dict[str, List[str]] = field(default_factory=dict)


def parse_header(text: str) -> Dict[str, List[str]]:
    """Return {key: [values]} from the ==UserScript== block (empty if there is none)."""
    meta: Dict[str, List[str]] = {}
    m = _HEADER_RE.search(text)
    if not m:
        return meta
    for line in m.group(1).splitlines():
        km = _META_RE.match(line)
        if km:
            meta.setdefault(km.group(1), []).append((km.group(2) or "").strip())
    return meta


def _glob_to_regex(pattern: str) -> str:
    """@include: a /regex/ literal or a glob where * matches anything."""
    if len(pattern) > 2 and pattern.startswith("/") and pattern.endswith("/"):
        return pattern[1:-1]
    return "^" + ".*".join(re.escape(p) for p in pattern.split("*")) + "$"


def _match_to_regex(pattern: str) -> Optional[str]:
    """@match: Chrome match pattern ``scheme://host/path``."""
    if pattern == "<all_urls>":
        return r"^(?:https?|file|ftp)://.*$"
    m = re.match(r"^(\*|https?|file|ftp)://([^/]*)(/.*)$", pattern)
    if not m:
        return None
    scheme, host, path = m.groups()
    scheme_re = "https?" if scheme == "*" else re.escape(scheme)
    if host == "*":
        host_re = "[^/]*"
    elif host.startswith("*."):
        host_re = r"(?:[^/]+\.)?" + re.escape(host[2:])
    else:
        host_re = re.escape(host)
    path_re = ".*".join(re.escape(p) for p in path.split("*"))
    return f"^{scheme_re}://{host_re}{path_re}$"


def _regexes(meta: Dict[str, List[str]], include_keys: Iterable[str]) -> List[str]:
    out: List[str] = []
    for key in include_keys:
        for value in meta.get(key, []):
            if key in ("match", "exclude-match"):
                rx = _match_to_regex(value)
                if rx is None:
                    logger.warning("TMScript: ignoring invalid @%s pattern '%s'", key, value)
                    continue
            else:
                rx = _glob_to_regex(value)
            out.append(rx)
    return out


_WRAPPER = r"""(function () {
  var __tm = %(info)s;
  function __any(list) {
    for (var i = 0; i < list.length; i++) {
      try { if (new RegExp(list[i]).test(location.href)) return true; } catch (e) {}
    }
    return false;
  }
  if (__tm.includes.length && !__any(__tm.includes)) return;
  if (__any(__tm.excludes)) return;
  if (__tm.noframes && window.top !== window.self) return;
  var __prefix = "__GM_" + __tm.name + "_";
  var GM_info = { script: { name: __tm.name, namespace: "", version: __tm.version, description: __tm.description }, scriptHandler: "VideoPanel", version: "1" };
  function GM_log() { console.log.apply(console, ["[" + __tm.name + "]"].concat([].slice.call(arguments))); }
  function GM_addStyle(css) {
    var s = document.createElement("style");
    s.textContent = css;
    (document.head || document.documentElement).appendChild(s);
    return s;
  }
  function GM_getValue(key, def) {
    var v = window.localStorage.getItem(__prefix + key);
    if (v === null) return def;
    try { return JSON.parse(v); } catch (e) { return def; }
  }
  function GM_setValue(key, value) { window.localStorage.setItem(__prefix + key, JSON.stringify(value)); }
  function GM_deleteValue(key) { window.localStorage.removeItem(__prefix + key); }
  function GM_listValues() {
    var keys = [];
    for (var i = 0; i < window.localStorage.length; i++) {
      var k = window.localStorage.key(i);
      if (k.indexOf(__prefix) === 0) keys.push(k.substring(__prefix.length));
    }
    return keys;
  }
  var unsafeWindow = window;
  try {
    (function () {
%(code)s
    }).call(window);
  } catch (e) {
    console.error("[" + __tm.name + "] script error:", e);
  }
})();
//# sourceURL=%(source_url)s
"""


def load_tm_script(path: Path) -> Optional[TMScript]:
    """Read and wrap a user script. Returns None (after logging) if it cannot be loaded."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        logger.error("TMScript: cannot read '%s': %s", path, e)
        return None

    meta = parse_header(text)
    name = (meta.get("name") or [path.stem])[0]

    for key in _UNSUPPORTED_KEYS:
        if key in meta:
            logger.warning("TMScript '%s': @%s is not supported and is ignored", name, key)
    used = set(re.findall(r"\bGM_\w+", text)) - _SUPPORTED_GM
    if used or re.search(r"\bGM\.\w+", text):
        logger.warning("TMScript '%s': unsupported GM API used: %s", name, ", ".join(sorted(used)) or "GM.*")

    run_at = (meta.get("run-at") or ["document-idle"])[0].lower()
    if run_at not in _RUN_AT:
        logger.warning("TMScript '%s': unknown @run-at '%s', using document-idle", name, run_at)
        run_at = "document-idle"

    info = {
        "name": name,
        "version": (meta.get("version") or [""])[0],
        "description": (meta.get("description") or [""])[0],
        "includes": _regexes(meta, ("match", "include")),
        "excludes": _regexes(meta, ("exclude", "exclude-match")),
        "noframes": "noframes" in meta,
    }
    source = _WRAPPER % {
        "info": json.dumps(info),
        "code": text,
        "source_url": "tmscript/" + re.sub(r"[^\w.-]", "_", path.name),
    }
    return TMScript(name=name, source=source, injection_point=_RUN_AT[run_at], path=path, meta=meta)


def resolve_script_path(value: str, base_dirs: Iterable[Optional[Path]]) -> Optional[Path]:
    """Find a TMScript file: absolute, or relative to the layout directories, then the CWD."""
    p = Path(value).expanduser()
    if p.is_absolute():
        return p if p.is_file() else None
    for base in [*base_dirs, Path.cwd()]:
        if base is not None and (Path(base) / p).is_file():
            return (Path(base) / p).resolve()
    return None
