# TMScript: user scripts for URLRotation pages

Each `URLRotation` item (`URL` or `HomeAssistant`) can inject a Tampermonkey-style script:

```yaml
URLRotation:
  - URL: "https://www.windy.com/"
    DurationSeconds: 10
    TMScript: "examples/example_tmscript.user.js"
```

Relative paths are looked up next to the layout file, then in the current directory.
The file is read once at startup. Restart the app after editing it.
Errors (missing file, unsupported API) are logged and the page still loads.

Write and debug the script in a browser with Tampermonkey, then point `TMScript` at the same file.

## Supported
- Header: `@name`, `@description`, `@version`, `@match`, `@include` (glob or `/regex/`), `@exclude`, `@exclude-match`, `@noframes`
- `@run-at`: `document-start`, `document-body` / `document-end` (DOM ready), `document-idle` (default)
- API: `unsafeWindow`, `GM_addStyle`, `GM_log`, `GM_getValue`, `GM_setValue`, `GM_deleteValue`, `GM_listValues`, `GM_info`
- The script runs in the page's own JavaScript world, so `unsafeWindow` is `window`.
- A script without `@match`/`@include` runs on every page loaded by the item.

## Not supported
`@require`, `@resource`, `GM_xmlhttpRequest`, `GM_openInTab`, the `GM.*` promise API and other GM functions. A warning is logged when they are used.
