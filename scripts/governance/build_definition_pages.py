"""Build the four registry-view definition pages in HtmlArtifacts/ from the repository's sources.

Pages (file names are kept so existing links keep working):
    fm_id_values.html                      every registered FM entry and its formula
    fm_schema_names_aliases_formulas.html  names, aliases, accepted review wording, inputs, non-FM words
    fm_formula_hardcoded_constants.html    config-bound keys (active-config values) + values declared in code
    mkt_semantic_formulas.html             every MKT-* meaning contract

Sources (the only inputs; nothing is copied by hand):
    configs/formulas/market_ontology.yaml     via features.registry.load_ontology
    configs/formulas/fm_review_ledger.yaml    accepted review wording
    configs/formulas/concept_contracts.yaml   MKT-* contracts
    configs/production/<ACTIVE_VERSION>.json  via config_layer.production_config.get_full_config_dict

The generator owns every byte of a page EXCEPT the shared research-navigation strip between
``<!-- research-nav:start -->`` and ``<!-- research-nav:end -->``, which other tools maintain; it is
carried over verbatim from the page on disk. Output is deterministic (no timestamps, no hashes), so
``--check`` fails only when a source changed and the pages were not rebuilt.

    python scripts/governance/build_definition_pages.py --write
    python scripts/governance/build_definition_pages.py --check

Floor: tests/governance/test_definition_pages.py. Grants no authority; the registry stays the source.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

PAGES_DIR = REPO / "HtmlArtifacts"
SCRIPT_REL = "scripts/governance/build_definition_pages.py"
ONTOLOGY_REL = "configs/formulas/market_ontology.yaml"
LEDGER_REL = "configs/formulas/fm_review_ledger.yaml"
CONCEPTS_REL = "configs/formulas/concept_contracts.yaml"

NAV_START = "<!-- research-nav:start -->"
NAV_END = "<!-- research-nav:end -->"
_NAV_RE = re.compile(re.escape(NAV_START) + r".*?" + re.escape(NAV_END), re.S)
_FM_ID = re.compile(r"FM-\d{3}")
_PLACEHOLDER = re.compile(r"<([A-Za-z_][\w]*(?:\.[\w]+)+)>")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# Review verdicts that bind a submitted name to an FM id as an accepted name.
ACCEPTED_REVIEW = ("CANONICAL_NAME", "ALIAS_OF_EXISTING")
# Node fields that name a config key (value, list of values, or the parameter contract's binding).
CONFIG_KEY_FIELDS = ("config_key", "config_keys", "lookback_config_key")
# Operator / function / literal words that are never feature references in formula text.
FUNCTION_WORDS = frozenset("""
abs max min clip if else and or not in is nan inf none true false sqrt log exp sign tanh
rolling mean sum std var shift diff ewm span window median quantile rank pct_change where
len count any all round floor ceil int float bool mod per of the to by for with from at as
""".split())


@dataclass(frozen=True)
class Node:
    fm_id: str
    section: str
    name: str
    spec: dict

    @property
    def sort_key(self) -> tuple:
        return (int(self.fm_id[3:]), self.section, self.name)


@dataclass
class Sources:
    ontology: dict
    ledger: dict
    concepts: dict
    config: dict
    active_version: str
    nodes: list[Node] = field(default_factory=list)
    duplicate_ids: set[str] = field(default_factory=set)
    by_name: dict[str, list[str]] = field(default_factory=dict)
    by_alias: dict[str, list[str]] = field(default_factory=dict)


# ── source loading ────────────────────────────────────────────────────────────────────────────

def load_sources() -> Sources:
    import yaml
    from features.registry import load_ontology
    from config_layer.production_config import get_active_version, get_full_config_dict

    ontology = load_ontology()
    ledger = yaml.safe_load((REPO / LEDGER_REL).read_text(encoding="utf-8"))
    concepts = yaml.safe_load((REPO / CONCEPTS_REL).read_text(encoding="utf-8"))
    src = Sources(ontology=ontology, ledger=ledger, concepts=concepts,
                  config=get_full_config_dict(), active_version=get_active_version())
    index_sources(src)
    return src


def index_sources(src: Sources) -> None:
    nodes = []
    for section, entries in src.ontology.items():
        if not isinstance(entries, dict):
            continue
        for name, spec in entries.items():
            if isinstance(spec, dict) and isinstance(spec.get("id"), str) and _FM_ID.fullmatch(spec["id"]):
                nodes.append(Node(spec["id"], section, name, spec))
    nodes.sort(key=lambda n: n.sort_key)
    counts: dict[str, int] = defaultdict(int)
    by_name: dict[str, list[str]] = defaultdict(list)
    by_alias: dict[str, list[str]] = defaultdict(list)
    for n in nodes:
        counts[n.fm_id] += 1
        if n.fm_id not in by_name[n.name]:
            by_name[n.name].append(n.fm_id)
        for alias in n.spec.get("aliases") or []:
            if isinstance(alias, str) and n.fm_id not in by_alias[alias]:
                by_alias[alias].append(n.fm_id)
    src.nodes = nodes
    src.duplicate_ids = {i for i, c in counts.items() if c > 1}
    src.by_name = dict(by_name)
    src.by_alias = dict(by_alias)


# ── shared rendering ──────────────────────────────────────────────────────────────────────────

CSS = (
    ":root{color-scheme:dark}body{background:#111827;color:#e8eef8;font:14px/1.6 system-ui;margin:0}"
    "main{margin:24px}small{display:block;color:#b2c4dc}code{color:#cfe3ff}"
    ".bar{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0;align-items:center}"
    "input,select{font:inherit;padding:8px;background:#21314b;color:inherit;border:1px solid #60738d;border-radius:6px}"
    ".scroll{overflow:auto}table{border-collapse:collapse;width:100%}"
    "td,th{border:1px solid #3b4b63;padding:10px;vertical-align:top;text-align:left}th{background:#23344c;position:sticky;top:0}"
    "pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;margin:0;min-width:260px}"
    "summary{color:#a4ceff;cursor:pointer}.gen{padding:12px 16px;background:#1b2940;border-radius:10px;color:#b2c4dc}"
    ".flag{display:inline-block;margin-top:4px;padding:1px 7px;border-radius:9px;background:#5b2330;color:#ffd5dc;font-size:12px}"
    ".muted{color:#8da2bf}[hidden]{display:none!important}"
)

FILTER_JS = (
    "<script>(()=>{const q=document.getElementById('q'),s=document.getElementById('sect'),"
    "f=document.getElementById('flag'),c=document.getElementById('count'),"
    "rows=[...document.querySelectorAll('tbody tr')];function go(){const t=(q.value||'').toLowerCase();let n=0;"
    "for(const r of rows){const ok=(!t||r.textContent.toLowerCase().includes(t))&&(!s||!s.value||r.dataset.section===s.value)"
    "&&(!f||!f.value||r.dataset.flag===f.value);r.hidden=!ok;if(ok)n++}c.textContent=n+' of '+rows.length+' rows shown'}"
    "for(const e of [q,s,f])if(e)e.addEventListener('input',go);go()})()</script>"
)


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def as_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True, default=str)


def generated_note(sources: list[str]) -> str:
    links = ", ".join(f"<code>{esc(s)}</code>" for s in sources)
    return (f'<p class="gen">Generated from {links} by <code>{SCRIPT_REL}</code>. '
            "Do not edit this page by hand: change the source, then run "
            f"<code>python {SCRIPT_REL} --write</code>. "
            "<code>tests/governance/test_definition_pages.py</code> fails while the page and its sources disagree.</p>")


def page(title: str, nav: str, body: str, sources: list[str], with_filter: bool = True) -> str:
    return (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{esc(title)}</title><style>{CSS}</style></head><body>\n"
        f"<!-- GENERATED by {SCRIPT_REL}; edit the sources, not this file -->\n"
        f"{nav}\n<main><h1>{esc(title)}</h1>{generated_note(sources)}{body}</main>"
        f"{FILTER_JS if with_filter else ''}</body></html>\n"
    )


def filter_bar(sections: list[str] | None, flag_label: str | None, flag_values: list[str] | None) -> str:
    out = ['<div class="bar"><input id="q" placeholder="Search" aria-label="Search">']
    if sections:
        opts = "".join(f'<option value="{esc(s)}">{esc(s)}</option>' for s in sections)
        out.append(f'<select id="sect" aria-label="Section"><option value="">All sections</option>{opts}</select>')
    if flag_label and flag_values:
        opts = "".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in flag_values)
        out.append(f'<select id="flag" aria-label="{esc(flag_label)}"><option value="">{esc(flag_label)}: all</option>{opts}</select>')
    out.append('<span id="count" class="muted"></span></div>')
    return "".join(out)


def dup_flag(src: Sources, fm_id: str) -> str:
    if fm_id not in src.duplicate_ids:
        return ""
    others = sorted(f"{n.section}/{n.name}" for n in src.nodes if n.fm_id == fm_id)
    return f'<span class="flag" title="{esc("; ".join(others))}">Duplicate id: {len(others)} registry entries</span>'


EQUATION_MAP_PAGE = "equation_map.html"  # built by scripts/analysis/build_equation_map.py --publish


def row_id(n: Node, seen: set[str]) -> str:
    """`id="FM-xxx"` on the first row of each id, so other pages can link to a definition."""
    if n.fm_id in seen:
        return ""
    seen.add(n.fm_id)
    return f' id="{n.fm_id}"'


def flow_link(fm_id: str) -> str:
    return (f'<small><a href="{EQUATION_MAP_PAGE}#{fm_id}">where the trade flow reads it</a></small>')


def section_order(src: Sources) -> list[str]:
    seen: list[str] = []
    for n in src.nodes:
        if n.section not in seen:
            seen.append(n.section)
    return sorted(seen)


def coverage_line(src: Sources) -> str:
    ids = {n.fm_id for n in src.nodes}
    return (f"<p>{len(ids)} FM ids · {len(src.nodes)} registry entries · "
            f"{len(src.duplicate_ids)} ids used by more than one entry"
            + (f" ({', '.join(sorted(src.duplicate_ids))})" if src.duplicate_ids else "") + "</p>")


# ── page 1: FM id and value ───────────────────────────────────────────────────────────────────

def render_fm_id_values(src: Sources, nav: str) -> str:
    rows, seen = [], set()
    for n in src.nodes:
        flag = "duplicate" if n.fm_id in src.duplicate_ids else "unique"
        rows.append(
            f'<tr{row_id(n, seen)} data-section="{esc(n.section)}" data-flag="{flag}"><td><code>{n.fm_id}</code>'
            f'{dup_flag(src, n.fm_id)}{flow_link(n.fm_id)}</td>'
            f"<td><code>{esc(n.name)}</code></td><td>{esc(n.section)}</td>"
            f"<td><pre>{esc(as_text(n.spec.get('formula')))}</pre></td></tr>"
        )
    body = (coverage_line(src)
            + "<p>Value is the registry <code>formula</code> field, verbatim. One row per registry entry, sorted by id. "
              f'Each id links to the <a href="{EQUATION_MAP_PAGE}">equation map</a>, which shows the CRT states and '
              "strategies that read it.</p>"
            + filter_bar(section_order(src), "Id", ["unique", "duplicate"])
            + '<div class="scroll"><table><thead><tr><th>FM id</th><th>Name</th><th>Section</th><th>Value (formula)</th>'
            + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
    return page("FM id and value", nav, body, [ONTOLOGY_REL])


# ── page 2: names, aliases, formulas ──────────────────────────────────────────────────────────

def _formula_text(spec: dict) -> str:
    return as_text(spec.get("formula"))


def _strip_comment(text: str) -> str:
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def resolve(src: Sources, name: str) -> list[str]:
    return src.by_name.get(name) or src.by_alias.get(name) or []


def recursive_leaves(src: Sources, n: Node) -> list[str]:
    """FM ids with no declared inputs, reached by following depends_on from n."""
    by_id: dict[str, list[Node]] = defaultdict(list)
    for m in src.nodes:
        by_id[m.fm_id].append(m)
    leaves: set[str] = set()
    seen: set[str] = set()
    stack = [d for d in (n.spec.get("depends_on") or []) if isinstance(d, str)]
    while stack:
        dep = stack.pop()
        if dep in seen:
            continue
        seen.add(dep)
        for fm in resolve(src, dep):
            for m in by_id[fm]:
                deps = [d for d in (m.spec.get("depends_on") or []) if isinstance(d, str)]
                if deps:
                    stack.extend(deps)
                else:
                    leaves.add(f"{m.fm_id} {m.name}")
    return sorted(leaves, key=lambda s: (int(s[3:6]), s))


def non_fm(src: Sources, n: Node) -> dict[str, list[str]]:
    formula = _formula_text(n.spec)
    deps = [d for d in (n.spec.get("depends_on") or []) if isinstance(d, str)]
    params = sorted(set(_PLACEHOLDER.findall(formula)))
    unregistered = sorted({d for d in deps if not resolve(src, d)})
    words = set(_WORD.findall(_PLACEHOLDER.sub(" ", _strip_comment(formula))))
    known = set(deps) | {p.split(".")[-1] for p in params}
    unmatched = sorted(w for w in words
                       if w.lower() not in FUNCTION_WORDS and w not in known and not resolve(src, w)
                       and not _FM_ID.fullmatch(w))
    return {"Config parameters": params, "Unregistered declared inputs": unregistered,
            "Unmatched formula words": unmatched}


def accepted_wording(src: Sources) -> dict[str, dict[str, list[str]]]:
    out: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for r in src.ledger.get("records") or []:
        if r.get("semantic") in ACCEPTED_REVIEW and r.get("bound_id") and r.get("exact_name"):
            out[r["bound_id"]][r["exact_name"]].append(f"R{r.get('round')} {r.get('reviewer')}")
    return out


def render_names_aliases_formulas(src: Sources, nav: str) -> str:
    wording = accepted_wording(src)
    rows, seen = [], set()
    n_non = 0
    for n in src.nodes:
        aliases = [a for a in (n.spec.get("aliases") or []) if isinstance(a, str)]
        alias_html = "<br>".join(esc(a) for a in aliases) or '<span class="muted">none</span>'
        reviews = wording.get(n.fm_id) or {}
        if reviews:
            items = "".join(f"<p>{esc(name)}<small>{esc(' · '.join(who))}</small></p>"
                            for name, who in sorted(reviews.items(), key=lambda kv: (-len(kv[1]), kv[0])))
            alias_html += f"<details><summary>Accepted review wording ({len(reviews)})</summary>{items}</details>"
        deps = [d for d in (n.spec.get("depends_on") or []) if isinstance(d, str)]
        direct = "<br>".join(f"{esc(d)} → {esc(', '.join(resolve(src, d)) or 'not registered')}" for d in deps)
        leaves = recursive_leaves(src, n)
        inputs = (f"<b>Direct declared inputs</b><br>{direct or '<span class=muted>none</span>'}"
                  f"<hr><b>Recursive source inputs</b><br>{'<br>'.join(esc(x) for x in leaves) or '<span class=muted>none</span>'}")
        nf = non_fm(src, n)
        words = nf.pop("Unmatched formula words")
        has = any(nf.values())
        n_non += has
        nf_html = ("<b>Yes</b>" + "".join(f"<br><small>{esc(k)}</small>{esc(', '.join(v))}" for k, v in nf.items() if v)
                   if has else "<b>No</b>")
        if words:
            nf_html += (f"<details><summary>Other formula words ({len(words)}, not counted)</summary>"
                        f"{esc(', '.join(words))}</details>")
        rows.append(
            f'<tr{row_id(n, seen)} data-section="{esc(n.section)}" data-flag="{"yes" if has else "no"}">'
            f"<td><code>{n.fm_id}</code>{dup_flag(src, n.fm_id)}{flow_link(n.fm_id)}</td>"
            f"<td><code>{esc(n.name)}</code><small>{esc(n.section)}</small></td><td>{alias_html}</td>"
            f"<td><pre>{esc(_formula_text(n.spec))}</pre></td><td>{inputs}</td><td>{nf_html}</td></tr>"
        )
    body = (coverage_line(src)
            + f"<p>Active config: <code>{esc(src.active_version)}</code> · {n_non} entries cite a config "
              "parameter or an unregistered input.</p>"
            + f'<p>Each id links to the <a href="{EQUATION_MAP_PAGE}">equation map</a>: the CRT states and strategies '
              "that read it, on the way from candle to sized trade.</p>"
            + "<p><b>Alias names</b> are the registry <code>aliases</code>; accepted review wording comes from the "
              f"review ledger (verdict {' or '.join(ACCEPTED_REVIEW)}). <b>NON FM exists</b> = Yes when the formula "
              "cites a config parameter or a declared input has no registry entry. Other formula words that match "
              "no registry name are listed but not counted: many formulas are prose, so most are ordinary words, "
              "local variables or parameters, not missing features.</p>"
            + filter_bar(section_order(src), "NON FM", ["yes", "no"])
            + '<div class="scroll"><table><thead><tr><th>FM ID</th><th>Name</th><th>Alias names</th><th>Formula</th>'
            + "<th>Inputs</th><th>NON FM exists</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
    return page("FM formula audit", nav, body, [ONTOLOGY_REL, LEDGER_REL])


# ── page 3: constants ─────────────────────────────────────────────────────────────────────────

_MISSING = object()


def config_value(config: dict, dotted: str):
    cur = config
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def config_citations(n: Node) -> list[tuple[str, str]]:
    """(key, where it is cited) for every config key a node names."""
    out: list[tuple[str, str]] = []
    for key in _PLACEHOLDER.findall(_formula_text(n.spec)):
        out.append((key, "formula"))
    for f in CONFIG_KEY_FIELDS:
        v = n.spec.get(f)
        for key in ([v] if isinstance(v, str) else v if isinstance(v, list) else []):
            if isinstance(key, str):
                out.append((key, f))
    pc = n.spec.get("parameter_contract")
    binding = pc.get("config_binding") if isinstance(pc, dict) else None
    if isinstance(binding, str):
        out.append((binding, "parameter_contract.config_binding"))
    elif isinstance(binding, list) and binding and all(isinstance(p, str) for p in binding):
        out.append((".".join(binding), "parameter_contract.config_binding"))
    seen: set[tuple[str, str]] = set()
    return [c for c in out if not (c in seen or seen.add(c))]


def render_constants(src: Sources, nav: str) -> str:
    bound, declared, keys = [], [], set()
    for n in src.nodes:
        for key, where in config_citations(n):
            keys.add(key)
            v = config_value(src.config, key)
            missing = v is _MISSING
            val = '<span class="flag">absent from active config</span>' if missing else f"<code>{esc(as_text(v))}</code>"
            bound.append(
                f'<tr data-section="{esc(n.section)}" data-flag="{"absent" if missing else "present"}">'
                f"<td><code>{n.fm_id}</code> {esc(n.name)}{dup_flag(src, n.fm_id)}</td><td><code>{esc(key)}</code></td>"
                f"<td>{esc(where)}</td><td>{val}</td></tr>")
        pc = n.spec.get("parameter_contract")
        if isinstance(pc, dict) and not pc.get("config_binding"):
            declared.append(
                f'<tr data-section="{esc(n.section)}" data-flag="in-code">'
                f"<td><code>{n.fm_id}</code> {esc(n.name)}{dup_flag(src, n.fm_id)}</td><td>{esc(pc.get('owner'))}</td>"
                f"<td><code>{esc(as_text(pc.get('declared_value')))}</code></td><td>{esc(pc.get('unit'))}</td>"
                f"<td>{esc(pc.get('role'))}</td><td>{esc(pc.get('calibration'))}</td></tr>")
    body = (f"<p>Active config: <code>{esc(src.active_version)}</code> · {len(bound)} config citations "
            f"({len(keys)} distinct keys) · {len(declared)} values declared in the registry with no config binding.</p>"
            + filter_bar(section_order(src), "Value", ["present", "absent", "in-code"])
            + "<h2>Config-bound keys</h2><p>Keys cited in a formula (<code>&lt;section.key&gt;</code>), a "
              "<code>config_key</code>/<code>config_keys</code>/<code>lookback_config_key</code> field, or a parameter "
              "contract's <code>config_binding</code>. Value is read from the active config.</p>"
            + '<div class="scroll"><table><thead><tr><th>FM</th><th>Key name</th><th>Cited in</th><th>Active value</th>'
            + "</tr></thead><tbody>" + "".join(bound) + "</tbody></table></div>"
            + "<h2>Values declared without a config binding</h2><p>Parameter contracts whose "
              "<code>config_binding</code> is empty: the value lives in code, not in configuration.</p>"
            + '<div class="scroll"><table><thead><tr><th>FM</th><th>Owner</th><th>Declared value</th><th>Unit</th>'
            + "<th>Role</th><th>Calibration</th></tr></thead><tbody>" + "".join(declared) + "</tbody></table></div>")
    return page("FM formula constants", nav, body, [ONTOLOGY_REL, f"configs/production/{src.active_version}.json"])


# ── page 4: MKT contracts ─────────────────────────────────────────────────────────────────────

def _mkt_sort(cid: str) -> tuple:
    m = re.match(r"MKT-([A-Z])(\d+)(.*)", cid)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (cid, 0, "")


def render_mkt(src: Sources, nav: str) -> str:
    concepts = src.concepts.get("concepts") or {}
    ids = sorted((c for c in concepts if c.startswith("MKT-")), key=_mkt_sort)
    status: dict[str, int] = defaultdict(int)
    rows = []
    for cid in ids:
        c = concepts[cid] or {}
        st = str(c.get("status"))
        status[st] += 1
        auth = c.get("authority") or {}
        divs = c.get("divergences") or []
        details = (f"<details><summary>Authority · {len(divs)} divergence(s)</summary>"
                   f"<pre>{esc(as_text({'authority': auth, 'divergences': divs, 'lifecycle': c.get('lifecycle')}))}</pre></details>")
        rows.append(
            f'<tr id="{esc(cid)}" data-section="{esc(c.get("layer"))}" data-flag="{esc(st)}"><td><code>{esc(cid)}</code></td>'
            f"<td><code>{esc(c.get('canonical_name'))}</code><small>{esc(c.get('kind'))}</small>{esc(c.get('definition'))}</td>"
            f"<td>{esc(st)}</td><td><pre>{esc(as_text(c.get('rule')))}</pre></td>"
            f"<td>{esc(', '.join(map(str, c.get('inputs') or [])))}</td>"
            f"<td><pre>{esc(as_text(c.get('parameterization')))}</pre></td>"
            f"<td>{esc(as_text(c.get('absence')))}<small>{esc(as_text((c.get('identity') or {}).get('availability_rule')))}</small></td>"
            f"<td>{details}</td></tr>")
    counts = " · ".join(f"{v} {k.lower()}" for k, v in sorted(status.items()))
    layers = sorted({str((concepts[c] or {}).get("layer")) for c in ids})
    body = (f"<p>{len(ids)} identities · {counts}</p><p>Rule text is the contract's <code>rule</code> field, verbatim. "
            "ACCEPTED describes the meaning contract; it does not prove an implemented producer or a live signal exists.</p>"
            + filter_bar(layers, "Status", sorted(status))
            + '<div class="scroll"><table><thead><tr><th>MKT ID</th><th>Name / definition</th><th>Status</th>'
            + "<th>Formula / canonical rule</th><th>Inputs</th><th>Parameters</th><th>Availability / absence</th>"
            + "<th>Authority</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
    return page("MKT semantic formulas and rules", nav, body, [CONCEPTS_REL])


# ── build / check ─────────────────────────────────────────────────────────────────────────────

RENDERERS = {
    "fm_id_values.html": render_fm_id_values,
    "fm_schema_names_aliases_formulas.html": render_names_aliases_formulas,
    "fm_formula_hardcoded_constants.html": render_constants,
    "mkt_semantic_formulas.html": render_mkt,
}


def existing_nav(path: Path) -> str:
    """The shared navigation strip from the page on disk, verbatim; empty if absent."""
    if not path.exists():
        return ""
    m = _NAV_RE.search(path.read_text(encoding="utf-8", errors="replace"))
    return m.group(0) if m else ""


def render_all(src: Sources, pages_dir: Path = PAGES_DIR) -> dict[str, str]:
    return {name: fn(src, existing_nav(pages_dir / name)) for name, fn in RENDERERS.items()}


def _norm(text: str) -> str:
    return text.replace("\r\n", "\n")


def stale_pages(src: Sources, pages_dir: Path = PAGES_DIR) -> list[str]:
    out = []
    for name, text in render_all(src, pages_dir).items():
        p = pages_dir / name
        if not p.exists() or _norm(p.read_text(encoding="utf-8")) != _norm(text):
            out.append(name)
    return out


def write_all(src: Sources, pages_dir: Path = PAGES_DIR) -> list[str]:
    written = []
    for name, text in render_all(src, pages_dir).items():
        p = pages_dir / name
        if not p.exists() or _norm(p.read_text(encoding="utf-8")) != _norm(text):
            p.write_text(text, encoding="utf-8", newline="\n")
            written.append(name)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="rebuild pages that differ from their sources")
    mode.add_argument("--check", action="store_true", help="exit 1 if any page differs from its sources")
    args = ap.parse_args(argv)
    src = load_sources()
    if args.check:
        stale = stale_pages(src)
        for name in stale:
            print(f"STALE {name}")
        print("OK" if not stale else f"{len(stale)} page(s) out of date; run --write")
        return 1 if stale else 0
    written = write_all(src)
    for name in written:
        print(f"WROTE {name}")
    print(f"{len(written)} page(s) rewritten, {len(RENDERERS) - len(written)} already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
