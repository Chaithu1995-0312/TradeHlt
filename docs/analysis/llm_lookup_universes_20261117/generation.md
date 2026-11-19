# Finite universe census recipe

This is a documentation audit recipe. It creates a finite candidate-carrier packet, preserves
prior obligations, exports no production config values, and does not certify semantic membership.
Run from the repository root using the repository venv. Do not replay after independent review
without invalidating that review's pinned hashes.

```powershell
$recipe = Get-Content -Raw docs/analysis/llm_lookup_universes_20261117/generation.md
$block = [regex]::Match($recipe, '(?s)```python\r?\n(.*?)\r?\n```').Groups[1].Value
$block | & .\venv\Scripts\python.exe -B -
```

```python
import ast, collections, hashlib, json, re, subprocess, copy
from pathlib import Path
from datetime import datetime, timezone
import yaml
root=Path.cwd();out=root/'docs/analysis/llm_lookup_universes_20261117'
prior=root/'docs/analysis/llm_lookup_expansion_20261117'
inv=root/'docs/analysis/llm_lookup_inventory_20261117'
out.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def jid(v):return sha(json.dumps(v,sort_keys=True,ensure_ascii=False,default=str).encode())
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8') as f:
        for l in f:yield json.loads(l)
def save(n,v):(out/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def save_rows(n,rs):
    with (out/n).open('w',encoding='utf-8',newline='\n') as f:
        for r in rs:f.write(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n')
PM=load(prior/'manifest.json');S=load(inv/'snapshot.json')
for n,v in PM['artifacts'].items():assert sha((prior/n).read_bytes())==v['sha256'],n
U={u['inventory_id']:u for u in rows(inv/'universe.jsonl')}
SS=list(rows(prior/'set_requirements.jsonl'))
D=load(prior/'amended_rules.json')
R=load(root/'docs/governance/llm_lookup_assertion_classes.json')
A={}
for folder in [root/'docs/analysis/llm_lookup_atoms_20261117',prior]:
    name='atoms.jsonl' if folder.name=='llm_lookup_atoms_20261117' else 'amendments.jsonl'
    for a in rows(folder/name):
        if a['atom_id'] in A:A[a['atom_id']]['parent_ids']=sorted(set(A[a['atom_id']]['parent_ids']+a['parent_ids']))
        else:A[a['atom_id']]=a
assert len(A)==PM['counts']['effective_requirement_atoms']
# This corpus is a declared candidate source boundary, not a repository-wide completeness claim.
listed=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','--',
 'src','tests','scripts','docs/governance','configs/formulas','configs/research/measurement_contracts'],text=True).splitlines())
own_change='CH-lookup-finite-universes-20261117'
newpaths={p for p in listed if Path(p).suffix.lower() in {'.py','.md','.json','.jsonl','.yaml','.yml'}
 and (root/p).is_file() and own_change not in p and '.env' not in Path(p).parts}
paths=sorted(set(S['source_hashes'])|newpaths)
files=[];F={};anchors=[];parse_errors=[];missing=[];old_drift=[]
# Reject duplicate YAML/JSON mapping keys rather than silently selecting the last value.
class Unique(yaml.CSafeLoader):pass
def mapping(loader,node,deep=False):
    d={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        if key in d:raise ValueError('duplicate mapping key')
        d[key]=loader.construct_object(v,deep=deep)
    return d
Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
def object_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def walkfields(v,path=''):
    yield path,v
    if isinstance(v,dict):
        for k,x in sorted(v.items(),key=lambda kv:str(kv[0])):
            q=str(k).replace('~','~0').replace('/','~1');yield from walkfields(x,path+'/'+q)
    elif isinstance(v,list):
        for i,x in enumerate(v):yield from walkfields(x,path+'/'+str(i))
materialized_ast=(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Call,ast.Compare,
 ast.If,ast.IfExp,ast.While,ast.For,ast.AsyncFor,ast.Match,ast.Return,ast.Yield,ast.YieldFrom,ast.arg,ast.Raise)
for p in paths:
    path=root/p
    if not path.is_file():missing.append(p);continue
    b=path.read_bytes();h=sha(b)
    try:t=b.decode('utf-8-sig')
    except UnicodeDecodeError:parse_errors.append(dict(source=p,kind='DECODE_ERROR'));continue
    cohort='ORIGINAL_MATCH' if S['source_hashes'].get(p)==h else 'ORIGINAL_CHANGED' if p in S['source_hashes'] else 'SUPPLEMENTAL_CURRENT'
    if cohort=='ORIGINAL_CHANGED':old_drift.append(dict(source=p,old_sha256=S['source_hashes'][p],current_sha256=h))
    fid='lookup-file:'+sha(p.encode())[:20]
    rec=dict(file_id=fid,path=p,sha256=h,bytes=len(b),codepoints=len(t),line_count=len(t.splitlines()),
        cohort=cohort,ast_node_count=0,ast_type_counts={},parsed_registry_fields=0)
    F[p]=rec;files.append(rec)
    if p.endswith('.py'):
        try:
            tree=ast.parse(t,filename=p)
            counts=collections.Counter()
            for i,n in enumerate(ast.walk(tree)):
                counts[type(n).__name__]+=1
                if isinstance(n,materialized_ast):
                    aid='lookup-anchor:'+jid([fid,'AST',i])[:24]
                    anchors.append(dict(anchor_id=aid,file_id=fid,kind='AST',address=i,
                        node_type=type(n).__name__,line=n.lineno,column=n.col_offset,
                        end_line=n.end_lineno,end_column=n.end_col_offset))
            rec['ast_type_counts']=dict(sorted(counts.items()));rec['ast_node_count']=sum(counts.values())
        except SyntaxError as e:parse_errors.append(dict(source=p,kind='AST_ERROR',line=e.lineno,error=e.msg))
    # Parse structured authorities; evidence blobs remain factored by file/line/span.
    structured=(p.startswith('configs/formulas/') or p in ['active_models.yaml','docs/governance/miar_registry.json',
      'docs/governance/closure_authority_index.json','docs/governance/config_unit_registry.json',
      'docs/governance/llm_lookup_assertion_classes.json','docs/governance/jsonl_claim_catalog.yaml',
      'docs/governance/feature_semantic_contract_v1.json','docs/governance/feature_consumer_alignment_index-2026-07-14.json',
      'docs/governance/feature_consumer_binding_manifest_fc05-2026-07-10.json'])
    if structured and path.suffix.lower() in {'.json','.yaml','.yml'}:
        try:
            obj=json.loads(t,object_pairs_hook=object_pairs) if p.endswith('.json') else yaml.load(t,Loader=Unique)
            for pointer,value in walkfields(obj):
                aid='lookup-anchor:'+jid([fid,'FIELD',pointer])[:24]
                anchors.append(dict(anchor_id=aid,file_id=fid,kind='FIELD',address=pointer,
                    value_type=type(value).__name__,value_sha256=jid(value)))
                rec['parsed_registry_fields']+=1
        except (ValueError,yaml.YAMLError) as e:parse_errors.append(dict(source=p,kind='REGISTRY_ERROR',error=str(e)))
save_rows('anchors.jsonl',anchors)
source_manifest=dict(schema='lookup-finite-source-corpus/v1',captured_at_utc=datetime.now(timezone.utc).isoformat(),
 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
 corpus_policy='Original inventory paths plus git-listed src/tests/scripts, governance text and formula/measurement-contract text. No .env, external data, results, runtime logs or model binaries.',
 source_files=files,original_context_drift=old_drift,missing_sources=missing,parse_errors=parse_errors,
 source_epoch_policy='Original and supplemental cohorts explicit. Changed original subject contexts remain blocked for semantic completeness.',
 scope_limit='Finite candidate corpus only. Full runtime/generated/external-vocabulary universes not certified.')
save('source_manifest.json',source_manifest)
def typesum(names):
    return sum(sum(f['ast_type_counts'].get(n,0) for n in names) for f in files)
pyfiles=[f for f in files if f['path'].endswith('.py')]
mdfiles=[f for f in files if f['path'].endswith('.md')]
proofs=[f for f in files if f['path'].startswith(('docs/governance/','configs/research/measurement_contracts/')) and Path(f['path']).suffix in {'.json','.jsonl','.yaml','.yml'}]
def domain(kind,count,representation,selector,**kw):
    return dict(kind=kind,cardinality=count,representation=representation,selector=selector,**kw)
domains={
 'subjects':domain('FINITE_IDS',len(U),'original universe.jsonl inventory IDs','All original subjects'),
 'requirements':domain('FINITE_IDS',len(A),'Original atom IDs union amendment IDs','All effective requirements, including failed/open obligations'),
 'collections':domain('FINITE_IDS',len(SS),'set_requirements.jsonl set IDs','All collection requirements'),
 'classes':domain('FINITE_IDS',len(R['classes']),'llm_lookup_assertion_classes.json class IDs','Registered lookup assessment classes only'),
 'checks':domain('FINITE_IDS',5,['discovery','meaning','mapping','composition','freshness'],'All five required checks'),
 'files':domain('FINITE_FILES',len(files),'source_manifest.json source_files','Every admitted source file'),
 'design_documents':domain('FINITE_IDS',sum(u['kind']=='design_policy_document_candidate' for u in U.values()),'original subject IDs','All original design-policy document candidates, regardless of status'),
 'source_symbols':domain('FINITE_IDS',sum(u['kind']=='source_symbol' for u in U.values()),'original subject IDs','Original source declarations; supplemental declarations have AST identities'),
 'identity_subjects':domain('FINITE_IDS',sum(u['kind'] in ['concept','ontology_identity','vector_slot','declared_consumer_edge','strategy_source_candidate'] or u['kind'].startswith('representation_') for u in U.values()),'original subject IDs','Declared concept/formula/slot/representation/branch identities and unresolved strategy candidates'),
 'config_leaves':domain('FINITE_IDS',sum(u['kind']=='active_config_leaf' for u in U.values()),'original subject IDs','Original active config leaf paths; values omitted'),
 'divergences':domain('FINITE_IDS',sum(u['kind']=='recorded_divergence' for u in U.values()),'original subject IDs','All declared divergence records'),
 'terminal_patterns':domain('FINITE_IDS',sum(u['kind']=='terminal_reason' for u in U.values()),'original subject IDs','Declared exact/prefix patterns; not expanded runtime strings'),
 'scope_gaps':domain('FINITE_IDS',sum(u['kind']=='scope_gap' for u in U.values()),'original subject IDs','All named original scope gaps'),
 'registry_fields':domain('FINITE_ADDRESSES',sum(f['parsed_registry_fields'] for f in files),'anchors.jsonl FIELD addresses','All fields of explicitly selected structured authorities; containers included'),
 'ast_nodes':domain('FINITE_ADDRESSES',sum(f['ast_node_count'] for f in files),'Per-file ast.walk ordinal range [0,ast_node_count)','All AST occurrences, including unmaterialized nodes',files=len(pyfiles)),
 'call_sites':domain('FINITE_ADDRESSES',typesum(['Call']),'AST ordinals filtered by node_type=Call','Every AST call site in admitted Python'),
 'comparison_sites':domain('FINITE_ADDRESSES',typesum(['Compare']),'AST ordinals filtered by node_type=Compare','Every syntactic comparison'),
 'decision_sites':domain('FINITE_ADDRESSES',typesum(['If','IfExp','While','For','AsyncFor','Match','Assert','Raise']),'AST type filter','Every listed control/decision occurrence'),
 'signature_inputs':domain('FINITE_ADDRESSES',typesum(['arg']),'AST ordinals filtered by node_type=arg','Every declared signature argument'),
 'explicit_outputs':domain('FINITE_ADDRESSES',typesum(['Return','Yield','YieldFrom']),'AST type filter','Every explicit return/yield occurrence'),
 'expression_sites':domain('FINITE_ADDRESSES',sum(sum(v for k,v in f['ast_type_counts'].items() if k in {c.__name__ for c in ast.expr.__subclasses__()}) for f in files),'AST ordinals with isinstance(node,ast.expr)','All syntax expressions; actual effects/dataflow not inferred'),
 'proof_record_files':domain('FINITE_FILES',len(proofs),'source_manifest file IDs filtered by declared path/suffix','Candidate evidence containers; existence never proves execution'),
 'proof_record_lines':domain('FINITE_ADDRESSES',sum(f['line_count'] for f in proofs),'Per-evidence-file line range [1,line_count]','All lines in candidate evidence containers; not parsed execution records'),
 'document_spans':domain('FACTORED_INTERVALS',sum(f['codepoints']*(f['codepoints']+1)//2 for f in mdfiles),'(file_id,start,end), 0 <= start < end <= codepoints','All nonempty contiguous Unicode-codepoint intervals in admitted Markdown',segmented_sentences=False),
 'text_spans':domain('FACTORED_INTERVALS',sum(f['codepoints']*(f['codepoints']+1)//2 for f in files),'(file_id,start,end), 0 <= start < end <= codepoints','All nonempty contiguous Unicode-codepoint intervals in admitted text',segmented_atoms=False),
}
save('domains.json',dict(schema='lookup-finite-carriers/v1',domains=domains,
 interpretation='These are finite candidate carriers. Domain cardinalities are not semantic-member counts or a lookup/TRUTH denominator. Products denote possible role assignments, never asserted relations.',
 interval_policy='All codepoint boundaries are addressable. Multi-span/non-contiguous atoms, implicit assertions and unregistered vocabulary require a separate segmentation/representation decision.'))
# Every family gets an explicit membership criterion and a finite source carrier.
# The membership predicates below are declarative review requirements, not executable truth proofs.
specs={
 'affected_assertion_set':(['requirements'],'A required assertion actually depends on the divergence, with a traced reader/meaning dependency.','Trace divergence-to-reader-to-assertion relations; no name match suffices.'),
 'affected_decision_set':(['decision_sites','requirements'],'A decision is governed by the exact full config path and branch condition.','Resolve config path/alias/dataflow to each decision and preserve inactive branches.'),
 'boundary_set':(['text_spans','registry_fields'],'An accepted boundary states scope, trigger, authority and reader.','Atomize policy statements and reconcile acceptance/reader scope.'),
 'caller_set':(['call_sites','source_symbols'],'The call site can invoke the subject under an explicitly scoped execution context.','Resolve lexical/import/attribute/dynamic binding; runtime multiplicity requires abstraction.'),
 'comparison_rule_set':(['comparison_sites','registry_fields'],'A comparison consumes this quantity with compatible operand units and timing.','Resolve operands and direction/absence/threshold interpretation.'),
 'composed_claim_set':(['requirements','text_spans'],'The assertion is a documented composition of this quantity and accepted meanings.','Register composed assertion identities and verify the composition.'),
 'composition_binding_set':(['expression_sites','identity_subjects','requirements'],'The operator, operands, selector, threshold and result claim form this exact binding.','Establish typed roles; do not form a cross-product as asserted members.'),
 'configuration_set':(['config_leaves','registry_fields','expression_sites'],'The complete config path or declared parameter actually influences the subject.','Resolve full paths, aliases, defaults and transformations; config variants remain explicit.'),
 'conflict_set':(['requirements','text_spans','registry_fields'],'Two source assertions have overlapping scope and incompatible meanings/status.','Reconcile both authorities and their scope before classifying conflict.'),
 'consumer_set':(['ast_nodes','identity_subjects','registry_fields'],'A source reader actually consumes the subject quantity or representation.','Prove dataflow/activation/interpretation and account for generated/external readers.'),
 'dependency_binding_set':(['ast_nodes','source_symbols','config_leaves'],'The source-target role/transform/timing/configuration dependency is real.','Resolve dependency edges and conditional availability without homonym inference.'),
 'design_set':(['design_documents','text_spans','registry_fields'],'The design is accepted and explicitly governs this subject.','Reconcile design acceptance, version, supersession and symbol-specific binding.'),
 'dynamic_surface_inventory':(['ast_nodes','registry_fields'],'The site declares or generates a reader/producer surface under a named abstraction.','Define a finite quotient for generated/runtime objects and prove its coverage.'),
 'emitter_set':(['call_sites','registry_fields'],'The emitting call/branch produces a reason in this declared terminal pattern.','Resolve reason expression, context and longest-match classification.'),
 'emitter_variant_binding_set':(['call_sites','terminal_patterns','decision_sites'],'The branch/reason-pattern/terminal-authority binding is exact.','Prove runtime reason expression belongs to the declared pattern class.'),
 'entry_rule_set':(['decision_sites','registry_fields','text_spans'],'An accepted condition is part of this strategy entry rule.','Reconcile strategy identity/activation and atomize combined conditions.'),
 'evidence_gap_set':(['requirements','checks','scope_gaps'],'A specific required check or named scope obligation lacks admissible evidence.','Assess evidence sufficiency per requirement; absence of a file alone is insufficient.'),
 'executed_evidence_set':(['proof_record_files','proof_record_lines','registry_fields'],'A source/hash/scope-bound proof or test execution supports this exact assertion.','Validate execution, input/source hashes, scope, negative controls and result.'),
 'forbidden_conclusion_set':(['requirements','text_spans','registry_fields'],'An accepted policy forbids this registered conclusion in a stated scope.','Register the admissible conclusion language and policy boundaries; arbitrary prose is not bounded here.'),
 'input_set':(['signature_inputs','ast_nodes','registry_fields'],'An explicit/implicit dependency supplies an input to the subject under scoped semantics.','Account for signatures, globals, closure/state, external inputs and availability.'),
 'interpretation_contract_set':(['identity_subjects','registry_fields','text_spans'],'A reader/version has an accepted interpretation of this quantity.','Reconcile versioned reader meaning, units, timing and transformations.'),
 'loader_set':(['source_symbols','call_sites','registry_fields'],'A loader resolves this exact config path and activation branch.','Trace loader/factory/default/override chains from the canonical config loader.'),
 'open_debt_set':(['divergences','requirements','checks','scope_gaps'],'A named unresolved obligation remains open with an affected assertion and remedy.','Reconcile debt status, settlement evidence and hidden/free-text debt statements.'),
 'outcome_claim_set':(['requirements','text_spans','registry_fields'],'The strategy outcome assertion is explicitly stated with walk/basis/cost/scope.','Separate label, outcome and promotion/approval meanings.'),
 'parameter_set':(['signature_inputs','registry_fields','config_leaves'],'A declared or implementation parameter affects subject identity or computation.','Bind canonical implementation signatures/config references and identity-bearing roles.'),
 'permitted_conclusion_set':(['requirements','text_spans','registry_fields'],'An accepted policy permits this registered conclusion in a stated scope.','Register the bounded conclusion language and prove policy entailment.'),
 'policy_decision_binding_set':(['decision_sites','requirements','text_spans','registry_fields'],'This policy controls this decision/conclusion under the stated condition and authority.','Resolve full path, policy scope, decision trigger and label versus outcome.'),
 'prose_atom_inventory':(['text_spans','classes','requirements','identity_subjects'],'The source assertion is a reviewed atom with sentence identity and full qualifier coverage.','Review segmentation, implicit/non-contiguous claims and residual terms; intervals are not atoms.'),
 'qualifier_set':(['registry_fields','text_spans'],'The qualifier is entailed by the accepted definition or implementation scope.','Atomize prose qualifiers, conditions, units, absence, timing and parameterization.'),
 'reader_interpretation_binding_set':(['ast_nodes','identity_subjects','registry_fields'],'This reader/version/key/transform/timing/configuration/activation tuple is actual.','Resolve every required tuple role and preserve historical/inactive readers.'),
 'registry_identity_set':(['identity_subjects','registry_fields'],'The registered identity or explicitly recorded unbound/refused status applies to the subject.','Reconcile all selected registries, strategy identities, aliases and canonical versus legacy slots.'),
 'requirement_binding_set':(['requirements','source_symbols','identity_subjects','text_spans','registry_fields'],'This accepted requirement binds these symbols/identities/readers/status/evidence.','Obtain stable requirement IDs and per-requirement acceptance/binding evidence.'),
 'requirement_evidence_set':(['requirements','proof_record_files','proof_record_lines','registry_fields'],'This requirement has this specific admissible evidence record.','Bind executions and proof scope to the requirement, not the whole document.'),
 'requirement_identity_set':(['requirements','identity_subjects','registry_fields'],'This requirement binds this registered semantic/strategy/formula identity.','Verify term-level identity and avoid invented bindings for unregistered concepts.'),
 'requirement_reader_set':(['requirements','ast_nodes','identity_subjects'],'This requirement governs this actual reader/version/interpretation.','Resolve reader identity, activation and historical scope.'),
 'requirement_set':(['document_spans','registry_fields'],'This is an atomic requirement of the accepted/versioned document.','Reconcile acceptance and enumerate each explicit/implicit requirement with residual review.'),
 'requirement_symbol_set':(['requirements','source_symbols','ast_nodes'],'This requirement binds this precise source symbol or generated-site abstraction.','Resolve symbol identity/version and generated/dynamic sites explicitly.'),
 'schema_set':(['registry_fields','source_symbols','ast_nodes'],'This schema constrains the complete config path and type/activation semantics.','Resolve schema/accessor/dataclass/validator behavior and ignored metadata status.'),
 'scope_inventory':(['scope_gaps','files','subjects','requirements'],'The named gap has an exhaustive source-bound subject/requirement inventory.','Use gap-specific admission boundaries; recording the gap does not resolve it.'),
 'selector_rule_set':(['decision_sites','registry_fields','text_spans'],'This exact selector participates in the slot/strategy composition.','Resolve ordering, last/direction semantics, timing, side and config branches.'),
 'sentence_inventory':(['document_spans'],'The source interval is a reviewed complete sentence with stable sentence_id.','Resolve Markdown tables/lists/code/prose and sentence boundary ambiguities.'),
 'supersession_set':(['design_documents','requirements','text_spans','registry_fields'],'An accepted decision supersedes an identified source/assertion in a stated scope.','Distinguish proposed, historical, stale and explicitly superseded authorities.'),
 'term_provenance_set':(['text_spans','identity_subjects','registry_fields','requirements'],'Each asserted term resolves to the exact source/concept/external definition or named debt.','External vocabulary and per-term tags must be registered; code-span coverage is insufficient.'),
 'threshold_rule_set':(['comparison_sites','decision_sites','config_leaves','registry_fields'],'The comparison threshold has the correct quantity, units, direction, timing and config scope.','Trace full threshold/config paths and prove composed rule meaning.'),
 'transformation_set':(['expression_sites','registry_fields'],'This operation actually transforms the source quantity for the named reader/branch.','Prove ordered dataflow, units, availability and per-reader interpretation.'),
 'output_set':(['explicit_outputs','ast_nodes','registry_fields'],'This explicit/implicit result or effect is an output of the subject under scope.','Include implicit returns, mutations, exceptions, side effects and generated outputs.'),
 'divergence_set':(['divergences','registry_fields','text_spans'],'A declared or newly evidenced difference applies to the concept in a stated scope.','Declared-list enumeration does not prove absence of unrecorded differences.'),
 'reason_variant_set':(['terminal_patterns','call_sites','text_spans'],'The declared reason pattern class covers the scoped runtime reason variants.','Prefix patterns may denote infinitely many strings; prove a finite quotient or keep raw-string completeness unestablished.')
}
role_domains={
 'subject_id':['subjects'],'scope':['text_spans','registry_fields'],
 'membership_evidence':['proof_record_files','proof_record_lines','registry_fields'],
 'requirement_id':['requirements'],'symbol_id':['source_symbols','ast_nodes'],
 'semantic_identity':['identity_subjects'],'reader_id':['ast_nodes','identity_subjects','source_symbols'],
 'implementation_status':['registry_fields','text_spans'],'evidence_id':['proof_record_files','proof_record_lines','registry_fields'],
 'condition':['decision_sites','registry_fields','text_spans'],'reader_version':['registry_fields','text_spans'],
 'quantity_id':['identity_subjects'],'position_or_key':['registry_fields','text_spans'],
 'transform':['expression_sites','registry_fields'],'units':['registry_fields','text_spans'],
 'timing':['registry_fields','text_spans'],'configuration':['config_leaves','registry_fields'],
 'activation':['registry_fields','decision_sites'],'operator':['expression_sites','registry_fields'],
 'operand_ids':['expression_sites','identity_subjects'],'selector':['decision_sites','expression_sites','registry_fields'],
 'threshold_quantity':['identity_subjects','config_leaves','expression_sites'],'result_claim':['requirements','text_spans'],
 'domain':['registry_fields','text_spans'],'emitter_symbol':['source_symbols','call_sites'],
 'branch':['decision_sites'],'reason_pattern':['terminal_patterns'],'match_mode':['registry_fields'],
 'terminal_authority':['registry_fields'],'edge_id':['requirements','ast_nodes','registry_fields'],
 'source_symbol':['source_symbols','ast_nodes'],'target_symbol':['source_symbols','identity_subjects'],
 'role':['registry_fields','text_spans'],'policy_id':['registry_fields','text_spans'],
 'decision_id':['decision_sites','requirements'],'allowed_or_forbidden_conclusion':['requirements','text_spans'],
 'authority_id':['registry_fields','design_documents'],'sentence_id':['document_spans'],
 'atom_id':['requirements','text_spans'],'term_span':['text_spans'],'term_role':['registry_fields','text_spans'],
 'code_symbol_or_concept_or_external_id':['identity_subjects','source_symbols','registry_fields'],
 'provenance_tier':['registry_fields'],'debt_id':['requirements','scope_gaps','divergences'],
 'remedy':['requirements','text_spans']
}
familycounts=collections.Counter(s['facet'] for s in SS)
assert set(specs)==set(familycounts),(set(specs)-set(familycounts),set(familycounts)-set(specs))
bindings=[];strata=collections.defaultdict(list);familyrecords=[]
for s in SS:
    u=U[s['subject_id']];f=s['facet'];cohort=F.get(u['source'],{}).get('cohort','MISSING')
    sid='lookup-stratum:'+jid([f,u['kind'],A[s['set_id']]['condition'],cohort])[:24]
    br=dict(set_id=s['set_id'],subject_id=s['subject_id'],family=f,subject_kind=u['kind'],
        stratum_id=sid,source_file_id=F.get(u['source'],{}).get('file_id'),
        original_subject_context_sha256=jid(u),source_cohort=cohort,
        original_enumeration_status=s['enumeration_status'],existing_member_count=len(s['member_ids']),
        assertion_condition=A[s['set_id']]['condition'],
        applicability='PENDING_INDEPENDENT_DECISION',
        semantic_membership='NOT_ASSESSED',semantic_completeness='PENDING_INDEPENDENT_DECISION')
    bindings.append(br);strata[sid].append(br)
for f,n in sorted(familycounts.items()):
    ds,criterion,remedy=specs[f];assert all(d in domains for d in ds)
    members=[s for s in SS if s['facet']==f]
    roles=D['facets'][f].get('member_roles',['subject_id','member_anchor_id','scope','membership_evidence'])
    typed_roles={r:(ds if r=='member_anchor_id' else role_domains[r]) for r in roles}
    role_counts={r:sum(domains[d]['cardinality'] for d in refs) for r,refs in typed_roles.items()}
    tuple_capacity=1
    for count in role_counts.values():tuple_capacity*=count
    familyrecords.append(dict(family=f,class_id=D['facets'][f]['class_id'],total_collections=n,
        original_unresolved=sum(s['enumeration_status']=='UNRESOLVED' for s in members),
        original_status_counts=dict(collections.Counter(s['enumeration_status'] for s in members)),
        carrier_domain_refs=ds,member_roles=roles,member_role_carriers=typed_roles,
        role_carrier_cardinalities=role_counts,complete_tuple_capacity=tuple_capacity,
        role_identity_policy='Each role holds a typed source/domain address; free-form future strings and new external IDs are outside this candidate representation. Lists/multiple operands/compound roles require further schema decisions. UNKNOWN/null is an incomplete observation, never a verified member.',
        carrier_expression='FINITE_TAGGED_UNION('+','.join(ds)+'); tuple roles draw from these carriers only where type-admissible',
        carrier_cardinality=sum(domains[d]['cardinality'] for d in ds),
        tuple_policy='Finite role assignments are factored, never asserted by cross-product. Source-span anchoring is a candidate representation; implicit/unregistered terms may exceed it.',
        carrier_scope='Admitted fixed source corpus and existing required assertions only',
        membership_criterion=criterion,membership_implementation='DECLARATIVE_NOT_EXECUTABLE',
        semantic_finiteness='NOT_PROVEN_FOR_FULL_REQUIRED_MEANING',
        negative_space_witness_required=remedy,
        applicability_rule='REQUIRED by default for each original collection obligation. No N/A from missing evidence, empty projections, deprecated status or candidate-carrier absence.',
        completeness_decision='PENDING_INDEPENDENT_REVIEW'))
save('universe_contracts.json',dict(schema='lookup-universe-contracts/v1',
 authority='Documentation-owned candidate universe declarations, not runtime/concept registration.',
 denominator_policy='No original obligation removed or marked closed. No carrier count is a response-TRUTH or lookup denominator.',
 source_scope='Finite carrier completeness and required semantic-set completeness are different decisions.',
 full_semantic_set_finiteness='NOT_ESTABLISHED merely by a finite source carrier.',
 families=familyrecords))
save_rows('collection_bindings.jsonl',sorted(bindings,key=lambda r:r['set_id']))
coverage=dict(schema='lookup-family-coverage/v1',families={r['family']:dict(total=r['total_collections'],
 unresolved=r['original_unresolved'],status_counts=r['original_status_counts']) for r in familyrecords},strata=[])
for sid,bs in sorted(strata.items()):
    first=bs[0];ids=sorted(r['set_id'] for r in bs)
    coverage['strata'].append(dict(stratum_id=sid,family=first['family'],subject_kind=first['subject_kind'],
      assertion_condition=first['assertion_condition'],source_cohort=first['source_cohort'],count=len(bs),
      set_ids_sha256=jid(ids),context_rows_sha256=jid(sorted(bs,key=lambda r:r['set_id'])),
      applicability='PENDING_INDEPENDENT_DECISION',
      representative_set_ids=ids[:3]))
save('family_coverage.json',coverage)
# Controls intentionally reject counterfeit completeness, scope narrowing and unsupported N/A.
def validate(contracts,bb,cv):
    assert {r['family'] for r in contracts}==set(familycounts)
    assert {r['set_id'] for r in bb}=={r['set_id'] for r in SS} and len(bb)==len(SS)
    for r in contracts:
        assert r['carrier_cardinality']==sum(domains[d]['cardinality'] for d in r['carrier_domain_refs'])
        assert set(r['member_roles'])==set(r['member_role_carriers'])
        capacity=1
        for role,refs in r['member_role_carriers'].items():
            count=sum(domains[d]['cardinality'] for d in refs)
            assert count==r['role_carrier_cardinalities'][role]
            capacity*=count
        assert capacity==r['complete_tuple_capacity']
        assert r['semantic_finiteness']=='NOT_PROVEN_FOR_FULL_REQUIRED_MEANING'
        assert r['membership_implementation']=='DECLARATIVE_NOT_EXECUTABLE'
        assert r['completeness_decision']=='PENDING_INDEPENDENT_REVIEW'
    for br in bb:
        assert br['applicability']=='PENDING_INDEPENDENT_DECISION'
        assert br['semantic_membership']=='NOT_ASSESSED'
        assert br['original_subject_context_sha256']==jid(U[br['subject_id']])
        assert br['assertion_condition']==A[br['set_id']]['condition']
        assert br['family']==A[br['set_id']]['facet']
    assert sum(s['count'] for s in cv['strata'])==len(SS)
    for s in cv['strata']:
        bs=sorted([b for b in bb if b['stratum_id']==s['stratum_id']],key=lambda r:r['set_id'])
        assert len(bs)==s['count'] and jid([b['set_id'] for b in bs])==s['set_ids_sha256']
        assert jid(bs)==s['context_rows_sha256']
validate(familyrecords,bindings,coverage)
controls={}
def reject(name,cc=None,bb=None,cv=None):
    try:validate(familyrecords if cc is None else cc,bindings if bb is None else bb,coverage if cv is None else cv)
    except (AssertionError,KeyError):controls[name]='REJECTED'
    else:raise AssertionError(name)
reject('dropped_family',cc=familyrecords[1:])
reject('dropped_collection',bb=bindings[1:])
cc=copy.deepcopy(familyrecords);cc[0]['semantic_finiteness']='COMPLETE';reject('finite_carrier_promoted_to_semantic_complete',cc=cc)
bb=list(bindings);bb[0]=dict(bb[0],applicability='NOT_APPLICABLE');reject('unsupported_not_applicable',bb=bb)
bb=list(bindings);bb[0]=dict(bb[0],original_subject_context_sha256='0'*64);reject('stale_subject_context',bb=bb)
bb=list(bindings);bb[0]=dict(bb[0],assertion_condition='NEVER');reject('weakened_obligation_condition',bb=bb)
cv=copy.deepcopy(coverage);cv['strata'][0]['count']-=1;reject('stratum_denominator_shrink',cv=cv)
cc=copy.deepcopy(familyrecords);cc[0]['carrier_cardinality']+=1;reject('fabricated_carrier_count',cc=cc)
changed=[f['path'] for f in files if not (root/f['path']).is_file() or sha((root/f['path']).read_bytes())!=f['sha256']]
validation=dict(schema='lookup-universe-structural-validation/v1',result='PASS',negative_controls=controls,
 all_collection_lineage_preserved=True,denominator_status='NOT_FROZEN',
 independent_review='PENDING',semantic_membership='NOT_ASSESSED',
 scope='Structural provenance/finiteness checks only; no semantic or applicability decision issued here.')
save('validation.json',validation)
counts=dict(families=len(familyrecords),families_with_unresolved=sum(r['original_unresolved']>0 for r in familyrecords),
 collections=len(SS),original_unresolved=sum(r['original_unresolved'] for r in familyrecords),
 applicability_strata=len(strata),source_files=len(files),anchors=len(anchors),domains=len(domains),
 ast_nodes=domains['ast_nodes']['cardinality'],effective_requirements=len(A))
packet='# Independent universe and applicability review packet\n\n'
packet+='Status: candidate definitions only. Denominator NOT_FROZEN; lookup closure UNMEASURED.\n\n'
packet+='## Scope and measured inputs\n\n'+json.dumps(counts,indent=2)+'\n\n'
packet+='Each original collection has one binding and one independently reviewable stratum. No original obligation is removed. '\
 'All family definitions, source boundaries, context hashes, typed carrier counts, applicability defaults and residuals are explicit.\n\n'
packet+='The admitted corpus supplements the prior src-only scan with git-listed tests/scripts and selected governance/formula/measurement sources. '\
 'This is still not a repository-wide or runtime census. Original changed contexts are marked ORIGINAL_CHANGED, not silently rebound.\n\n'
packet+='## Requested decisions\n\n'
packet+='For every family, separately decide (1) finite candidate carrier validity and its explicit source scope, '\
 '(2) completeness of the full required semantic set, and (3) applicability for every exact stratum of original obligations. '\
 'Accept/reject/defer with reasons and primary-source references. A finite superset is not the required membership set; '\
 'a rejection/deferment is a valid review outcome. Do not approve all semantic completeness merely because source bytes are finite.\n\n'
packet+='Applicability defaults to REQUIRED under the registered classes. Empty/missing/proposed/deprecated records are not N/A evidence. '\
 'Any N/A needs a per-stratum/source/condition-specific reason, independent reviewer identity, scope, evidence and decision hash. '\
 'No missing evidence or unavailable external vocabulary can pay debt or reduce the denominator.\n\n'
packet+='## Material semantic risks\n\n'
packet+='- Prefix patterns may represent infinitely many reason strings; a finite pattern list needs a proved quotient before claiming runtime-variant completeness.\n'\
 '- Dynamic calls/readers/objects and config inputs need explicit abstractions and coverage proofs.\n'\
 '- Text intervals are not sentence boundaries, factual atoms or complete term-provenance tags. Implicit or non-contiguous assertions remain open.\n'\
 '- Candidate evidence-file lines do not establish that a test/proof ran.\n'\
 '- Original scope gaps, external vocab and ungoverned/non-src artifacts remain open; supplemental paths do not automatically close them.\n'\
 '- Tuple role carriers are not asserted relationships; typed edges need source-bound membership evidence.\n\n'
packet+='## Family inventory\n\n| Family | Collections | Previously unresolved | Carrier domains |\n|---|---:|---:|---|\n'
for r in familyrecords:packet+='| '+r['family']+' | '+str(r['total_collections'])+' | '+str(r['original_unresolved'])+' | '+', '.join(r['carrier_domain_refs'])+' |\n'
packet+='\n## Review authority and deliverable\n\n'
packet+='Write review_decisions.json yourself. Pin hashes for universe_contracts.json, source_manifest.json, domains.json, '\
 'family_coverage.json, collection_bindings.jsonl, anchors.jsonl, validation.json, generation.md and this packet. '\
 'Include your agent identity, review scope/limits, adversarial probes, per-family carrier and semantic-completeness decisions, '\
 'and per-stratum applicability decisions tied to context_rows_sha256 and set_ids_sha256. '\
 'Use APPROVE/REJECT/DEFER for carrier/completeness and REQUIRED/NOT_APPLICABLE/DEFER for applicability. '\
 'Independence means separately authored review, not a claim of human acceptance or universal Phi proof. '\
 'Do not change the generation inputs, registries, corpus or source code. Never mark a semantic atom verified through this review.\n'
(out/'review_packet.md').write_text(packet,encoding='utf-8')
inputs={}
for p in [prior/'manifest.json',prior/'amended_rules.json',prior/'set_requirements.jsonl',
 inv/'snapshot.json',inv/'universe.jsonl',root/'docs/governance/llm_lookup_assertion_classes.json']:
    inputs[p.relative_to(root).as_posix()]=sha(p.read_bytes())
names=['universe_contracts.json','source_manifest.json','domains.json','anchors.jsonl','family_coverage.json',
 'collection_bindings.jsonl','review_packet.md','validation.json','generation.md']
manifest=dict(schema='lookup-finite-universe-packet/v1',generated_at_utc=datetime.now(timezone.utc).isoformat(),
 input_hashes=inputs,artifacts={n:sha((out/n).read_bytes()) for n in names},counts=counts,
 changed_during_capture=changed,parse_errors=parse_errors,missing_sources=missing,
 original_context_drift=old_drift,review_status='PENDING_SEPARATE_AUTHOR',
 semantic_membership='NOT_ASSESSED',semantic_completeness='UNESTABLISHED',denominator_status='NOT_FROZEN',
 lookup_closure='UNMEASURED',prior_scope_gaps=PM['scope_gaps'],
 residual_policy='No candidate carrier or review default alone establishes full semantic completeness. No hidden exclusions or closed gaps.')
save('manifest.json',manifest)
print(json.dumps(dict(counts=counts,changed_during_capture=changed,parse_errors=parse_errors,
 original_context_drift=old_drift,negative_controls=controls),indent=2))

```

