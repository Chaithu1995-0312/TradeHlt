#!/usr/bin/env python3
"""Refresh the flow atlas and its local repository document indexes."""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
ATLAS = ROOT / "HtmlArtifacts" / "system_flow_atlas.html"
MARKDOWN_VIEWER = ATLAS.with_name("markdown_viewer.html")
SNAPSHOT = ROOT / "docs/research/system_flow_atlas.sources.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def declared_keys(row: dict) -> set[str]:
    keys = (row['spec'].get('lineage') or {}).get('vector_key')
    keys = keys if isinstance(keys, list) else [keys]
    return {key for key in [row['name'], *keys] if isinstance(key, str)}


def collect_strategy_usage(root: Path, rows: list[dict]) -> dict:
    """Bounded source references, never a claim of semantic/runtime equivalence.

    Read the orchestrator registry without importing/instantiating strategies.
    Follow class/base helpers; resolve literal feature/candle keys and explicitly
    imported FM callables. Aliases and ambiguous names remain review candidates.
    Dynamic keys and external helper internals are not silently called unused.
    """
    directory = root / 'src/strategies'
    paths = [directory / 'strategy_orchestrator.py', directory / 'base_strategy.py']
    trees = {}
    sources = {}

    def tree(path):
        if path not in trees:
            trees[path] = ast.parse(path.read_text(encoding='utf-8-sig'))
            sources[path.relative_to(root).as_posix()] = sha256(path)
        return trees[path]

    registry_tree = tree(paths[0])
    imports = {a.asname or a.name: (n.module, a.name)
               for n in registry_tree.body if isinstance(n, ast.ImportFrom)
               for a in n.names}
    registry = next(n.value for n in registry_tree.body
                    if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)
                    and n.target.id == '_STRATEGY_CLASSES')
    base = next(n for n in tree(paths[1]).body if isinstance(n, ast.ClassDef) and n.name == 'BaseStrategy')
    exact, aliases, callables = {}, {}, {}
    for row in rows:
        for key in declared_keys(row):
            exact.setdefault(key, set()).add(row['id'])
        for key in row['aliases']:
            aliases.setdefault(key, set()).add(row['id'])
        impl = row['spec'].get('impl')
        if isinstance(impl, str):
            callables.setdefault(impl.removeprefix('features.'), set()).add(row['id'])

    evidence, unresolved, strategies = [], [], []

    def literal(node):
        return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None

    for sid_node, cls_node in zip(registry.keys, registry.values):
        sid, cls_name = literal(sid_node), cls_node.id
        module, original = imports[cls_name]
        path = root / 'src' / (module.replace('.', '/') + '.py')
        parsed = tree(path)
        cls = next(n for n in parsed.body if isinstance(n, ast.ClassDef) and n.name == original)
        pool = {n.name: (paths[1], n) for n in base.body if isinstance(n, ast.FunctionDef)}
        pool.update({n.name: (path, n) for n in cls.body if isinstance(n, ast.FunctionDef)})
        pool.update({n.name: (path, n) for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name not in pool})
        todo, seen = ['compute'], set()
        strategies.append({'id': sid, 'class': original, 'path': path.relative_to(root).as_posix(),
                           'status': 'REGISTERED_SOURCE; runtime enablement and contribution not evaluated'})
        while todo:
            name = todo.pop()
            if name in seen or name not in pool or name in {'_x', '_label'}:
                continue
            seen.add(name)
            current_path, fn = pool[name]
            current_tree = tree(current_path)
            bindings = {a.asname or a.name: (n.module or '') + '.' + a.name
                        for n in ast.walk(current_tree) if isinstance(n, ast.ImportFrom)
                        for a in n.names}
            lambdas = {n.targets[0].id: n.value for n in ast.walk(fn)
                       if isinstance(n, ast.Assign) and len(n.targets) == 1
                       and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Lambda)}
            getters = {key for key, lam in lambdas.items()
                       if isinstance(lam.body, ast.Call) and isinstance(lam.body.func, ast.Attribute)
                       and lam.body.func.attr in {'_x', '_label'}}
            targets = {key for key, lam in lambdas.items()
                       if isinstance(lam.body, ast.Call) and isinstance(lam.body.func, ast.Name)
                       and bindings.get(lam.body.func.id) == 'features.structural_target_context.available_target_price'}

            def record(node, key, relation, ids=None):
                candidates = sorted(ids if ids is not None else exact.get(key, set()))
                item = {'strategy': sid, 'key': key, 'relation': relation,
                        'path': current_path.relative_to(root).as_posix(), 'line': node.lineno,
                        'method': name, 'expression': ast.unparse(node),
                        'candidate_ids': candidates or sorted(aliases.get(key, set()))}
                if len(candidates) == 1:
                    item.update(fm_id=candidates[0], resolution='EXACT_DECLARATION_REFERENCE')
                    evidence.append(item)
                else:
                    item['resolution'] = 'AMBIGUOUS' if candidates else 'UNRESOLVED_OR_ALIAS_ONLY'
                    unresolved.append(item)

            for node in ast.walk(fn):
                if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in {'features', 'feat', 'candle'}:
                    key = literal(node.slice)
                    if key:
                        record(node, key, 'CANDLE_FIELD' if node.value.id == 'candle' else 'FEATURE_KEY')
                    else:
                        unresolved.append({'strategy': sid, 'path': current_path.relative_to(root).as_posix(),
                                           'line': node.lineno, 'method': name, 'expression': ast.unparse(node),
                                           'resolution': 'DYNAMIC_KEY; no inferred FM link'})
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                attr = func.attr if isinstance(func, ast.Attribute) else None
                holder = func.value.id if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) else None
                callee = func.id if isinstance(func, ast.Name) else None
                if attr and holder in {'self', 'BaseStrategy'}:
                    todo.append(attr)
                    if attr in {'_x', '_label'} and len(node.args) > 1 and literal(node.args[1]):
                        record(node, literal(node.args[1]), 'STRICT_FEATURE_KEY')
                if callee in pool:
                    todo.append(callee)
                if attr == 'get' and holder in {'features', 'feat', 'candle'} and node.args and literal(node.args[0]):
                    record(node, literal(node.args[0]), 'CANDLE_FIELD' if holder == 'candle' else 'FEATURE_KEY')
                if callee in getters and node.args and literal(node.args[0]):
                    record(node, literal(node.args[0]), 'STRICT_FEATURE_KEY')
                if callee in targets and len(node.args) > 1 and literal(node.args[1]):
                    helper_path = root / 'src/features/structural_target_context.py'
                    tree(helper_path)
                    record(node, literal(node.args[1]), 'TYPED_CONTEXT_PRICE_KEY')
                if callee in bindings:
                    reference = bindings[callee].removeprefix('features.')
                    if reference in callables:
                        record(node, bindings[callee], 'DECLARED_CALLABLE_REFERENCE', callables[reference])
    # Repeated visits through inherited helpers retain one precise source site per strategy.
    def unique(items):
        return list({json.dumps(item, sort_keys=True): item for item in items}.values())
    return {'strategies': strategies, 'evidence': unique(evidence), 'unresolved': unique(unresolved),
            'sources': sources, 'scope': 'Literal reads and declared callable references reachable in a bounded static helper walk from compute. Branch execution, external helper internals, dynamic collections, runtime enablement, weights, semantic conformance and economic validity are not established.'}


