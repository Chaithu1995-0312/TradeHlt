"""Read-only hypothesis choices from live registries; never executes a strategy/formula.

Bindings are conservative: declared ontology consumers, literal feature reads and
direct imported registered callable references. This is not a complete call graph.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

from features.formula_registry import FORMULA_REGISTRY, load_ontology

ROOT = Path(__file__).resolve().parents[2]
SECTIONS = ("source_inputs", "primitives", "feature_compositions", "derived_metrics",
            "rolling_indicators", "temporal_context", "structural_states")


def _imports(tree):
    return {alias.asname or alias.name: f"{node.module}.{alias.name}"
            for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
            for alias in node.names}


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _computed_reads(code, reader_aliases):
    """Resolve only a literal tuple/list of strings plus a literal suffix in a comprehension.

    Handles S11's f(z + '_present') for z in _ZONES. No eval, code execution,
    arbitrary expression evaluation or comment scanning.
    """
    enums = {}
    for node in code.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        if isinstance(node.value, (ast.Tuple, ast.List)) and len(node.value.elts) <= 64 and all(isinstance(v, ast.Constant) and isinstance(v.value, str) for v in node.value.elts):
            enums[node.targets[0].id] = [v.value for v in node.value.elts]
    reads = {}
    for comp in ast.walk(code):
        if not isinstance(comp, (ast.GeneratorExp, ast.ListComp, ast.SetComp)) or len(comp.generators) != 1:
            continue
        generator = comp.generators[0]
        if not isinstance(generator.target, ast.Name) or not isinstance(generator.iter, ast.Name) or generator.iter.id not in enums:
            continue
        for call in ast.walk(comp):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id not in reader_aliases or not call.args:
                continue
            expr = call.args[0]
            if not (isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add)
                    and isinstance(expr.left, ast.Name) and expr.left.id == generator.target.id
                    and isinstance(expr.right, ast.Constant) and isinstance(expr.right.value, str)):
                continue
            for prefix in enums[generator.iter.id]:
                reads.setdefault(prefix + expr.right.value, call.lineno)
    return reads


def _select_config_identities(formulas, root):
    """Read-only identity projection from ontology replacements and pipeline selectors.

    No active flag is edited. Unknown selectors stay unavailable. Legacy vector
    names are associated with the selected replacement, not with both identities.
    """
    pointer = root / 'configs/production/ACTIVE_VERSION'
    if not pointer.is_file():
        return {"status": "unavailable", "reason": "No active configuration pointer"}
    version = pointer.read_text(encoding='utf-8').strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', version):
        raise ValueError('Invalid active configuration identity')
    config_path = root / 'configs/production' / f'{version}.json'
    raw = config_path.read_bytes()
    config = json.loads(raw)
    fp = config['feature_pipeline']
    # This public resolver is shared by the actual batch/live feature producers.
    from features.feature_pipeline import resolve_sweep_semantics, SWEEP_E01_LIFECYCLE
    sweep = resolve_sweep_semantics(fp)
    basis = fp['normalization_basis']
    supported_bases = {fm['normalization_basis'] for fm in formulas if fm['config_key'] == 'feature_pipeline.normalization_basis' and fm['normalization_basis']}
    if basis not in supported_bases:
        raise ValueError('Unresolved normalization-basis identity')
    by_id = {fm['id']: fm for fm in formulas}
    for candidate in formulas:
        if not candidate['replaces'] or candidate['replaces'] not in by_id:
            continue
        old = by_id[candidate['replaces']]
        selector = candidate['config_key']
        if selector == 'feature_pipeline.normalization_basis':
            selected = basis == candidate['normalization_basis']
            selector_value = basis
        elif selector == 'feature_pipeline.sweep_semantics':
            selected = sweep == SWEEP_E01_LIFECYCLE
            selector_value = sweep
        else:
            continue
        for fm, chosen in ((candidate, selected), (old, not selected)):
            fm['identity_status'] = 'SELECTED_BY_CONFIG' if chosen else 'NOT_SELECTED_BY_CONFIG'
            fm['active'] = chosen and fm['lifecycle'] in ('registered','parity_verified','consumable')
            fm['selectable'] = fm['active'] and fm['implementation_resolved']
            fm['selector'] = {"key": selector, "value": selector_value}
        candidate['runtime_fields'] = [old['name']] + ([old['vector_key']] if isinstance(old['vector_key'], str) else list(old['vector_key'] or []))
    return {"status": "resolved", "version": version, "sha256": hashlib.sha256(raw).hexdigest(),
            "normalization_basis": basis, "sweep_semantics": sweep,
            "source": config_path.relative_to(root).as_posix()}


def _rule_evidence(code, source_text, config):
    """Display source evidence, not an inferred executable rule language."""
    description = ast.get_docstring(code) or "No source rule description declared."
    description = "\n".join(line for line in description.splitlines()
                            if not re.fullmatch(r"[=\s]+", line) and not re.fullmatch(r"\s*[A-Za-z0-9_]+\.py\s*", line)).strip()
    sections = set()
    for node in ast.walk(code):
        if not isinstance(node, ast.Call):
            continue
        for kw in node.keywords:
            if kw.arg == 'section_name' and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                if re.fullmatch(r'strategy_engine\.[a-z0-9_]+', kw.value.value):
                    sections.add(kw.value.value)
        if isinstance(node.func, ast.Name) and node.func.id == 'load_strategy_cfg' and node.args:
            if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                sections.add('strategy_engine.' + node.args[0].value)
    settings = []
    for section in sorted(sections):
        key = section.split('.', 1)[1]
        values = (config.get('strategy_engine') or {}).get(key)
        settings.append({'section': section, 'available': isinstance(values, dict),
                         'values': values if isinstance(values, dict) else None})
    computes = [node for cls in code.body if isinstance(cls, ast.ClassDef)
                for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'compute']
    return {'description': description, 'settings': settings,
            'compute_source': ast.get_source_segment(source_text, computes[0]) if len(computes) == 1 else None,
            'compute_line': computes[0].lineno if len(computes) == 1 else None,
            'scope': 'Source description and implementation with active configuration; not historical-run rules.'}


def research_capabilities(root: Path = ROOT) -> dict:
    """No caller-supplied paths, code, operators or configuration mutations."""
    registry = root / "src/strategies/strategy_orchestrator.py"
    ontology_path = root / "configs/formulas/market_ontology.yaml"
    tree = ast.parse(registry.read_text(encoding="utf-8"))
    imports = _imports(tree)
    declarations = [n.value for n in tree.body if isinstance(n, ast.AnnAssign)
                    and isinstance(n.target, ast.Name) and n.target.id == "_STRATEGY_CLASSES"]
    if len(declarations) != 1 or not isinstance(declarations[0], ast.Dict):
        raise ValueError("Strategy registry declaration is unavailable")
    ontology = load_ontology(ontology_path)
    formulas = []
    pipeline_path = root / 'src/features/feature_pipeline.py'
    pipeline_methods = set()
    if pipeline_path.is_file():
        pipeline_ast = ast.parse(pipeline_path.read_text(encoding='utf-8'))
        pipeline_methods = {f'feature_pipeline.{fn.name}' for cls in pipeline_ast.body
            if isinstance(cls, ast.ClassDef) and cls.name == 'FeaturePipeline'
            for fn in cls.body if isinstance(fn, ast.FunctionDef)}
    executors = set(FORMULA_REGISTRY) | {f"{fn.__module__}.{fn.__name__}" for fn in FORMULA_REGISTRY.values()}
    for section in SECTIONS:
        for name, spec in (ontology.get(section) or {}).items():
            if not isinstance(spec, dict) or not str(spec.get("id", "")).startswith("FM-"):
                continue
            lineage = spec.get("lineage") or {}
            impl = spec.get("impl")
            resolved = impl in executors or impl in pipeline_methods or section in ("source_inputs", "feature_compositions", "rolling_indicators")
            formulas.append({"id": spec["id"], "name": name,
                "label": f"{spec['id']} · {name.replace('_', ' ')}",
                "description": (spec.get("semantics") or {}).get("description", ""),
                "lifecycle": spec.get("lifecycle"), "active": spec.get("active") is not False and spec.get("lifecycle") in ("registered", "parity_verified", "consumable", "research"),
                "implementation_resolved": resolved, "implementation": impl,
                "section": section, "depends_on": spec.get("depends_on", []),
                "vector_key": lineage.get("vector_key"), "replaces": spec.get("replaces"),
                "config_key": spec.get("config_key"),
                "normalization_basis": spec.get("normalization_basis"), "declared_active": spec.get("active"),
                "runtime_fields": [],
                "consumers": lineage.get("consumed_by", [])})
    # A config-selected replacement can reuse a legacy vector slot while ontology
    # `active` flags lag. Do not label that slot with either identity by guessing.
    conditional_ids = set()
    for fm in formulas:
        if fm["replaces"] and fm["config_key"]:
            conditional_ids.update((fm["id"], fm["replaces"]))
    for fm in formulas:
        fm["identity_status"] = "CONFIGURATION_DEPENDENT_PENDING" if fm["id"] in conditional_ids else "REGISTERED"
        fm["selectable"] = fm["active"] and fm["implementation_resolved"] and fm["id"] not in conditional_ids
    identity_context = _select_config_identities(formulas, root)
    active_config = {}
    if identity_context.get('status') == 'resolved':
        config_bytes = (root / identity_context['source']).read_bytes()
        if hashlib.sha256(config_bytes).hexdigest() != identity_context['sha256']:
            raise ValueError('Active configuration changed while reading rule evidence; refresh')
        active_config = json.loads(config_bytes)
    strategies = []
    shared_path = root / "src/strategies/base_strategy.py"
    shared_methods = {}
    if shared_path.is_file():
        base_tree = ast.parse(shared_path.read_text(encoding="utf-8"))
        shared_methods = {n.name: n for cls in base_tree.body if isinstance(cls, ast.ClassDef) and cls.name == "BaseStrategy"
                          for n in cls.body if isinstance(n, ast.FunctionDef)}
    for key, value in zip(declarations[0].keys, declarations[0].values):
        if not isinstance(key, ast.Constant) or not isinstance(value, ast.Name):
            raise ValueError("Unsupported strategy registry declaration")
        module_class = imports[value.id]
        module = module_class.rsplit(".", 1)[0]
        source = root / "src" / (module.replace(".", "/") + ".py")
        source_bytes = source.read_bytes()
        source_text = source_bytes.decode('utf-8')
        code = ast.parse(source_text)
        direct_imports = _imports(code)
        reads, calls, explicit_fms = {}, {}, {}
        reader_aliases = {node.targets[0].id for node in ast.walk(code)
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Lambda) and isinstance(node.value.body, ast.Call)
            and isinstance(node.value.body.func, ast.Attribute) and node.value.body.func.attr in ("_x", "_opt")}
        computed_reads = _computed_reads(code, reader_aliases)
        for node in ast.walk(code):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if isinstance(fn, ast.Name) and direct_imports.get(fn.id) in ('features.fm_resolve.resolve_fm_callable','features.fm_resolve.resolve_fm') and node.args:
                fm_arg = node.args[0]
                if isinstance(fm_arg, ast.Constant) and isinstance(fm_arg.value, str):
                    explicit_fms.setdefault(fm_arg.value, node.lineno)
            if isinstance(fn, ast.Name) and fn.id in reader_aliases and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    reads.setdefault(arg.value, node.lineno)
            # The known numeric feature readers; no arbitrary string/comment matching.
            if isinstance(fn, ast.Attribute) and fn.attr in ("_x", "_opt") and len(node.args) > 1:
                arg = node.args[1]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    reads.setdefault(arg.value, node.lineno)
            if isinstance(fn, ast.Name) and fn.id in direct_imports:
                calls.setdefault(direct_imports[fn.id], node.lineno)
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id in direct_imports:
                calls.setdefault(f"{direct_imports[fn.value.id]}.{fn.attr}", node.lineno)
        shared_reads = {}
        for node in ast.walk(code):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
                    and node.func.attr in shared_methods):
                continue
            for read in ast.walk(shared_methods[node.func.attr]):
                field = None
                if isinstance(read, ast.Call) and isinstance(read.func, ast.Attribute) and read.func.attr == "_x" and len(read.args) > 1:
                    field = read.args[1]
                elif isinstance(read, ast.Subscript) and isinstance(read.value, ast.Name) and read.value.id == "features":
                    field = read.slice
                if isinstance(field, ast.Constant) and isinstance(field.value, str):
                    shared_reads.setdefault(field.value, []).append({"kind": "shared helper feature read", "helper": node.func.attr,
                        "source": "src/strategies/base_strategy.py", "line": read.lineno, "caller_line": node.lineno})
        bindings = []
        for fm in formulas:
            evidence = []
            if fm['id'] in explicit_fms:
                evidence.append({"kind": "explicit registered FM resolution", "line": explicit_fms[fm['id']], "fm_id": fm['id']})
            if module in fm["consumers"]:
                evidence.append({"kind": "declared ontology consumer", "source": "configs/formulas/market_ontology.yaml"})
            vector_keys = fm["vector_key"] if isinstance(fm["vector_key"], list) else [fm["vector_key"]]
            for field in {fm["name"], *vector_keys, *fm['runtime_fields']} - {None}:
                if field in reads:
                    evidence.append({"kind": "literal feature read", "line": reads[field], "field": field})
                if field in computed_reads:
                    evidence.append({"kind": "computed feature read from literal enumeration", "line": computed_reads[field], "field": field})
                evidence.extend(shared_reads.get(field, []))
            impl = fm["implementation"]
            references = {impl} if impl else set()
            fn = FORMULA_REGISTRY.get(impl)
            if fn is not None:
                references.add(f'{fn.__module__}.{fn.__name__}')
            for reference in sorted(references):
                if reference in calls:
                    evidence.append({"kind": "registered callable reference", "line": calls[reference], "callable": reference})
            if evidence:
                explicit = any(item['kind'] in ('registered callable reference','explicit registered FM resolution') for item in evidence)
                bindings.append({"fm_id": fm["id"], "evidence": evidence,
                    "selection_basis": "explicit_callable" if explicit else "feature_slot_or_declared_consumer",
                    "selectable": fm['implementation_resolved'] and fm['lifecycle'] in ('registered','parity_verified','consumable') if explicit else fm['selectable']})
        doc = (ast.get_docstring(code) or "").splitlines()
        title = next((line.strip() for line in doc if line.strip().startswith(f"{key.value} ")), value.id)
        strategies.append({"id": key.value, "name": title, "module": module,
                           "source": source.relative_to(root).as_posix(),
                           "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
                           "bindings": bindings, "rules": _rule_evidence(code, source_text, active_config)})
    return {"ok": True, "schema": "structured_hypothesis_capabilities_v1",
        "strategies": strategies, "formulas": formulas, "directions": ["LONG", "SHORT"],
        "questions": [{"id": "net_expectancy", "name": "Does the configured strategy have positive net expectancy after account restrictions, costs and tax?"},
                      {"id": "design_binding", "name": "How does this FM support the registered strategy rules?"}],
        "conditions": [{"id": "configured_rule", "name": "Use the strategy's existing configured rules"},
                       {"id": "custom_rules", "name": "Create new FM rules (draft only)"}],
        "methods": [
            {"id": "registered_design", "name": "Review registered strategy / FM design", "available": True},
            {"id": "account_backtest", "name": "Run isolated strategy research with current account restrictions", "available": True, "workspace_method": "strategy_backtest",
             "reason": "Requires successful preflight: a declared, MEASURED instrument contract (spot is LONG-only and notional-capped), source-bound data, current registry/config evidence. Each launch is recorded as a touch for later holdout checks. No fusion replay or ablation."},
            {"id": "scanner_results", "name": "Measure this strategy / FM hypothesis on scanner outcomes", "available": True, "workspace_method": "scanner_attribution",
             "reason": "Re-walks recorded scanner detections through the canonical exit and splits them by whether the selected strategy agreed on that bar. Needs scanner records whose clock resolves against the corpus."},
            {"id": "holdout", "name": "Validate on untouched holdout", "available": True, "workspace_method": "holdout",
             "reason": "One shot per instrument, direction and strategy, on a saved run that starts after every window this route already researched for it. Pre-registered PASS rule in configs/research/hypothesis_research_policy.json."}],
        "identity_context": identity_context,
        "provenance": {"strategy_registry_sha256": _hash(registry), "ontology_sha256": _hash(ontology_path),
                       "config_selection": identity_context,
                       "pipeline_source_sha256": _hash(pipeline_path) if pipeline_path.is_file() else None,
                       "shared_strategy_source_sha256": _hash(shared_path) if shared_path.is_file() else None},
        "limits": ["Source bindings are inspection evidence, not proof that an FM is an entry requirement.",
                   "Identity choices reflect the current active configuration, not the selected historical run. Unknown config selectors remain unavailable.",
                   "Delegated and dynamic inputs may be absent from this conservative binding list.",
                   "Design review executes no trades and establishes no win rate or profitability."]}
