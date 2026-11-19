# Atomization and structural validation recipe

Run from the repository root with the repository venv. This audit recipe writes only the atomization directory, consumes pinned inventory/class/rule data and executes eight structural negative controls. It does not verify source meanings or act as runtime enforcement.

Replay in PowerShell:

```powershell
$recipe = Get-Content -Raw docs/analysis/llm_lookup_atoms_20261117/generation.md
$block = [regex]::Match($recipe, '(?s)```python\r?\n(.*?)\r?\n```').Groups[1].Value
& .\venv\Scripts\python.exe -B -c $block
```

```python
import json, hashlib, collections, copy, re
from pathlib import Path
from datetime import datetime, timezone
root=Path.cwd();src=root/'docs/analysis/llm_lookup_inventory_20261117';out=root/'docs/analysis/llm_lookup_atoms_20261117'
rp=root/'docs/governance/llm_lookup_assertion_classes.json';rr=out/'decomposition_rules.json'
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def rows(p): return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
def save(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
P=rows(src/'assertions.jsonl');U={r['inventory_id']:r for r in rows(src/'universe.jsonl')};S=load(src/'snapshot.json')
for n,m in S['artifacts'].items(): assert sha((src/n).read_bytes())==m['sha256'],n
R=load(rp);D=load(rr);F=D['facets'];C=R['classes'];G={};A={};M=[]
pmap={p['assertion_id']:p for p in P}
for p in P:
    group=p['kind']+':'+p['requirement']
    rule=group if group in D['rules'] else p['requirement']
    assert rule in D['rules'],group
    fs=D['rules'][rule];assert len(fs)==len(set(fs))
    G[group]=rule;children=[]
    for f in fs:
        spec=F[f];assert spec['class_id'] in C
        aid='lookup-atom:'+sha((p['subject_id']+'|'+f).encode())[:24]
        if aid not in A:
            A[aid]=dict(atom_id=aid,subject_id=p['subject_id'],facet=f,class_id=spec['class_id'],
              predicate=spec['predicate'],object_slot=spec['object_type'],object_value=None,
              source=p['source'],locator=p['locator'],parent_ids=[],condition=spec['condition'],
              applicability='PENDING_INDEPENDENT_REVIEW',status='NOT_ASSESSED',evidence=[])
        A[aid]['parent_ids'].append(p['assertion_id']);children.append(aid)
    M.append(dict(parent_id=p['assertion_id'],group=group,rule=rule,atom_ids=children,
       original_question_sha256=sha(p['question'].encode()),
       semantic_completeness='PENDING_INDEPENDENT_REVIEW',residual_terms='NOT_INDEPENDENTLY_ASSESSED'))
def validate(atoms,maps):
    assert len(maps)==len(P) and {m['parent_id'] for m in maps}==set(pmap),'parent coverage'
    used=set()
    for m in maps:
        p=pmap[m['parent_id']];group=p['kind']+':'+p['requirement']
        expected_rule=group if group in D['rules'] else p['requirement']
        assert m['rule']==expected_rule and m['group']==group,'wrong template'
        assert m['original_question_sha256']==sha(p['question'].encode()),'question hash'
        assert len(m['atom_ids'])==len(set(m['atom_ids'])),'duplicate child'
        assert {atoms[a]['facet'] for a in m['atom_ids']}==set(D['rules'][expected_rule]),'missing facet'
        for a in m['atom_ids']:
            assert atoms[a]['subject_id']==p['subject_id'],'subject changed'
            assert m['parent_id'] in atoms[a]['parent_ids'],'reverse lineage'
            used.add(a)
    assert used==set(atoms),'orphan atom'
    for aid,a in atoms.items():
        f=F[a['facet']]
        assert a['subject_id'] in U,'unknown subject'
        assert aid=='lookup-atom:'+sha((a['subject_id']+'|'+a['facet']).encode())[:24],'atom identity'
        assert a['class_id']==f['class_id'] and a['class_id'] in C,'class'
        assert a['predicate']==f['predicate'] and re.fullmatch('[a-z_]+',a['predicate']),'predicate'
        assert a['object_slot']==f['object_type'] and a['condition']==f['condition'],'condition/type'
        assert a['status']=='NOT_ASSESSED' and a['object_value'] is None and not a['evidence'],'false certification'
        assert a['applicability']=='PENDING_INDEPENDENT_REVIEW','unjustified applicability'
        assert a['source']==U[a['subject_id']]['source'] and a['locator']==U[a['subject_id']]['locator'],'source lineage'
validate(A,M)
controls=[]
first=next(iter(A))
def reject(name,kind,key,value=None):
    a=dict(A);m=list(M)
    if kind=='drop_parent':m.pop()
    elif kind=='drop_child':m[0]=copy.deepcopy(m[0]);m[0]['atom_ids'].pop()
    elif kind=='parent_hash':m[0]=copy.deepcopy(m[0]);m[0]['original_question_sha256']='0'*64
    else:
        k=next(k for k,v in a.items() if v['facet']=='equality') if kind=='equality' else first
        a[k]=copy.deepcopy(a[k]);a[k][key]=value
    try:validate(a,m)
    except (AssertionError,KeyError):controls.append(dict(control=name,result='REJECTED'));return
    raise AssertionError('accepted mutation '+name)
reject('dropped_parent','drop_parent',None)
reject('dropped_required_facet','drop_child',None)
reject('unknown_class','atom','class_id','UNREGISTERED')
reject('changed_predicate','atom','predicate','looks_right')
reject('fabricated_verified_status','atom','status','VERIFIED')
reject('unjustified_not_applicable','atom','applicability','NOT_APPLICABLE')
reject('weakened_equality_condition','equality','condition','ALWAYS_ACCEPT')
reject('stale_parent_text','parent_hash',None)
for name,data in [('atoms.jsonl',A.values()),('parent_coverage.jsonl',M)]:
    with (out/name).open('w',encoding='utf-8',newline='\n') as f:
        for r in data:f.write(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
assert len(A)==len({a['atom_id'] for a in A.values()})
drift=[p for p,h in S['source_hashes'].items() if not (root/p).is_file() or sha((root/p).read_bytes())!=h]
counts=dict(parents=len(P),subjects=len(U),classes=len(C),facets=len(F),template_groups=len(G),unique_atoms=len(A),parent_atom_links=sum(len(m['atom_ids']) for m in M))
manifest=dict(schema='lookup-atomization-assessment/v1',generated_at_utc=datetime.now(timezone.utc).isoformat(),
    counts=counts,class_counts=dict(sorted(collections.Counter(a['class_id'] for a in A.values()).items())),
    inputs={n:sha((src/n).read_bytes()) for n in ['universe.jsonl','assertions.jsonl','snapshot.json']},
    registry_sha256=sha(rp.read_bytes()),rules_sha256=sha(rr.read_bytes()),
    artifacts={n:sha((out/n).read_bytes()) for n in ['atoms.jsonl','parent_coverage.jsonl']},
    controls=controls,baseline_integrity='PASS',template_group_to_rule=G,
    semantic_completeness='PENDING_INDEPENDENT_REVIEW',denominator_status='NOT_FROZEN',
    lookup_closure='UNMEASURED',source_drift_vs_original_snapshot=drift,
    scope_gaps=S['open_scope_gaps'],
    bootstrap_update='Declarative assertion classes registered. SGR, proof evidence, domain-specific methods and independent applicability remain open.')
save(out/'assessment_manifest.json',manifest)
table='\n'.join('| '+k+' | '+str(v)+' |' for k,v in manifest['class_counts'].items())
readme=f"""# Atomic lookup requirements — candidate v1

Status: NOT_FROZEN. LOOKUP CLOSURE UNMEASURED.

Registered {len(C)} declarative assessment classes.
Decomposed every one of {len(P):,} original obligations into {len(A):,} unique typed atomic
requirements with {counts['parent_atom_links']:,} parent/atom links across {len(G)} input template groups.
Shared subject/facet atoms are deduplicated; every original parent link is retained.

| Assertion class | Unique atomic requirements |
|---|---:|
{table}

## Artifacts

- ../../governance/llm_lookup_assertion_classes.json: authoritative assessment classes.
- decomposition_rules.json: controlled facets and exact per-template expansions.
- atoms.jsonl: one subject/predicate/object-slot requirement per row, unassessed.
- parent_coverage.jsonl: lineage and semantic completeness state for every parent.
- assessment_manifest.json: pinned inputs, outputs, counts, diagnostics and controls.
- generation.md: exact replayable atomization and validation recipe.

These are atomic requirements, not answered facts or the full sentence-atom inventory
of repository prose. Every object value is null. A complete-set slot such as consumer_set
requires explicit member enumeration before freezing and does not count all members
as one verified factual atom in TRUTH.

All five checks use the registered class-specific method. Non-executable metadata uses
authority-to-component entailment. Executable mapping equality requires exact scoped
Phi proof. No missing check is silently N/A. Conditional equality for an unmapped,
deprecated, PROPOSED or metadata subject remains pending independent applicability;
a refusal/status answer can be verified without asserting that an unregistered mapping exists.

## Checks and remaining gates

Baseline integrity passed. All {len(controls)} adversarial mutations were rejected:
dropped parent, dropped facet, unknown class, changed predicate, fabricated VERIFIED,
unjustified N/A, weakened equality condition and stale parent question.

These checks establish structural decomposition, not natural-language no-omission.
Every parent still needs independent completeness/entailment review. The original scope
gaps remain open. Set membership, actual source sentence atomization, SGR, proof evidence,
applicability decisions and a reconciled snapshot block freezing.

Source drift since the original inventory: {len(drift)} files; paths are recorded in
assessment_manifest.json. This extraction consumes the original pinned inventory; it
does not silently regenerate it from changing source.

## Next gate

Independently review per-template semantics, expand complete-set objects into concrete
members, record justified applicability decisions, reconcile scope gaps and source
snapshot, then propose a frozen denominator before scoring. Failed/open assertions remain
in the denominator; passing results are not a prerequisite for inclusion.
"""
(out/'README.md').write_text(readme,encoding='utf-8')
print(json.dumps(dict(counts=counts,class_counts=manifest['class_counts'],negative_controls=len(controls),source_drift_count=len(drift))))

```