def refresh_feature_usage(data: dict, content: str) -> tuple[dict, str]:
    """Rebuild the requested column and its drawer in both atlas presentations."""
    from html import escape
    import yaml
    rows = [row for row in data['registry'] if row['id'].startswith('FM-')]
    usage = collect_strategy_usage(ROOT, rows)
    resolver_path = ROOT / 'configs/formulas/market_crt_states.yaml'
    resolver = yaml.safe_load(resolver_path.read_text(encoding='utf-8'))
    data['resolver_states'] = resolver['states']
    data['feature_state_references'] = resolver['feature_states']
    usage['sources']['configs/formulas/market_crt_states.yaml'] = sha256(resolver_path)
    usage['sources']['scripts/atlas_update.py'] = sha256(Path(__file__))
    data['strategy_usage_review'] = usage
    data['strategies_source'] = 'Current source-bound atlas projection; see strategy_usage_review for exact sites, hashes, unresolved reads and limits.'
    for collection in ('features', 'registry', 'stateful'):
        for row in data[collection]:
            row['strategy_evidence'] = [item for item in usage['evidence'] if item['fm_id'] == row['id']]
            row['strategies'] = sorted({item['strategy'] for item in row['strategy_evidence']}, key=lambda s: int(s[1:]))
            row['strategy_candidates'] = [item for item in usage['unresolved'] if row['id'] in item.get('candidate_ids', [])]
            row['resolver_declarations'] = [
                {'key': key, 'declared_labels': labels,
                 'when_states': [state['name'] for state in resolver['states'] if key in (state.get('when') or {})]}
                for key, labels in resolver['feature_states'].items()
                if key in declared_keys(row)]
    label_count = sum(len(row['states']) for row in data['stateful'])
    data['feature_column_summary'] = {
        'stateful_features': len(data['stateful']), 'state_labels': label_count,
        'registered_strategies': len(usage['strategies']),
        'linked_fm_definitions': sum(bool(row['strategies']) for row in rows),
        'evidence_sites': len(usage['evidence']), 'unresolved_sites': len(usage['unresolved']),
        'semantic_certification': 'NOT_GRANTED; declaration and consumer references only',
    }
    content = re.sub(r'\d+ stateful features / \d+ labels', f"{len(data['stateful'])} stateful features / {label_count} labels", content)
    # Replace a bounded function, not arbitrary repeated strings in embedded declarations.
    start = content.index('function features(){')
    end = content.index('function stateGraph(', start)
    if not data.get('full_fm_review'):
        content = content[:start] + FEATURE_UI + '\n' + content[end:]
    # Static fallback gets the same evidence, including non-vector current identities.
    cells = []
    for row in rows:
        states = '; '.join(f"{state.get('value', '—')} → {state['name']}: {state.get('condition', '')}" for state in row['states']) or 'No enumerated states declared'
        decl = row['spec']
        candidates = sorted({item['strategy'] for item in row['strategy_candidates']}, key=lambda s: int(s[1:]))
        candidate_text = (' · Unresolved candidates: ' + ', '.join(candidates)) if candidates else ''
        cells.append('<tr><td><a href="#identity-' + escape(row['id']) + '">' + escape(row['id'] + ' · ' + row['name']) + '</a></td><td>' + escape(states) + '</td><td>' + escape(str(decl.get('missing_value_policy', 'Not declared'))) + '<br>' + escape(str(decl.get('timing', 'Not declared'))) + '</td><td>' + escape((', '.join(row['strategies']) or 'No bounded source link recorded; not proof of non-use') + candidate_text) + '</td></tr>')
    static = ('<div id="feature-usage-summary"><h2>States / declaration / Strategies</h2><p class="small">Current declared encodings and bounded strategy references. A source reference is not semantic certification or runtime activation.</p><div class="table-wrap"><table><thead><tr><th>Identity</th><th>States / conditions</th><th>Absence / timing declaration</th><th>Strategies · source references</th></tr></thead><tbody>' + ''.join(cells) + '</tbody></table></div><details><summary>Strategy reference evidence, unresolved reads and limits</summary><pre>' + escape(json.dumps(usage, indent=2, ensure_ascii=False)) + '</pre></details></div>')
    anchor = content.index('<section class="static-chapter" id="chapter-features">')
    insert = content.index('<h2>Canonical vector', anchor)
    content = content[:insert] + static + content[insert:]
    for relative, digest in usage['sources'].items():
        if not any(item.get('path', '').replace('\\', '/') == (ROOT / relative).as_posix() for item in data['sources']):
            data['sources'].append({'key': 'current atlas usage:' + relative, 'path': str(ROOT / relative),
                                    'label': 'CURRENT declaration / consumer reference', 'sha256': digest, 'href': '../' + relative})
    return data, content


