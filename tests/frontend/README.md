# Frontend tests

The dashboard and shared-appearance tests live here; their real JSX, CSS, vendor
compiler and browser assets stay under `ui_kits/`.

Run the seven offline Node files from any working directory:

```powershell
node D:/Tradelatest/tests/frontend/run.cjs
```

The native runner currently reports eleven cases: six assertion scripts counted at
file level and five explicitly named appearance cases. Console assertion totals are
not additional Node cases. The runner excludes every `.smoke.js`/`.smoke.cjs` file.

For the shared appearance module's native Node line/branch/function coverage:

```powershell
node tests/frontend/run.cjs --experimental-test-coverage --test-coverage-include=ui_kits/shared/appearance.js
```

This narrow Node metric excludes JSX helpers compiled into VM contexts and browser
execution. It is separate from Python statement/branch coverage and does not measure
the whole frontend or bytecode instructions.

`crt_dashboard/strategy-playground.smoke.cjs` is an explicit standalone Playwright
browser test using its own declared API fixtures. It needs a preinstalled Playwright
module (`PLAYWRIGHT_MODULE` may name its absolute path) and defaults to installed
Microsoft Edge. The external validation harness uses installed Chromium through a
runtime adapter and redirects screenshots outside the repository; no downloads or
backend startup are needed for this fixture smoke.

`crt_dashboard/client-workspace.smoke.js` and `shared/appearance.smoke.js` retain the
`async (page) => ...` entry point for Playwright MCP's `browser_run_code_unsafe`.
Pass their absolute paths through `filename`. Both need the dashboard at port 8787;
the workspace suite additionally needs saved XAUUSD run evidence and may optionally
exercise a second run/research report. Missing prerequisites are pending checks,
not passes. These browser functions are outside default pytest and Node selection.
