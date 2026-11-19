# Replay and control recipe

Run this block from the repository root with `venv/Scripts/python.exe -B`.
It writes only this versioned documentation packet. Do not replay into a reviewed packet;
copy the recipe into a new version if the author inputs or extraction method change.
Source ASTs are parsed, never imported or executed. The full archive hash is checked first.

```python
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import zipfile

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path.cwd()
OUT = ROOT / 'docs/analysis/llm_lookup_calls_20261117'
REP = ROOT / 'docs/analysis/llm_lookup_representation_v2_20261117'
ARCHIVE_SHA = '2d615b2b85413ee14b3f4962310083e14d60b1db77f31e79052b2f4392b45cd8'
MANIFEST_SHA = 'd48507e259ac99b84e9c68c019ea7a00a364d254ecd3e4f1073ada4689b040a9'
SNAPSHOT = '1b1c70e72c15dffcda17c66f890435093a3637bb15e822bdae10ff2ef2e772d6'
UNIVERSE = 'docs/analysis/llm_lookup_inventory_20261117/universe.jsonl'
UNIVERSE_SHA = 'e27ab81347ffc3aab873477e35efd9c605f99ee4b7a62d96c117535919dc7c80'
PRIOR = 'docs/analysis/llm_lookup_members_20261117/collection_coverage.jsonl'
PRIOR_SHA = 'ce860f28202a4f8c6d56beda6f861679bf77d75898599ec315f77d5fd5d98a50'
TARGETS = {'caller_set', 'dynamic_surface_inventory'}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')

def ident(prefix, value):
    return prefix + ':' + sha(canonical(value))[:32]

def dump(name, value):
    (OUT / name).write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8') + b'\n')

def lines(name, rows):
    with (OUT / name).open('wb') as stream:
        for row in rows:
            stream.write(canonical(row) + b'\n')

def parse_source(raw):
    decoded = raw.decode('utf-8-sig')
    text = decoded.replace('\r\n', '\n').replace('\r', '\n')
    return text, ast.parse(text, type_comments=True)

def spelling(func):
    if isinstance(func, ast.Name):
        return 'NAME', func.id
    if isinstance(func, ast.Attribute):
        return 'ATTRIBUTE_TERMINAL', func.attr
    return type(func).__name__, None

def extract(path, raw):
    text, tree = parse_source(raw)
    nodes = list(ast.walk(tree))
    ordinals = {id(node): i for i, node in enumerate(nodes)}
    # Structural ancestry only. Shared operator/context singleton nodes are not
    # source occurrences and are not used as Call/import parents or record IDs.
    parents = {}
    structural = {id(tree): '$'}
    stack = [tree]
    while stack:
        node = stack.pop()
        for field, value in ast.iter_fields(node):
            items = enumerate(value) if isinstance(value, list) else [(None, value)]
            for offset, child in items:
                if isinstance(child, ast.AST):
                    parents[id(child)] = node
                    suffix = '.' + field + ('' if offset is None else '[' + str(offset) + ']')
                    structural[id(child)] = structural[id(node)] + suffix
                    stack.append(child)
    def ref(node):
        return {
            'path': path, 'source_sha256': sha(raw),
            'ast_ordinal': ordinals[id(node)], 'ast_path': structural[id(node)],
            'lineno': node.lineno, 'col_offset': node.col_offset,
            'end_lineno': node.end_lineno, 'end_col_offset': node.end_col_offset,
        }
    def ancestors(node):
        result = []
        while id(node) in parents:
            node = parents[id(node)]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                result.append({'kind': type(node).__name__, 'name': getattr(node, 'name', '<lambda>'),
                               'ast_ordinal': ordinals[id(node)], 'lineno': node.lineno})
        return list(reversed(result))
    calls, imports = [], []
    for ordinal, node in enumerate(nodes):
        if not isinstance(node, (ast.Call, ast.Import, ast.ImportFrom)):
            continue
        kind = type(node).__name__
        record = {'record_id': ident('lookup-syntax', [SNAPSHOT, path, ordinal, kind]),
                  'kind': kind, 'source_ref': ref(node),
                  'structural_declaration_ancestors': ancestors(node),
                  'scope': 'AST_SYNTAX_OCCURRENCE_ONLY',
                  'runtime_binding': 'UNPROVEN', 'truth_admitted': False}
        if isinstance(node, ast.Call):
            form, key = spelling(node.func)
            record.update({'callee_form': form, 'spelling_key': key,
                           'callee_ast': ast.dump(node.func, include_attributes=False),
                           'positional_argument_count': len(node.args),
                           'keyword_names': [kw.arg for kw in node.keywords],
                           'starred_arguments': sum(isinstance(arg, ast.Starred) for arg in node.args),
                           'double_star_arguments': sum(kw.arg is None for kw in node.keywords)})
            calls.append(record)
        else:
            record.update({'module': getattr(node, 'module', None),
                           'level': getattr(node, 'level', None),
                           'aliases': [{'name': alias.name, 'asname': alias.asname} for alias in node.names]})
            imports.append(record)
    return calls, imports, {'source_sha256': sha(raw), 'parser_text_sha256': sha(text.encode('utf-8')),
                            'ast_nodes': len(nodes),
                            'ast_type_counts': dict(sorted(Counter(type(node).__name__ for node in nodes).items()))}

def audit_projection(calls, imports, proof):
    assert len({r['record_id'] for r in calls + imports}) == len(calls) + len(imports)
    assert [r['record_id'] for r in calls] == proof['call_ids']
    assert [r['record_id'] for r in imports] == proof['import_ids']
    assert len(calls) == proof['ast_type_counts'].get('Call', 0)
    assert len(imports) == proof['ast_type_counts'].get('Import', 0) + proof['ast_type_counts'].get('ImportFrom', 0)

def index_calls(calls):
    buckets = defaultdict(list)
    for row in calls:
        if row['spelling_key'] is not None:
            buckets[row['spelling_key']].append(row['record_id'])
    return {key: {'bucket_id': ident('lookup-spelling-bucket', [SNAPSHOT, key]),
                  'call_ids': value, 'scope': 'TERMINAL_SPELLING_ONLY_NOT_CALLER_MEMBERSHIP'}
            for key, value in sorted(buckets.items())}

def audit_index(calls, index):
    assert index_calls(calls) == index

control_results = []
def control(name, predicate):
    assert predicate(), name
    control_results.append({'name': name, 'result': 'PASS'})

def rejected(fn):
    try:
        fn()
    except AssertionError:
        return True
    return False

sample = b'''import a.b as c, d\nfrom .x import f as alias\nfrom pkg import *\n@decorate(factory())\ndef outer(x=default()):\n    def inner(y=header()):\n        nested()\n    return lambda: callback(obj.run(), table['k'](), maker()(), (lambda: None)())\n'''
sc, si, sm = extract('__controls__/sample.py', sample)
sp = dict(sm, call_ids=[r['record_id'] for r in sc], import_ids=[r['record_id'] for r in si])
control('nested_and_header_calls_retained', lambda: {'decorate','factory','default','header','nested','callback','run','maker'} <= {r['spelling_key'] for r in sc})
control('import_alias_relative_and_star_preserved', lambda: len(si)==3 and si[1]['level']==1 and si[2]['aliases'][0]['name']=='*')
control('non_name_callees_retained', lambda: {'Subscript','Call','Lambda'} <= {r['callee_form'] for r in sc})
control('attribute_is_terminal_spelling_only', lambda: next(r for r in sc if r['spelling_key']=='run')['callee_form']=='ATTRIBUTE_TERMINAL')
control('nested_structural_ancestry_explicit', lambda: [a['name'] for a in next(r for r in sc if r['spelling_key']=='nested')['structural_declaration_ancestors']]==['outer','inner'])
control('decorator_is_not_promoted_to_execution_owner', lambda: next(r for r in sc if r['spelling_key']=='decorate')['runtime_binding']=='UNPROVEN')
control('projection_reconciles', lambda: audit_projection(sc,si,sp) is None)
control('dropped_call_is_rejected', lambda: rejected(lambda:audit_projection(sc[1:],si,sp)))
control('dropped_import_is_rejected', lambda: rejected(lambda:audit_projection(sc,si[1:],sp)))
control('duplicate_occurrence_is_rejected', lambda: rejected(lambda:audit_projection(sc+[sc[0]],si,sp)))
ix=index_calls(sc)
control('index_reconciles', lambda: audit_index(sc,ix) is None)
bad=dict(ix);bad.pop('header')
control('missing_bucket_is_rejected', lambda: rejected(lambda:audit_index(sc,bad)))
bad=dict(ix);bad['header']=dict(ix['header'],call_ids=ix['nested']['call_ids'])
control('wrong_bucket_link_is_rejected', lambda: rejected(lambda:audit_index(sc,bad)))
zc,zi,zm=extract('__controls__/zero.py',b'x = 1\n')
control('explicit_zero_projection',lambda: not zc and not zi and zm['ast_type_counts'].get('Call',0)==0)
vc,vi,vm=extract('__controls__/star.py',b'f(*args, named=1, **kwargs)\n')
control('argument_unpacking_preserved',lambda: vc[0]['starred_arguments']==1 and vc[0]['double_star_arguments']==1 and vc[0]['keyword_names']==['named',None])
newline_source='f()\r\r\ng()\r\n'.encode('utf-8')
nt,na=parse_source(newline_source)
control('newline_normalization_matches_parser_positions',lambda: ast.dump(na,include_attributes=True)==ast.dump(ast.parse(newline_source.decode('utf-8'),type_comments=True),include_attributes=True))
control('name_collisions_remain_candidates',lambda: len(index_calls(extract('__controls__/collision.py',b'f()\nobj.f()\nother.f()\n')[0])['f']['call_ids'])==3)
control('out_of_bucket_call_is_retained',lambda: len([r for r in sc if r['spelling_key'] is None])==3)

manifest_path = REP / 'snapshot_manifest_v2_1.json'
assert sha(manifest_path.read_bytes()) == MANIFEST_SHA
snapshot_manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
assert snapshot_manifest['snapshot_id']==SNAPSHOT
archive=REP/'source_snapshot_v2_1.zip'
assert sha(archive.read_bytes())==ARCHIVE_SHA
prior_raw=(ROOT/PRIOR).read_bytes()
assert sha(prior_raw)==PRIOR_SHA
prior=[json.loads(line) for line in prior_raw.splitlines()]
assert len(prior)==74258
coverage=[row for row in prior if row['family'] in TARGETS]
assert Counter(row['family'] for row in coverage)=={'caller_set':7293,'dynamic_surface_inventory':803}
entries={e['path']:e for e in snapshot_manifest['entries']}
all_calls, all_imports, proofs = [], [], []
by_path={}
with zipfile.ZipFile(archive) as retained:
    universe_raw=retained.read(UNIVERSE)
    assert sha(universe_raw)==UNIVERSE_SHA
    subjects={row['inventory_id']:row for row in map(json.loads,universe_raw.splitlines())}
    module_paths=sorted(row['source'] for row in subjects.values() if row['kind']=='source_module')
    assert len(module_paths)==len(set(module_paths))==803
    for path in module_paths:
        raw=retained.read(path)
        assert sha(raw)==entries[path]['sha256']
        calls,imports,meta=extract(path,raw)
        proof=dict(meta,proof_id=ident('lookup-call-proof',[SNAPSHOT,path]),path=path,
                   call_ids=[r['record_id'] for r in calls],import_ids=[r['record_id'] for r in imports],
                   source_projection='ALL_AST_CALL_IMPORT_IMPORTFROM_OCCURRENCES',
                   original_semantic_completeness='DEFER')
        audit_projection(calls,imports,proof)
        proofs.append(proof);by_path[path]=proof
        all_calls.extend(calls);all_imports.extend(imports)
        if len(proofs)%100==0:
            print('Parsed',len(proofs),'of 803 retained modules',flush=True)

name_index=index_calls(all_calls)
audit_index(all_calls,name_index)
assert len(set(r['record_id'] for r in all_calls+all_imports))==len(all_calls)+len(all_imports)
debts=[
    {'debt_id':'CALLS-BINDING','scope':'caller_set','gap':'Lexical/import/attribute binding, shadowing, rebinding and alias flow are unproved.','remedy':'Resolve source binding with control-flow and object/receiver context; independently validate each admitted caller edge.'},
    {'debt_id':'CALLS-DYNAMIC','scope':'caller_set','gap':'Factories, getattr, descriptors, callbacks, dispatch registries and generated callables may have different spelling or no direct Call to the subject.','remedy':'Define finite context abstractions; reconcile dynamic/import/registry paths with source and bounded traces.'},
    {'debt_id':'CALLS-ACTIVATION','scope':'caller_set','gap':'Call syntax does not prove reachability, successful invocation or runtime multiplicity.','remedy':'Pin execution contexts and validate feasible caller membership without treating observed traces as universal absence evidence.'},
    {'debt_id':'CALLS-SCOPE','scope':'BOTH','gap':'This batch scans only 803 inventoried src modules, excluding tests/scripts/external modules and unretained plugin/workflow/generated sources.','remedy':'Reconcile complete scope carriers and retain missing sources before full negative-space claims.'},
    {'debt_id':'DYNAMIC-QUOTIENT','scope':'dynamic_surface_inventory','gap':'Call/import occurrences do not cover all readers/producers, implicit dunder operations, assignment-generated interfaces or runtime-generated surfaces.','remedy':'Define reader/producer surface abstraction, enumerate generation mechanisms and prove quotient coverage.'},
    {'debt_id':'CALLS-ANCESTRY','scope':'BOTH','gap':'AST declaration ancestry is structural; defaults/decorators/class bases and comprehensions have distinct evaluation contexts.','remedy':'Bind evaluation scope and timing before using ancestry as a caller or execution-owner assertion.'},
    {'debt_id':'CALLS-EQUIVALENCE','scope':'BOTH','gap':'No runtime caller membership, predicate equivalence, truth admission or silence-contract proof is supplied.','remedy':'Prove original predicates and their coverage under accepted review/admission rules.'},
]
for debt in debts:
    debt.update(status='OPEN',snapshot_id=SNAPSHOT,counts_as_closed=False)
new_coverage=[]
for original in coverage:
    row={k:original[k] for k in ['set_id','subject_id','family','original_set_sha256','original_parent_questions']}
    row.update(snapshot_id=SNAPSHOT,applicability='REQUIRED',original_semantic_completeness='DEFER',counts_as_closed=False,
               proven_semantic_member_ids=[],omission_debt_ids=[d['debt_id'] for d in debts if d['scope'] in ('BOTH',row['family'])])
    subject=subjects[row['subject_id']]
    if row['family']=='dynamic_surface_inventory':
        proof=by_path[subject['source']]
        row.update(projection='CALL_IMPORT_SYNTAX_ONLY',source_projection_proof_id=proof['proof_id'],
                   call_occurrences=len(proof['call_ids']),import_occurrences=len(proof['import_ids']))
    else:
        name=subject['key'].rsplit('::',1)[1].rsplit('.',1)[-1]
        bucket=name_index.get(name)
        row.update(projection='SPELLING_CANDIDATES_ONLY',spelling_key=name,
                   candidate_bucket_id=bucket['bucket_id'] if bucket else None,
                   candidate_occurrences=len(bucket['call_ids']) if bucket else 0,
                   zero_candidates_means='NO_MATCHING_TERMINAL_SPELLING_IN_THIS_PROJECTION_ONLY')
    new_coverage.append(row)
assert len(new_coverage)==8096
for before,after in zip(coverage,new_coverage):
    assert all(before[key]==after[key] for key in ['set_id','subject_id','family','original_set_sha256','original_parent_questions'])
    assert after['counts_as_closed'] is False and after['proven_semantic_member_ids']==[]

summary={'schema':'lookup-call-syntax-summary/v1','snapshot_id':SNAPSHOT,
         'modules':len(proofs),'call_occurrences':len(all_calls),'import_statements':len(all_imports),
         'call_forms':dict(sorted(Counter(r['callee_form'] for r in all_calls).items())),
         'calls_without_spelling_bucket':sum(r['spelling_key'] is None for r in all_calls),
         'spelling_buckets':len(name_index),'affected_collections':len(new_coverage),
         'caller_collections_with_spelling_candidates':sum(r['family']=='caller_set' and r['candidate_occurrences']>0 for r in new_coverage),
         'modules_with_zero_call_import_occurrences':sum(not p['call_ids'] and not p['import_ids'] for p in proofs),
         'omission_items':len(debts),'proven_runtime_caller_edges':0,'verified_truth_rows':0,
         'original_collections_retained':74258,'denominator':'NOT_FROZEN','lookup_closure':'UNMEASURED'}
OUT.mkdir(exist_ok=True,parents=True)
lines('call_sites.jsonl',all_calls);lines('import_sites.jsonl',all_imports)
dump('name_index.json',name_index);lines('module_proofs.jsonl',proofs)
lines('collection_coverage.jsonl',new_coverage);lines('omission_debts.jsonl',debts)
dump('summary.json',summary)
dump('validation.json',{'controls':control_results,'control_count':len(control_results),
     'actual_module_projection_reconciliations':len(proofs),'actual_name_index_reconciliation':'PASS',
     'original_obligation_retention':'PASS_8096_UNCHANGED_ALL_74258_STILL_REQUIRED',
     'source_execution':'NONE','structural_ancestry_is_execution_ownership':False})
sealed=['README.md','generation.md','call_sites.jsonl','import_sites.jsonl','name_index.json','module_proofs.jsonl',
        'collection_coverage.jsonl','omission_debts.jsonl','validation.json','summary.json']
dump('manifest.json',{'schema':'lookup-call-syntax-manifest/v1','snapshot_id':SNAPSHOT,
     'source_archive_sha256':ARCHIVE_SHA,'source_manifest_sha256':MANIFEST_SHA,
     'input_hashes':{UNIVERSE:UNIVERSE_SHA,PRIOR:PRIOR_SHA},
     'artifact_sha256':{name:sha((OUT/name).read_bytes()) for name in sealed},
     'review_status_at_seal':'PENDING','denominator':'NOT_FROZEN','lookup_closure':'UNMEASURED',
     'original_semantic_completeness':'DEFER','verified_receipts':[]})
print(json.dumps(summary,indent=2),flush=True)
```