FEATURE_UI = r'''function usageColumn(n){return `${n.states.length?`<div class="chips">${n.states.map(st=>`<span class="chip state" title="${E(st.condition||st.description||'Declared encoding')}">${E(st.value??'—')} → ${E(st.name)}</span>`).join('')}</div>`:`<span class="small">${n.section==='decision_chain_thresholds'?'Threshold · declared baseline '+E(n.spec.active_value)+' · search range undeclared':'No enumerated states declared'}</span>`}<div class="small" style="margin-top:7px">${E(n.spec.missing_value_policy||'Absence policy not declared')}</div>${(n.resolver_declarations||[]).map(d=>`<div class="small">Resolver <code>${E(d.key)}</code>: ${E(d.when_states.join(', ')||'declared labels only; no when: predicate')}</div>`).join('')}<div class="small" style="margin-top:7px">Strategies · bounded source references</div>${n.strategies?.length?`<div class="chips">${n.strategies.map(s=>`<span class="chip strat">${E(s)}</span>`).join('')}</div>`:'<span class="small">No bounded source link recorded; not proof of non-use.</span>'}${n.strategy_candidates?.length?`<div class="small" style="margin-top:7px">Unresolved candidates · ${E([...new Set(n.strategy_candidates.map(e=>e.strategy))].join(', '))}. Key/alias collision; inspect before linking.</div>`:''}`}
function features(){const rows=featureData(),gs=[...new Set(rows.map(x=>x.section))],f=rows.filter(n=>(!group||n.section===group)&&(!query||JSON.stringify(n).toLowerCase().includes(query.toLowerCase()))),summary=D.feature_column_summary;
return heading('02 / Measurement contracts','Every feature. Its meaning. Its states.','Inspect declared encodings, absence and timing rules, resolver declarations and source-bound strategy references. Definitions and consumer references do not certify semantic conformance or trading validity.')+
`<div class="toolbar"><div class="seg">${[['vector',D.features.length+' vector features'],['registry',D.registry.length+' registered identities'],['states',D.stateful.length+' stateful features / '+summary.state_labels+' labels']].map(([v,t])=>`<button data-scope="${v}" class="${scope===v?'active':''}">${t}</button>`).join('')}</div></div>
<div class="note info">${scope==='registry'?'Current FM definitions plus labelled historical non-FM identities. Historical declarations are not re-certified.':'Current FM meaning contracts; valid zero and unavailable remain distinct.'} Strategy tags record bounded source references across ${summary.registered_strategies} registered strategies. They do not imply activation, nonzero weight, complete transitive coverage or equal measurements.</div>
<details><summary>Coverage and unresolved strategy references · ${summary.unresolved_sites} sites</summary><p class="small">${E(D.strategy_usage_review.scope)}</p>${json(summary)}${json(D.strategy_usage_review.unresolved)}</details>
<div class="toolbar"><input id="query" class="search" aria-label="Search feature or identity" placeholder="Search name, FM / SEM / SP id, alias, state, strategy or formula…" value="${E(query)}"><select id="group" aria-label="Ontology group"><option value="">All groups</option>${gs.map(g=>`<option ${group===g?'selected':''} value="${E(g)}">${E(g)}</option>`).join('')}</select><span class="small" style="align-self:center">${f.length} of ${rows.length} entries</span></div>
<div class="table-wrap"><table><thead><tr><th>Slot / identity</th><th>Feature or rule</th><th>Group</th><th>States / declaration / Strategies</th></tr></thead><tbody>${f.length?f.map(n=>`<tr data-item="${E(n.id)}" tabindex="0" role="button" aria-label="Inspect ${E(n.name)}"><td><span class="small">${Number.isInteger(n.index)?'Slot '+n.index:'Outside vector'}</span><br><code>${E(n.id)}</code></td><td><strong>${E(n.name)}</strong><br><span class="small">${E(n.description.slice(0,175))}</span></td><td class="small">${E(n.section.replaceAll('_',' '))}</td><td>${usageColumn(n)}</td></tr>`).join(''):'<tr><td colspan="4" class="empty">No matching entries. Clear the search or choose another group.</td></tr>'}</tbody></table></div>`}
function featureDrawer(id){const n=featureData().find(n=>n.id===id);if(!n)return;const uses=(n.resolver_declarations||[]).flatMap(d=>d.when_states);openDrawer(n.section,n.name,`<div class="chips">${badge(n.id,'blue')}${badge(Number.isInteger(n.index)?'Vector slot '+n.index:'Outside vector')}${badge(n.origin||'Historical declaration')}</div><p style="margin-top:18px">${E(n.description||'No description declared.')}</p><dl><dt>Conformance</dt><dd>${E(n.spec.implementation_conformance||'HISTORICAL / NOT RE-REVIEWED')} · ${E(n.spec.semantic_equality||'UNVERIFIED')}</dd><dt>Formula / declaration</dt><dd>${n.formula?`<code>${E(n.formula)}</code>`:'See the exact declaration below.'}</dd><dt>Inputs / dependencies</dt><dd>${chips(n.depends.length?n.depends:['Not declared'])}</dd><dt>Producer</dt><dd>${json(n.producer)}</dd><dt>Units</dt><dd>${E(typeof n.unit==='object'?JSON.stringify(n.unit):n.unit)}</dd><dt>Timing / causal availability</dt><dd>${E(n.spec.timing||'Not declared')}<br>${E(n.spec.causal_availability||'Not declared')}</dd><dt>Unavailable / valid zero</dt><dd>${E(n.spec.missing_value_policy||'Not declared')}</dd><dt>Aliases · names alone do not prove equality</dt><dd>${chips(n.aliases.length?n.aliases:['None'])}</dd><dt>Declared states and conditions</dt><dd>${n.states.length?json(n.states):'No enumerated states declared.'}</dd>${n.spec.owning_formula_id?`<dt>Threshold owner / baseline</dt><dd>${E(n.spec.owning_formula_id)} · ${E(n.spec.active_value)} · ${E(n.spec.range_status)}</dd>`:''}<dt>Resolver declarations</dt><dd>${json(n.resolver_declarations||[])}</dd><dt>Resolver when: references</dt><dd>${uses.length?[...new Set(uses)].map(s=>`<button data-statejump="${E(s)}">${E(s)}</button>`).join(' '):'No exact-key when: reference recorded. This does not establish runtime non-use.'}</dd><dt>Strategies · bounded source evidence</dt><dd>${n.strategy_evidence?.length?n.strategy_evidence.map(e=>`<div class="rule"><strong>${E(e.strategy)}</strong> · ${E(e.relation)}<br><a href="../${E(e.path)}" target="_blank" rel="noopener">${E(e.path)}:${e.line}</a> · ${E(e.method)}<br><code>${E(e.expression)}</code></div>`).join(''):'No bounded source link recorded. Dynamic and external-helper reads may be unresolved.'}</dd><dt>Unresolved strategy candidates · no certified identity link</dt><dd>${n.strategy_candidates?.length?json(n.strategy_candidates):'None recorded for this identity.'}</dd></dl><p class="small">${E(D.strategy_usage_review.scope)}</p><details><summary>Complete source declaration</summary>${json(n.spec)}</details>`)}
'''


