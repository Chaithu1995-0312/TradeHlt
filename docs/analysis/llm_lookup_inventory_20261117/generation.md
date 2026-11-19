# Inventory extraction recipe

This is an audit recipe, not a registered production tool. It writes only this inventory directory. Run from the repository root using the repository venv; it reads current worktree bytes, so outputs and counts can change. Inspect snapshot diagnostics before using the results. It imports registry loaders but does not run trading/backtest code or certify mappings.

Replay in PowerShell:

```powershell
$recipe = Get-Content -Raw docs/analysis/llm_lookup_inventory_20261117/generation.md
$pythonBlock = [regex]::Match($recipe, '(?s)```python\r?\n(.*?)\r?\n```').Groups[1].Value
& .\venv\Scripts\python.exe -B -c $pythonBlock
```

```python
import ast, collections, hashlib, json, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
root=Path.cwd()
out=root/'docs/analysis/llm_lookup_inventory_20261117'
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0,str(root/'src'))
from semantics.registry import load_concept_contracts, load_representation_shards, load_terminal_reason_map
from features.registry import load_ontology, _ITERATED_SECTIONS
sources={}
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p):
    p=str(p).replace('\\','/')
    b=(root/p).read_bytes()
    sources.setdefault(p,sha(b))
    return b.decode('utf-8-sig')
def git(*args):
    r=subprocess.run(['git',*args],capture_output=True,cwd=root,check=True)
    return r.stdout
paths=sorted(set(git('ls-files','--cached','--others','--exclude-standard','--','src','docs/implementation_plan','docs/plans','docs/governance').decode().splitlines()))
head=git('rev-parse','HEAD').decode().strip()
start_status_hash=sha(git('status','--porcelain=v1','-z'))
U=[]; Q=[]; gaps=[]; keys=set()
def add(kind,key,path,locator,observed,questions):
    identity=kind+':'+key
    assert identity not in keys,identity
    keys.add(identity)
    uid='lookup-u:'+sha(identity.encode())[:20]
    U.append(dict(inventory_id=uid,kind=kind,key=key,source=path,locator=locator,observed=observed))
    for qtype,prompt in questions:
        qid='lookup-q:'+sha((identity+'|'+qtype).encode())[:20]
        Q.append(dict(assertion_id=qid,subject_id=uid,subject_key=key,kind=kind,requirement=qtype,question=prompt,
                      source=path,locator=locator,status='NOT_ASSESSED',
                      checks=dict.fromkeys(['discovery','meaning','mapping','composition','freshness'],'NOT_ASSESSED'),
                      evidence=[],blocking_debts=[],profile='candidate-v0'))
def base(label):
    return [('authority',f'Which current authority establishes {label}, its status and scope?'),
            ('meaning',f'What assertion about {label} is entailed by that authority, including qualifiers and absence?'),
            ('evidence',f'What source-bound method and evidence support {label}, and what remains unproved?')]
cp='configs/formulas/concept_contracts.yaml'; read(cp)
concepts=load_concept_contracts().get('concepts',{})
for cid,c in sorted(concepts.items()):
    add('concept',cid,cp,'concepts.'+cid,
        {k:c.get(k) for k in ['canonical_name','status','layer','kind','rule','identity','parameterization','absence']},
        base(cid)+[('predicate',f'What executable predicate and domain implement {cid}; what proves its claimed binding?'),
                   ('design',f'Which accepted design, decision and divergences govern {cid}?')])
    for i,d in enumerate(c.get('divergences') or []):
        add('recorded_divergence',f'{cid}/divergences/{i}',cp,f'concepts.{cid}.divergences[{i}]',d,
            [('disposition',f'For {cid} divergence {i}, what is observed now, intended, settled and still unresolved?'),
             ('scope',f'Which readers and assertions depend on {cid} divergence {i}; what evidence permits closure?')])
    for dep in c.get('inputs') or []:
        add('concept_input_edge',cid+'<-'+dep,cp,'concepts.'+cid+'.inputs',{'source':dep,'target':cid},
            [('relationship',f'What does {dep} input_of {cid} entail, and under which timing and parameterization?')])
repdir='configs/formulas/representation_registry'
for fn,s in sorted(load_representation_shards().items()):
    p=repdir+'/'+fn; read(p); producer=s.get('producer_id')
    for section in ['representations','unmapped','deprecated']:
        for key,v in sorted((s.get(section) or {}).items()):
            rid=f'{producer}:{key}'
            add('representation_'+section,rid,p,section+'.'+key,{'producer':producer,'entry':v},
                base(rid)+[('equivalence',f'Is asserting {rid} as its target concept valid on the full declared domain; if not, what debt or refusal applies?'),
                           ('consumers',f'Which readers actually consume {rid}, with which transformations, timing and configuration?')])
op='configs/formulas/market_ontology.yaml'; read(op); ont=load_ontology()
formula_ids=collections.defaultdict(list)
for section,entries in sorted(ont.items()):
    if not isinstance(entries,dict): continue
    for name,spec in sorted(entries.items()):
        if not isinstance(spec,dict) or not isinstance(spec.get('id'),str): continue
        fid=spec['id']; formula_ids[fid].append(section+'.'+name)
        add('ontology_identity',section+'.'+name,op,section+'.'+name,
            {k:spec.get(k) for k in ['id','lifecycle','formula','impl','lineage']},
            base(fid+' '+name)+[('producer',f'What canonical implementation, parameters and availability compute {fid} ({name})?'),
                              ('equivalence',f'Which current domain and exact proof support the claimed implementation relationship for {fid} ({name})?'),
                              ('consumers',f'Which designs, slots and actual consumers depend on {fid} ({name}), including inactive branches?')])
        lin=spec.get('lineage') or {}
        if section in _ITERATED_SECTIONS and isinstance(lin.get('vector_key'),str) and lin.get('vector_key'):
            key=lin['vector_key']
            add('vector_slot',key,op,section+'.'+name+'.lineage',{'formula_id':fid,'index':lin.get('vector_index'),'key':key},
                base('slot '+key)+[('equivalence',f'Does the actual producer of slot {key} equal registered {fid}, including warmup, units, direction and timing?'),
                                 ('readers',f'Do every train, inference, strategy and legacy reader of {key} interpret the same quantity?'),
                                 ('composition',f'Which comparisons, selectors, thresholds and claims compose {key}, and are their meanings verified?')])
tp='configs/formulas/terminal_reason_map.yaml';read(tp)
for i,e in enumerate(load_terminal_reason_map().get('entries',[])):
    add('terminal_reason',str(i)+':'+e.get('reason',''),tp,f'entries[{i}]',e,
        [('classification',f'Which terminal authority/class does reason {e.get("reason")!r} denote, and what does it not establish?'),
         ('producer_coverage',f'Which actual emitters and matching precedence apply to reason {e.get("reason")!r}, and are all variants covered?')])
bp='configs/formulas/feature_consumer_branches_v1.json'; branches=json.loads(read(bp))
for i,e in enumerate(branches.get('edges',[])):
    add('declared_consumer_edge',e.get('branch_id',str(i)),bp,f'edges[{i}]',e,
        [('reachability',f'Is branch {e.get("branch_id",i)} currently reachable, historical, inactive or unbound?'),
         ('equivalence',f'Does branch {e.get("branch_id",i)} preserve the claimed quantity, including transformations and availability?')])
ap='configs/production/ACTIVE_VERSION';version=read(ap).strip()
configp='configs/production/'+version+'.json'
config=json.loads(read(configp))
def leaves(obj,pointer=''):
    if isinstance(obj,dict):
        for k,v in sorted(obj.items()): yield from leaves(v,pointer+'/'+str(k).replace('~','~0').replace('/','~1'))
    elif isinstance(obj,list):
        for i,v in enumerate(obj): yield from leaves(v,pointer+'/'+str(i))
        if not obj: yield pointer,obj
    else: yield pointer,obj
for pointer,value in leaves(config):
    add('active_config_leaf',version+pointer,configp,pointer,{'json_type':type(value).__name__,'values_omitted':True},
        [('meaning',f'What is the accepted meaning, units and policy scope of active config {pointer}?'),
         ('consumers',f'Which schema/loaders and actual consumers govern {pointer}; is the key active, ignored or transformed?'),
         ('boundary',f'Which permitted and forbidden conclusions or decisions depend on {pointer}?')])
parse_errors=[]
class Symbols(ast.NodeVisitor):
    def __init__(self,p): self.p=p;self.stack=[];self.seen=collections.Counter()
    def symbol(self,n):
        qual='.'.join(self.stack+[n.name]);self.seen[qual]+=1
        suffix='' if self.seen[qual]==1 else '#declaration'+str(self.seen[qual])
        key=self.p+'::'+qual+suffix
        add('source_symbol',key,self.p,f'{qual}@{n.lineno}',{'node_type':type(n).__name__,'line':n.lineno},
            [('contract',f'What accepted meaning/design and behavior contract governs {key}?'),
             ('dependencies',f'Which inputs, callers, outputs, timing and configuration can change the meaning of {key}?')])
        self.stack.append(n.name); self.generic_visit(n); self.stack.pop()
    visit_FunctionDef=symbol
    visit_AsyncFunctionDef=symbol
    visit_ClassDef=symbol
source_paths=[p for p in paths if p.startswith('src/') and p.endswith('.py') and (root/p).is_file()]
for p in source_paths:
    text=read(p)
    add('source_module',p,p,'module',{'path':p},
        [('discovery',f'Which public responsibilities, accepted designs and generated/dynamic surfaces belong to {p}?')])
    try: tree=ast.parse(text,filename=p);Symbols(p).visit(tree)
    except SyntaxError as e: parse_errors.append({'path':p,'line':e.lineno,'error':e.msg})
    if p.startswith('src/strategies/s') and Path(p).name[1:3].isdigit():
        add('strategy_source_candidate',p,p,'module',{'identity_status':'NOT_RESOLVED'},
            base('strategy implementation '+p)+[('activation',f'Which registry identity, active/inactive status, inputs and execution/account boundaries govern {p}?'),
                                               ('composition',f'Are selectors, directions, entry conditions and outcome claims in {p} grounded term by term?')])
doc_paths=[p for p in paths if p.endswith('.md') and
           p.startswith(('docs/implementation_plan/','docs/plans/','docs/governance/')) and (root/p).is_file()]
for p in doc_paths:
    if 'llm-lookup-closure-review-2026-11-17' in p: continue
    text=read(p)
    heading=next((s.strip('# ').strip() for s in text.splitlines() if s.startswith('# ')),Path(p).stem)
    add('design_policy_document_candidate',p,p,'document',{'heading':heading,'acceptance_status':'NOT_RECONCILED'},
        [('authority',f'Is {p} accepted, draft, historical, superseded or conflicting; which decision establishes that?'),
         ('implementation',f'Which requirements in {p} bind symbols, identities, readers, and evidence; what is implemented versus open?'),
         ('prose',f'What complete sentence/atom inventory and policy boundaries does {p} require?')])
for p in ['docs/governance/miar_registry.json','docs/governance/closure_authority_index.json','active_models.yaml','CLAUDE.md','AGENTS.md','src/strategies/strategy_registry.py']:
    if (root/p).is_file():
        read(p)
        add('authority_document',p,p,'file',{},
            [('reconcile',f'Which current authorities, boundaries, status claims and supersessions are declared by {p}, and which need primary-source verification?')])
for name,why in [
('ALL_PROSE_ATOMS','Documents are enumerated but their sentences/atoms and accepted-design requirements are not yet enumerated.'),
('DYNAMIC_REACHABILITY','Static symbol inventory does not resolve dynamic calls, runtime/generated objects or actual reader edges.'),
('STRATEGY_IDENTITY','Strategy module candidates are not a complete named/versioned strategy registry reconciliation. configs/strategies existence is recorded separately.'),
('EXTERNAL_VOCABULARY','External-term universe, definitions and internal mappings have not been enumerated.'),
('CONFIG_VARIANTS','Only active JSON leaves are enumerated. Alternative versions, environment variable NAMES, default paths and conditional branches need their own inventories. No .env is read.'),
('NON_SRC_SURFACES','scripts, UI, hooks, tests, model artifacts and generated runtime evidence need additional subject-level inventories.'),
('RELATIONSHIP_COMPLETENESS','Input and declared representation edges are candidates; complete cross-object question catalogue and independent denominator review remain open.'),
('PROFILE_BOOTSTRAP','Assertion-class applicability and proof/grounding profiles require registration; all checks remain NOT_ASSESSED.'),
('CRT_DEBT_DOCUMENT','The exact CRT document behind the earlier eleven/twelve debt counts has not been uniquely identified.'),
('POLICY_LABEL_EXTRACTION','Reason map is inventoried; policy/label scopes embedded in source and prose are not fully extracted.')]:
    gaps.append({'gap_id':'inventory-gap:'+name,'status':'OPEN','reason':why,'counts_as_closed':False})
    add('scope_gap',name,'docs/implementation_plan/llm-lookup-closure-contract-2026-11-17.md','scope',{'reason':why},
        [('complete',f'What source-bound inventory and verification resolves {name}: {why}')])
unstable=[p for p,h in sources.items() if not (root/p).is_file() or sha((root/p).read_bytes())!=h]
rows={'universe.jsonl':U,'assertions.jsonl':Q}
for name,records in rows.items():
    with (out/name).open('w',encoding='utf-8',newline='\n') as f:
        for r in records: f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
assert len({r['inventory_id'] for r in U})==len(U)
assert len({r['assertion_id'] for r in Q})==len(Q)
subject_ids={u['inventory_id'] for u in U}
assert all(r['subject_id'] in subject_ids for r in Q)
summary=dict(schema='lookup-inventory-candidate/v0',generated_at_utc=datetime.now(timezone.utc).isoformat(),
    head=head,active_version=version,active_config_values_exported=False,
    source_status_hash_at_start=start_status_hash,source_status_hash_at_end=sha(git('status','--porcelain=v1','-z')),
    snapshot_kind='CONTENT_HASHED_CANDIDATE_NOT_ATOMIC_REPOSITORY_SNAPSHOT',
    source_hashes=sources,source_manifest_sha256=sha(json.dumps(sources,sort_keys=True).encode()),
    changed_during_read=unstable,parse_errors=parse_errors,
    counts={'universe':len(U),'assertions':len(Q),'source_files':len(source_paths),'source_hashes':len(sources)},
    by_kind=dict(sorted(collections.Counter(r['kind'] for r in U).items())),
    assertion_counts_by_kind=dict(sorted(collections.Counter(r['kind'] for r in Q).items())),
    concept_statuses=dict(collections.Counter(c.get('status') for c in concepts.values())),
    duplicate_formula_ids={k:v for k,v in formula_ids.items() if len(v)>1},
    strategy_package_directory_exists=(root/'configs/strategies').is_dir(),
    open_scope_gaps=gaps,denominator_status='CANDIDATE_NOT_FROZEN',
    lookup_closure='UNMEASURED',certified_assertions=0,
    certification_note='No assertion assessment was executed; zero admitted here does not mean existing code has zero proofs.',
    artifacts={n:{'sha256':sha((out/n).read_bytes()),'rows':len(v)} for n,v in rows.items()})
(out/'snapshot.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
table='\n'.join('| '+k+' | '+str(v)+' | '+str(summary['assertion_counts_by_kind'].get(k,0))+' |' for k,v in summary['by_kind'].items())
readme=f"""# Required assertion inventory — candidate v0

Generated from working-tree bytes on 2026-11-17. Source hashes and generation time are in snapshot.json.

**Lookup closure: UNMEASURED. Denominator: CANDIDATE_NOT_FROZEN.**
This is the enumeration step, not semantic verification. All {len(Q):,} assertion obligations remain
NOT_ASSESSED. No source behavior, concept predicate, or accepted design is certified by these rows.

## Counts

| Kind | Universe subjects | Required question/assertion obligations |
|---|---:|---:|
{table}

Total: {len(U):,} subjects and {len(Q):,} obligations. Read {len(sources):,} source documents/files.
Parse errors: {len(parse_errors)}. Files detected changing during extraction: {len(unstable)}.
These counts describe this explicit enumeration algorithm, not a complete repository-wide meaning surface.

## Files and interpretation

- universe.jsonl: source-derived subjects, source locators, observed declarations and local inventory IDs.
- assertions.jsonl: concrete questions/obligations for those subjects and five unassessed checks.
- snapshot.json: source hashes, output hashes/counts, gaps, parser diagnostics, snapshot limitations.
- generation.md: exact extraction code and replay instructions.

Local lookup-u/lookup-q/inventory-gap IDs are audit IDs only, not registered semantic IDs.
Observed fields are declarations copied for lookup; they do not establish truth or current reachability.
Templates intentionally create candidate obligations; composite questions still require later atomic
decomposition. Do not use this row count as a finalized atom denominator.
A path/locator and source hash are navigational evidence, not an equivalence proof.

## Scope limitations that block repository-wide 100%

"""+'\n'.join('- **'+g['gap_id']+'**: '+g['reason'] for g in gaps)+"""
\n## Freeze and payment order

1. Independently reconcile enumerated paths and identities against authoritative inventories.
2. Resolve parse errors and concurrent changes; establish an atomic or locked validation snapshot.
3. Reconcile actual strategy IDs and design acceptance/supersession. No missing directory implies no strategies.
4. Expand policy/label, external vocabulary, non-src and config-variant inventories; preserve all open subjects.
5. Atomize required questions under versioned assertion-class profiles; justify applicability before evaluation.
6. Review/freeze U and Q and their hashes; record later additions/removals as denominator revisions.
7. Assess discovery and meaning first, then mapping, composition and freshness. Cite proof/negative controls.
8. Mark closure only on executed evidence. Debt disposition never becomes an answered assertion.
"""
(out/'README.md').write_text(readme,encoding='utf-8')
print(json.dumps({k:summary[k] for k in ['counts','by_kind','concept_statuses','changed_during_read','parse_errors','strategy_package_directory_exists']},ensure_ascii=False))

```