def refresh_measurement_contracts(data: dict, content: str) -> tuple[dict, str]:
    """Project current meaning definitions into BOTH atlas views.

    A new timestamp/hash on old embedded feature content is not regeneration.
    Other chapters retain their separately labelled historical scope.
    """
    import sys
    from html import escape
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "src"))
    from features.formula_registry import load_ontology
    from features.registry.semantic_contracts import iter_identities
    from features.feature_schema import SCHEMA_VERSION
    ontology = load_ontology()
    from features.registry.semantic_contracts import definition_hash
    rows = []
    for group, name, spec in iter_identities(ontology):
        lineage = spec.get("lineage") or {}
        semantics = spec.get("semantics") or {}
        rows.append({
            "id": spec["id"], "name": name, "section": group,
            "index": lineage.get("vector_index") if isinstance(lineage.get("vector_index"), int) else None,
            "description": semantics.get("description") or spec.get("description") or name,
            "aliases": spec.get("aliases") or [], "states": spec.get("states") or [],
            "formula": spec.get("formula", ""), "unit": spec.get("units", ""),
            "producer": spec.get("impl") or (spec.get("producer") or {}).get("reference", ""),
            "depends": spec.get("depends_on") or spec.get('source_inputs') or [], "spec": spec,
            "origin": "CURRENT D: definition; conformance/economic evidence is separate",
            "definition_sha256": definition_hash(spec),
        })
    group_order = ('source_inputs','rolling_indicators','structural_states','derived_metrics',
                   'primitives','feature_compositions','temporal_context','decision_chain_formulas',
                   'decision_chain_thresholds','report_metrics')
    rows.sort(key=lambda r: (group_order.index(r['section']) if r['section'] in group_order else 99, int(r['id'][3:])))
    vector = sorted((dict(r, name=r["spec"]["lineage"]["vector_key"])
                     for r in rows if r["index"] is not None), key=lambda r: r["index"])
    # Non-FM ids (SP-/SEM-) sit outside the FM semantic contract, so the loop above never sees them. The ones the
    # decision-chain registry declares are current: take them from it instead of carrying an older embedded copy.
    decision_chain = {spec["id"]: (group, name, spec)
                      for group in ("decision_chain_formulas", "decision_chain_thresholds")
                      for name, spec in (ontology.get(group) or {}).items() if not spec["id"].startswith("FM-")}

    def historical_or_current(row: dict) -> dict:
        hit = decision_chain.get(row["id"])
        if hit is None:
            return dict(row, origin="HISTORICAL integrated non-FM identity; not re-reviewed")
        group, name, spec = hit
        return dict(row, name=name, section=group, description=spec.get("description") or name,
                    formula=spec.get("formula", ""), unit=spec.get("units", ""),
                    producer=(spec.get("producer") or {}).get("reference", ""), spec=spec,
                    origin="CURRENT decision-chain registry row (non-FM id); conformance and economic evidence are separate")
    historical = [historical_or_current(r) for r in data["registry"] if not r["id"].startswith("FM-")]
    data["features"], data["registry"] = vector, rows + historical
    data["stateful"] = [r for r in rows if r["states"]]
    data["semantic_alignment"] = {
        "contract": "FM-STRUCTURAL-ALIGNMENT-V1", "feature_schema": SCHEMA_VERSION,
        "fm_definitions": len(rows), "vector_slots": len(vector),
        "historical_non_fm_definitions": len(historical),
        "acceptance": "independent semantics; no historical output parity",
        "implementation_conformance": "consult per-producer tests; a declaration is not certification",
        "pending": ["MT5 clock conflict", "historical volume provenance", "model producer conformance", "integrated decision-rule re-review"],
    }
    def table(items):
        return '<div class="table-wrap"><table><thead><tr><th>FM / slot</th><th>Measurement</th><th>Group</th><th>Unit / source</th></tr></thead><tbody>' + ''.join(
            '<tr><td><a href="#identity-'+escape(r['id'])+'">'+escape(r['id'])+'</a><br>'+str(r['index'] if r['index'] is not None else 'context')+'</td><td><strong>'+escape(r['name'])+'</strong><br>'+escape(r['description'])+'</td><td>'+escape(r['section'])+'</td><td>'+escape(r['unit'])+'</td></tr>' for r in items) + '</tbody></table></div>'
    static = ('<section class="static-chapter" id="chapter-features"><div class="eyebrow">02 / Measurement contracts</div><h1>Features &amp; meanings</h1>'
              '<p class="lede">Current FM meaning contracts. Corrected definitions may change results; no historical parity is required. Source observations, implementation conformance and trading validity remain separate.</p>'
              '<h2>Canonical vector — schema '+SCHEMA_VERSION+'</h2>'+table(vector)+
              '<h2>Complete current FM register</h2>'+table(rows))
    for r in rows + historical:
        static += '<details class="static-definition" id="identity-'+escape(r['id'])+'"><summary>'+escape(r['id']+' · '+r['name'])+'</summary><p>'+escape(r['description'])+'</p><pre>'+escape(json.dumps(r['spec'],indent=2,ensure_ascii=False))+'</pre></details>'
    static += '</section>'
    content, n = re.subn(r'<section class="static-chapter" id="chapter-features">.*?</section>(?=<section)',
                          lambda _: static, content, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError("cannot synchronize static feature chapter")
    total = str(len(data['registry']))
    content = re.sub(r'\d+ registered identities', total+' registered identities', content)
    content = re.sub(r'LOCAL SOURCE SNAPSHOT · [^<]+', 'FM CONTRACT REFRESH · 02 NOV 2026', content)
    content = content.replace("badge(scope==='registry'?'EPIC-85 integration':'D working tree')", "badge(n.origin||'Historical declaration')")
    content = content.replace("<dt>Formula / declaration</dt>", "<dt>Conformance</dt><dd>${E(n.spec.implementation_conformance||'HISTORICAL / NOT RE-REVIEWED')} · ${E(n.spec.semantic_equality||'UNVERIFIED')}</dd><dt>Formula / declaration</dt>") if '<dt>Conformance</dt>' not in content else content
    content = content.replace('Threshold · current ', 'Threshold · declared baseline ')
    content = content.replace('Includes 49 quantities + 52 thresholds', str(len(rows))+' current FMs + '+str(len(historical))+' historical non-FMs')
    content = content.replace("['277','INTEGRATED IDENTITIES'", "['"+total+"','REGISTERED IDENTITIES'")
    content = content.replace('<div class="stat">277</div>', '<div class="stat">'+total+'</div>')
    content = content.replace('Seven groups · schema v9.0', 'Seven groups · schema v'+SCHEMA_VERSION)
    content = content.replace('Schema v9.0 · fixed order', 'Schema v'+SCHEMA_VERSION+' · declared order')
    content = content.replace('EPIC-85 integration snapshot. Includes features, execution/risk behavior, predicates, unknowns and threshold identities; this is not a 277-column model vector.',
                              'Current FM definition union plus labelled historical non-FM identities. Registration is not implementation certification or a model vector.')
    content = content.replace('D: working-tree snapshot. Empty states mean unbanded here; no qualitative bins are invented.',
                              'Current D: FM contracts. Empty states mean unbanded; definition, producer conformance and economic evidence are separate.')
    data['measurement_source_history'] = data.get('measurement_source_history', data.get('sources', []))
    sources=[]
    for relative in ('configs/formulas/market_ontology.yaml','configs/formulas/mt5_measurement_contract.json',
                     'configs/formulas/decision_parameter_contracts.json',
                     'configs/formulas/fm_identity_migrations.json','src/features/feature_pipeline.py',
                     'src/features/mt5_measurements.py','src/features/semantic_equivalence.py',
                     'src/features/registry/semantic_contracts.py','src/features/derived_math.py',
                     'src/config_layer/crt_engine_v2.py','src/config_layer/semantic_parameters.py',
                     'src/config_layer/execution_planner.py','src/core/gate_intelligence.py',
                     'src/core/ultron_risk_gate.py','src/bitnet/bitnet_registry.py',
                     'src/bitnet/composition.py','src/execution/primitives/crt_exit_walk.py',
                     'src/research/gpu/exit_parity.py',
                     'src/features/level_lifecycle.py','src/features/magnitude_states.py',
                     'src/features/strategy_context.py','src/live/mt5_bridge.py',
                     'src/runtime/live_engine_hook.py','src/runtime/backtest_v2.py',
                     'src/features/smc/raw_distance.py','src/features/candle_patterns.py',
                     'src/features/candle_math.py','src/features/reward_bracket.py'):
        path=ROOT/relative
        sources.append({'key':'current FM:'+relative,'path':str(path),'label':'CURRENT FM contracts',
                        'sha256':sha256(path),'href':'../'+relative})
    data['sources']=sources
    return data, content


def refresh_decision_inventory(data: dict, content: str) -> tuple[dict, str]:
    """Rebuild the decision-chain inventory from the ontology registry, its single source of truth.

    The atlas used to carry its own copy, embedded once from the EPIC-85 integration worktree, so it kept
    describing producers after they changed. A row keeps its recorded equality proofs only while the
    producer AST those proofs ran against is still the registered one; every other field is the registry's.
    """
    import sys
    sys.path.insert(0, str(ROOT / 'src'))
    from features.formula_registry import load_ontology
    inventory = load_ontology()['decision_chain_inventory']
    previous = data.get('decision_inventory', {})
    proof_keys = ('proof_origin', 'source_proof', 'numerical_proof', 'tolerance', 'component_ids')
    rows = {}
    for name, spec in sorted(inventory.items(), key=lambda item: item[1]['row']):
        row = {**spec, 'name': name}
        old = previous.get(name, {})
        if old.get('producer', {}).get('ast_sha256') == spec['producer']['ast_sha256']:
            row.update({key: old[key] for key in proof_keys if key in old})
        rows[name] = row
    data['decision_inventory'] = rows
    body = ''.join(
        '<tr><td>' + str(row['row']) + ' \u00b7 <strong>' + escape(name) + '</strong></td><td><code>' +
        escape(row['formula_id']) + '</code></td><td>' + escape(row['unit']) + '</td><td class="small">' +
        escape(row['producer']['reference']) + '</td></tr>'
        for name, row in rows.items()
    )
    pattern = (r'(<h2>All \d+ registered decision-chain inventory steps</h2></div><div class="table-wrap"><table>'
               r'<thead>.*?</thead><tbody>)(.*?)(</tbody></table></div>)')
    content, count = re.subn(pattern, lambda m: m[1] + body + m[3], content, count=1, flags=re.S)
    if count != 1:
        raise SystemExit('decision-chain inventory table not found in the atlas')
    return data, content


def relink_worktrees(content: str) -> str:
    """Links into a retired integration worktree: point at the same repository path when it exists here."""
    def relink(match: re.Match) -> str:
        return ('file:///' + ROOT.as_posix() + '/' + match[2]) if (ROOT / match[2]).exists() else match[0]
    return re.sub(r'file:///C:/(Tradelatest-wt-[\w-]+)/([^"#]+)', relink, content)


def json_for_script(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def repository_documents() -> list[str]:
    output = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
    )
    return sorted({
        path for path in output.decode("utf-8").split("\0")
        if Path(path).suffix.lower() in {".html", ".md"} and (ROOT / path).is_file()
    }, key=str.casefold)


def update_document_indexes(data: dict, paths: list[str]) -> None:
    markdown_paths = [path for path in paths if Path(path).suffix.lower() == ".md"]
    viewer = MARKDOWN_VIEWER.read_text(encoding="utf-8")
    viewer = re.sub(
        r'(<script id="markdown-index" type="application/json">).*?(</script>)',
        lambda match: match[1] + json_for_script(markdown_paths) + match[2], viewer, count=1, flags=re.S,
    )
    MARKDOWN_VIEWER.write_text(viewer, encoding="utf-8")

    previous = {item["path"]: item for item in data["artifacts"]}
    artifacts = []
    for relative in paths:
        path = ROOT / relative
        if path.suffix.lower() != ".html" or path == ATLAS:
            continue
        entry = previous.get(relative)
        if entry is None:
            with path.open("rb") as file:
                header = file.read(65536).decode("utf-8-sig", errors="replace")
            title = re.search(r"<title[^>]*>(.*?)</title>", header, re.I | re.S)
            entry = {
                "path": relative,
                "title": " ".join(unescape(title[1]).split()) if title else path.stem,
                "category": path.parent.relative_to(ROOT).as_posix(),
                "scope": "Repository HTML. See the linked page for its scope and date.",
            }
        artifacts.append({**entry, "href": "../" + quote(relative), "sha256": sha256(path)})
    data["artifacts"] = artifacts
    data["markdown_index"] = {"count": len(markdown_paths), "href": "markdown_viewer.html"}


def section(content: str, chapter: str) -> re.Match:
    return re.search(
        rf'<section class="static-chapter" id="chapter-{chapter}">.*?</section>(?=<section)',
        content, re.S,
    )


def static_library(data: dict) -> str:
    cards = "".join(
        '<div class="card card-link"><div class="eyebrow">' + escape(a["category"]) +
        '</div><h3>' + escape(a["title"]) + '</h3><div class="path">' + escape(a["path"]) +
        '</div><p class="small">' + escape(a["scope"]) + '</p><a class="jump" href="' +
        escape(a["href"]) + '" target="_blank" rel="noopener">Open original artifact ↗</a></div>'
        for a in data["artifacts"]
    )
    return (
        '<section class="static-chapter" id="chapter-artifacts"><div class="eyebrow">08 / Repository library</div>'
        '<h1>Repository HTML</h1><p class="lede">Tracked and non-ignored untracked HTML files present at refresh time. '
        'The atlas is the library entry point.</p><div class="toolbar"><span class="small">' +
        str(len(data["artifacts"])) + ' HTML files</span> · <a href="markdown_viewer.html">Browse ' +
        str(data["markdown_index"]["count"]) + ' Markdown files →</a></div><div class="grid three">' +
        cards + '</div></section>'
    )


def main() -> None:
    content = ATLAS.read_text(encoding="utf-8")
    data_pattern = r'(<script id="atlas-data" type="application/json">)(.*?)(</script>)'
    data = json.loads(re.search(data_pattern, content, re.S)[2])
    prior_sources = data["sources"]
    reviewed = {row["id"]: row for row in data["registry"] if "review" in row}
    data, rebuilt = refresh_measurement_contracts(data, content)
    data, rebuilt = refresh_feature_usage(data, rebuilt)
    if data.get("full_fm_review"):
        for collection in ("features", "registry", "stateful"):
            for row in data[collection]:
                if row["id"] in reviewed:
                    row["review"] = reviewed[row["id"]]["review"]
        current = section(rebuilt, "features")[0]
        projection = current[current.index('<div id="feature-usage-summary">'):-len("</section>")]
        projection = projection.replace('id="identity-', 'id="refresh-identity-').replace(
            'href="#identity-', 'href="#refresh-identity-')
        block = ('<!-- atlas-projection:start --><details><summary>Refreshed feature definitions and source references</summary>' +
                 projection + '</details><!-- atlas-projection:end -->')
        content = re.sub(r'<!-- atlas-projection:start -->.*?<!-- atlas-projection:end -->', "", content, flags=re.S)
        feature_start = section(content, "features").start()
        insert = content.index("</h1>", feature_start) + len("</h1>")
        content = content[:insert] + block + content[insert:]
    else:
        content = rebuilt

    data, content = refresh_decision_inventory(data, content)
    # Preserve the fingerprints of dated evidence. Only regenerated projections receive new source records.
    def source_key(item: dict) -> str:
        return item["path"].replace("\\", "/").casefold()

    refreshed = {source_key(item) for item in data["sources"]}
    data["sources"].extend(item for item in prior_sources if source_key(item) not in refreshed)
    data["built_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data["refresh_head"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
    ).strip()
    update_document_indexes(data, repository_documents())
    library = section(content, "artifacts")
    content = content[:library.start()] + static_library(data) + content[library.end():]
    content = re.sub(r'\d+ HTML artifacts indexed', f'{len(data["artifacts"])} HTML artifacts indexed', content)
    content = re.sub(r'<span class="status">[^<]+</span>',
                     '<span class="status">REPOSITORY REFRESH · ' +
                     data["built_at"][:10] + '</span>', content, count=1)
    status = ('<!-- atlas-refresh:start --><p class="small">Refreshed feature definitions, bounded source references and '
              'repository navigation at <code>' + data["refresh_head"][:12] +
              '</code> plus local working-tree changes. Dated reviews and research evidence retain their original scope.</p>'
              '<!-- atlas-refresh:end -->')
    content = re.sub(r'<!-- atlas-refresh:start -->.*?<!-- atlas-refresh:end -->', "", content, flags=re.S)
    content = content.replace('<div id="content">', status + '<div id="content">', 1)
    content = re.sub(data_pattern, lambda match: match[1] + json_for_script(data) + match[3], content, count=1, flags=re.S)
    content = relink_worktrees(content)
    ATLAS.write_text(content, encoding="utf-8")
    SNAPSHOT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Refreshed {len(data['artifacts'])} HTML entries and {data['markdown_index']['count']} Markdown paths.")


if __name__ == "__main__":
    main()
