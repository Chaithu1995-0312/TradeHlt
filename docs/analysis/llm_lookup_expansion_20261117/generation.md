# Template review and set expansion recipe

This is a documentation audit recipe, not runtime enforcement or a registered production tool.
It preserves earlier snapshots and writes only this directory. Run from the repository root.
The original snapshot is the input boundary: drifted source files are excluded and recorded.
No production configuration values or .env files are exported. Registry fields and AST occurrences
are observations; none is promoted to a verified semantic membership or equivalence proof.

Replay in PowerShell:

```powershell
$recipe = Get-Content -Raw docs/analysis/llm_lookup_expansion_20261117/generation.md
$block = [regex]::Match($recipe, '(?s)```python\r?\n(.*?)\r?\n```').Groups[1].Value
$block | & .\venv\Scripts\python.exe -B -
```

```python
import ast, collections, copy, hashlib, json, re, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
root=Path.cwd()
old=root/'docs/analysis/llm_lookup_atoms_20261117'
inv=root/'docs/analysis/llm_lookup_inventory_20261117'
out=root/'docs/analysis/llm_lookup_expansion_20261117'
out.mkdir(parents=True,exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def jid(v): return sha(json.dumps(v,sort_keys=True,ensure_ascii=False).encode())
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def rows(p): return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
def save(n,v): (out/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def save_rows(n,v):
    with (out/n).open('w',encoding='utf-8',newline='\n') as f:
        for r in v:f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
S=load(inv/'snapshot.json'); AM=load(old/'assessment_manifest.json')
for n,v in S['artifacts'].items():assert sha((inv/n).read_bytes())==v['sha256'],n
for n,h in AM['artifacts'].items():assert sha((old/n).read_bytes())==h,n
assert sha((root/'docs/governance/llm_lookup_assertion_classes.json').read_bytes())==AM['registry_sha256']
assert sha((old/'decomposition_rules.json').read_bytes())==AM['rules_sha256']
P=rows(inv/'assertions.jsonl'); U={r['inventory_id']:r for r in rows(inv/'universe.jsonl')}
A={r['atom_id']:r for r in rows(old/'atoms.jsonl')}
D=load(old/'decomposition_rules.json')
original_rules_hash=sha((old/'decomposition_rules.json').read_bytes())
classes=load(root/'docs/governance/llm_lookup_assertion_classes.json')['classes']
source_hashes={};source_text={};drift=[];missing=[];parse_errors=[]
# Never silently read a newer source into the old candidate snapshot.
for p,h in S['source_hashes'].items():
    path=root/p
    if not path.is_file():missing.append(p);continue
    b=path.read_bytes()
    if sha(b)!=h:drift.append(p);continue
    source_hashes[p]=h;source_text[p]=b.decode('utf-8-sig')
sys.path.insert(0,str(root/'src'))
from semantics.registry import parse_registry
# Pin imported parser dependencies as observed, separate from original inventory.
parser_sources={}
for p in ['src/semantics/registry.py','src/semantics/consumers.py','src/features/registry/__init__.py']:
    parser_sources[p]=sha((root/p).read_bytes())
C=parse_registry(source_text['configs/formulas/concept_contracts.yaml'])['concepts']
O=parse_registry(source_text['configs/formulas/market_ontology.yaml'])
B=json.loads(source_text['configs/formulas/feature_consumer_branches_v1.json'])
T=parse_registry(source_text['configs/formulas/terminal_reason_map.yaml'])['entries']
shards={p:parse_registry(t) for p,t in source_text.items() if p.startswith('configs/formulas/representation_registry/') and p.endswith('.yaml')}
# Review notes are authored against the original question language, not generated truth decisions.
units={
'authority':['current authority','declared status','scope'],
'meaning':['entailed meaning','qualifiers','absence','acceptance versus declaration'],
'evidence':['source-bound method','executed evidence','unproved residual'],
'concept:design':['accepted designs','acceptance decision','divergences'],
'concept:predicate':['executable predicate','full domain','claimed binding proof'],
'concept_input_edge:relationship':['source-target relation semantics','timing','parameterization'],
'declared_consumer_edge:equivalence':['claimed quantity','transformations','availability','domain and proof'],
'declared_consumer_edge:reachability':['current reachability','historical status','inactive status','unbound status'],
'design_policy_document_candidate:authority':['declared status alternatives','reconciled status','decision','supersession','conflicts'],
'design_policy_document_candidate:implementation':['requirement identity','per-requirement symbols','per-requirement semantic identities','per-requirement readers','per-requirement evidence','per-requirement implementation status'],
'design_policy_document_candidate:prose':['sentence membership','per-sentence atom membership','policy boundaries','term provenance'],
'ontology_identity:consumers':['designs','slots','actual consumers','inactive branches','per-edge interpretation and activation'],
'ontology_identity:equivalence':['current full domain','exact proof','claimed implementation binding'],
'ontology_identity:producer':['canonical implementation','parameters','availability'],
'recorded_divergence:disposition':['observed current behavior','intended rule','settled status','unresolved items'],
'recorded_divergence:scope':['dependent readers','affected assertions','closure evidence','per-reader dependency binding'],
'consumers':['actual readers','per-reader transformations','per-reader timing','per-reader configuration'],
'equivalence':['target concept identity','full domain','mapping admissibility','binding proof','debt or refusal','per-term provenance'],
'active_config_leaf:meaning':['accepted meaning','units','policy scope','acceptance decision'],
'active_config_leaf:consumers':['schemas','loaders','actual consumers','activation/ignored state','transformations','per-edge binding'],
'active_config_leaf:boundary':['permitted conclusions','forbidden conclusions','affected decisions','decision-specific policy binding'],
'source_module:discovery':['public responsibilities','accepted designs','generated surfaces','dynamic surfaces','design acceptance'],
'source_symbol:contract':['accepted meaning','accepted design','behavior contract','design acceptance'],
'source_symbol:dependencies':['inputs','callers','outputs','timing','configuration','edge-specific dependency binding'],
'strategy_source_candidate:activation':['registry identity','active/inactive status','inputs','execution boundary','account boundary'],
'strategy_source_candidate:composition':['selectors','directions','entry conditions','outcome claims','term-by-term grounding','composition binding'],
'terminal_reason:classification':['terminal authority','terminal class','unsupported conclusions'],
'terminal_reason:producer_coverage':['actual emitters','match precedence','all variants','emitter-to-variant binding'],
'vector_slot:composition':['comparisons','selectors','thresholds','composed claims','meaning verification','composition binding'],
'vector_slot:equivalence':['actual producer','registered formula','full domain','warmup','units','direction','timing','exact proof'],
'vector_slot:readers':['every train reader','every inference reader','every strategy reader','every legacy reader','per-reader interpretation','per-reader transformations'],
'authority_document:reconcile':['current authorities','boundaries','declared status claims','supersessions','source-verification gaps','conflicts'],
'scope_gap:complete':['source-bound member inventory','verification that resolves the named gap']
}
newfacets={
'conflict_set':('LA-AUTHORITY','complete_set'),
'requirement_binding_set':('LA-DESIGN','complete_set'),
'reader_interpretation_binding_set':('LA-RELATION','complete_set'),
'composition_binding_set':('LA-RELATION','complete_set'),
'emitter_variant_binding_set':('LA-COVERAGE','complete_set'),
'dependency_binding_set':('LA-RELATION','complete_set'),
'parameter_set':('LA-DOMAIN','complete_set'),
'term_provenance_set':('LA-EVIDENCE','complete_set'),
'policy_decision_binding_set':('LA-POLICY','complete_set'),
'composition_validation':('LA-EVIDENCE','component')
}
D2=copy.deepcopy(D);D2['schema']='lookup-decomposition-rules/v2';D2['version']=2
for f,(c,t) in newfacets.items():
    D2['facets'][f]=dict(class_id=c,predicate='has_'+f,object_type=t,condition='ALWAYS')
tuple_roles={
 'requirement_binding_set':['requirement_id','symbol_id','semantic_identity','reader_id','implementation_status','evidence_id','condition','scope'],
 'reader_interpretation_binding_set':['reader_id','reader_version','quantity_id','position_or_key','transform','units','timing','configuration','activation','scope'],
 'composition_binding_set':['operator','operand_ids','selector','threshold_quantity','result_claim','condition','domain','evidence_id'],
 'emitter_variant_binding_set':['emitter_symbol','branch','reason_pattern','match_mode','terminal_authority','condition','scope'],
 'dependency_binding_set':['edge_id','source_symbol','target_symbol','role','transform','timing','configuration','condition'],
 'policy_decision_binding_set':['policy_id','decision_id','allowed_or_forbidden_conclusion','condition','scope','authority_id'],
 'term_provenance_set':['sentence_id','atom_id','term_span','term_role','code_symbol_or_concept_or_external_id','provenance_tier','debt_id','remedy']
}
for f,roles in tuple_roles.items():
    D2['facets'][f]['member_roles']=roles
    D2['facets'][f]['unknown_role_policy']='UNKNOWN is retained; tuples must never be inferred by taking a cross-product of unrelated sets.'
collection_retyping=['sentence_inventory','prose_atom_inventory','dynamic_surface_inventory','scope_inventory']
for f in collection_retyping:D2['facets'][f]['object_type']='complete_set'
additions={
'meaning':['acceptance_decision'],
'active_config_leaf:meaning':['acceptance_decision'],
'source_module:discovery':['acceptance_decision'],
'source_symbol:contract':['acceptance_decision'],
'design_policy_document_candidate:authority':['conflict_set'],
'authority_document:reconcile':['conflict_set'],
'design_policy_document_candidate:implementation':['requirement_binding_set'],
'design_policy_document_candidate:prose':['term_provenance_set'],
'ontology_identity:consumers':['reader_interpretation_binding_set'],
'recorded_divergence:scope':['dependency_binding_set'],
'consumers':['reader_interpretation_binding_set'],
'active_config_leaf:consumers':['reader_interpretation_binding_set'],
'active_config_leaf:boundary':['policy_decision_binding_set'],
'source_symbol:dependencies':['dependency_binding_set'],
'strategy_source_candidate:composition':['composition_binding_set','term_provenance_set','composition_validation'],
'terminal_reason:producer_coverage':['emitter_variant_binding_set'],
'vector_slot:composition':['composition_binding_set','term_provenance_set','composition_validation'],
'vector_slot:readers':['reader_interpretation_binding_set']
}
consumer_additions=additions.pop('consumers')
for section in ['representations','deprecated','unmapped']:
    additions['representation_'+section+':consumers']=consumer_additions
for rule,fs in additions.items():
    for f in fs:
        if f not in D2['rules'][rule]:D2['rules'][rule].append(f)
for rule,fs in D2['rules'].items():
    if 'parameters' in fs and 'parameter_set' not in fs:fs.append('parameter_set')
    if 'equality' in fs:
        for f in ['domain_direction','warmup','term_provenance_set']:
            if f not in fs:fs.append(f)
D2['semantic_completeness']='TEMPLATE_REVIEWED_PARENT_AND_DOMAIN_SIGNOFF_PENDING'
D2['review_limits']='Same-agent review; not independent domain acceptance. Changed types and new facets do not certify original parent entailment.'
save('amended_rules.json',D2)
groups=collections.defaultdict(list)
for p in P:groups[p['kind']+':'+p['requirement']].append(p)
review=[];new_atoms={};parent_amendments=[]
def atom_id(subject,f):return 'lookup-atom:'+sha((subject+'|'+f).encode())[:24]
# Match the v1 generator identity exactly.
example=next(iter(A.values()))
assert atom_id(example['subject_id'],example['facet'])==example['atom_id']
for group,parents in sorted(groups.items()):
    p=parents[0];rule=group if group in D['rules'] else p['requirement']
    uk=group if group in units else (p['requirement'] if p['requirement'] in units else 'consumers' if p['requirement']=='consumers' else 'equivalence')
    assert uk in units,group
    fs0=D['rules'][rule];fs2=D2['rules'][rule]
    plus=[f for f in fs2 if f not in fs0];retyped=[f for f in fs0 if f in collection_retyping]
    review.append(dict(group=group,parent_count=len(parents),rule=rule,representative_parent_id=p['assertion_id'],
      representative_question=p['question'],reviewed_semantic_units=units[uk],added_facets=plus,retyped_facets=retyped,
      disposition='AMEND_REQUIRED' if plus or retyped else 'NO_TEMPLATE_OMISSION_IDENTIFIED',
      review_basis='Original full question text compared with each controlled facet; tuple relationships and lexical qualifiers reviewed.',
      reviewer='Codex current session; same agent, not independent signoff',
      parent_instance_completeness='PENDING',domain_completeness='PENDING'))
    for p in parents:
        aids=[]
        for f in plus:
            aid=atom_id(p['subject_id'],f);aids.append(aid)
            if aid in A:
                assert A[aid]['facet']==f
                # Existing shared subject/facet atom gains another parent obligation; retain in overlay.
            if aid not in new_atoms:
                spec=D2['facets'][f]
                new_atoms[aid]=dict(atom_id=aid,subject_id=p['subject_id'],facet=f,class_id=spec['class_id'],
                    predicate=spec['predicate'],object_slot=spec['object_type'],object_value=None,
                    source=p['source'],locator=p['locator'],condition=spec['condition'],
                    applicability='PENDING_INDEPENDENT_REVIEW',status='NOT_ASSESSED',evidence=[],parent_ids=[])
            new_atoms[aid]['parent_ids'].append(p['assertion_id'])
        if plus or retyped:parent_amendments.append(dict(parent_id=p['assertion_id'],group=group,
            added_atom_ids=aids,retyped_facets=retyped,question_sha256=sha(p['question'].encode()),
            completeness='TEMPLATE_REVIEWED_INSTANCE_SIGNOFF_PENDING'))
merged=copy.deepcopy(A)
for aid,r in new_atoms.items():
    if aid in merged:merged[aid]['parent_ids']=sorted(set(merged[aid]['parent_ids']+r['parent_ids']))
    else:merged[aid]=r
for a in merged.values():
    a['object_slot']=D2['facets'][a['facet']]['object_type']
    a['parent_ids']=sorted(set(a['parent_ids']))
save('template_review.json',dict(schema='lookup-template-review/v1',groups=review,
    independently_signed_off=False,all_parent_instances_reviewed=False,freeze_ready=False))
save_rows('amendments.jsonl',sorted(new_atoms.values(),key=lambda r:r['atom_id']))
save_rows('parent_amendments.jsonl',parent_amendments)
# AST occurrences are candidates. Definition matches never imply actual reader/caller identity.
trees={};definitions={};calls=collections.defaultdict(list);strings=collections.defaultdict(list)
def own_nodes(node):
    yield node
    for child in ast.iter_child_nodes(node):
        if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)):continue
        yield from own_nodes(child)
def tail(n):
    return n.id if isinstance(n,ast.Name) else n.attr if isinstance(n,ast.Attribute) else None
for p,t in sorted(source_text.items()):
    if not p.startswith('src/') or not p.endswith('.py'):continue
    try:tree=ast.parse(t,filename=p);trees[p]=tree
    except SyntaxError as e:parse_errors.append(dict(path=p,line=e.lineno,message=e.msg));continue
    for n in ast.walk(tree):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):definitions[p,n.lineno,type(n).__name__]=n
        if isinstance(n,ast.Call) and tail(n.func):
            calls[tail(n.func)].append((p,n))
        if isinstance(n,ast.Constant) and isinstance(n.value,str):strings[n.value].append((p,n))
# Indexed textual design mentions are candidates, never accepted-design bindings.
docmentions=collections.defaultdict(list)
path_pattern=re.compile(r'(?:src|configs)/[A-Za-z0-9_./-]+\.(?:py|json|yaml)')
id_pattern=re.compile(r'\b(?:FM|UNK|MKT-[A-Z]|TRS|DEX|GP)-?\d+(?:\.[A-Z_]+)?\b')
for p,t in sorted(source_text.items()):
    if not p.endswith('.md') or not p.startswith(('docs/implementation_plan/','docs/plans/','docs/governance/')):continue
    for i,line in enumerate(t.splitlines(),1):
        for token in set(path_pattern.findall(line)+id_pattern.findall(line)):
            docmentions[token].append((p,i))
subject_lookup={(u['kind'],u['key']):u['inventory_id'] for u in U.values()}
allsets=[];members={};member_obligations=[]
checks=['discovery','meaning','mapping','composition','freshness']
def pointer(v):return str(v).replace('~','~0').replace('/','~1')
def flat(v,loc):
    if isinstance(v,dict):
        for k,x in sorted(v.items()):yield from flat(x,loc+'/'+pointer(k))
    elif isinstance(v,list):
        for i,x in enumerate(v):yield from flat(x,loc+'/'+str(i))
    else:yield loc,v
def addmember(setrow,p,loc,label,method,observed=None,target=None,category='CANDIDATE'):
    assert p in source_hashes,(p,loc)
    key=[setrow['set_id'],p,loc,method]
    mid='lookup-member:'+jid(key)[:24]
    r=dict(member_id=mid,set_id=setrow['set_id'],subject_id=setrow['subject_id'],
        facet=setrow['facet'],source=p,locator=loc,source_sha256=source_hashes[p],
        label=label,method=method,category=category,
        observed_value_sha256=jid(observed),target_subject_id=target,
        semantic_membership='NOT_ASSESSED',evidence_scope='SOURCE_OBSERVATION_ONLY')
    if mid in members:assert members[mid]==r
    else:members[mid]=r
    setrow['member_ids'].append(mid)
    return mid
def decl(setrow,p,loc,label,value,target=None):
    return addmember(setrow,p,loc,label,'DECLARED_REGISTRY_FIELD',value,target,'DECLARED')
def occurrence(setrow,p,n,label,method):
    loc=type(n).__name__+'@'+str(n.lineno)+':'+str(n.col_offset)+'-'+str(getattr(n,'end_lineno',n.lineno))+':'+str(getattr(n,'end_col_offset',n.col_offset))
    addmember(setrow,p,loc,label,method,ast.dump(n,include_attributes=False))
def resolve_entry(u):
    p=u['source'];k=u['kind'];key=u['key']
    if p not in source_text:return None
    if k=='concept':return C[key]
    if k=='recorded_divergence':
        cid,_,i=key.partition('/divergences/');return C[cid]['divergences'][int(i)]
    if k.startswith('representation_'):
        section=k[len('representation_'):];return (shards[p].get(section) or {}).get(key.split(':',1)[1])
    if k=='ontology_identity':
        sec,name=key.split('.',1);return O[sec][name]
    if k=='vector_slot':
        loc=u['locator'].removesuffix('.lineage');sec,name=loc.split('.',1);return O[sec][name]
    if k=='terminal_reason':return T[int(key.split(':',1)[0])]
    if k=='declared_consumer_edge':return next(e for e in B['edges'] if e['branch_id']==key)
    return None
for a in sorted(merged.values(),key=lambda r:r['atom_id']):
    if a['object_slot']!='complete_set':continue
    u=U[a['subject_id']];f=a['facet'];p=u['source'];k=u['kind'];entry=resolve_entry(u)
    locbase=u['locator'].removesuffix('.lineage') if k=='vector_slot' else u['locator']
    sr=dict(set_id=a['atom_id'],subject_id=u['inventory_id'],facet=f,class_id=a['class_id'],
        parent_ids=a['parent_ids'],member_ids=[],enumeration_status='UNRESOLVED',
        declared_projection_complete=False,semantic_completeness='PENDING',
        independent_signoff=None,counts_as_closed=False,residuals=[],scope='')
    if p not in source_text:
        sr['enumeration_status']='SOURCE_DRIFT_OR_MISSING_BLOCKED'
        sr['residuals']=['Source does not match original inventory hash; reconcile snapshot before expanding.']
        sr['scope']='No current bytes mixed into original snapshot.'
        allsets.append(sr);continue
    if f=='parameter_set' and isinstance(entry,dict):
        param_field='parameterization' if 'parameterization' in entry else 'parameters'
        params=entry.get(param_field)
        if isinstance(params,dict):
            for name,value in sorted(params.items()):decl(sr,p,locbase+'/'+param_field+'/'+pointer(name),name,value)
            sr['declared_projection_complete']=True
            sr['scope']='Explicit parameterization/parameters keys of this pinned registry record only.'
    elif f=='divergence_set' and k=='concept':
        for i,v in enumerate(entry.get('divergences') or []):
            target=subject_lookup.get(('recorded_divergence',u['key']+'/divergences/'+str(i)))
            decl(sr,p,'concepts/'+u['key']+'/divergences/'+str(i),'divergence '+str(i),v,target)
        sr['declared_projection_complete']=True;sr['scope']='Declared divergences list only; unrecorded divergences remain outside this projection.'
    elif f=='registry_identity_set':
        if k.startswith('representation_') and isinstance(entry,dict) and entry.get('concept_id'):
            cid=entry['concept_id'];decl(sr,p,u['locator']+'/concept_id',cid,cid,subject_lookup.get(('concept',cid)))
            sr['declared_projection_complete']=True
        elif k=='vector_slot':
            fid=entry['id'];decl(sr,p,u['locator'].removesuffix('.lineage')+'/id',fid,fid)
            sr['declared_projection_complete']=True
        sr['scope']='Explicit declared identity binding only; missing/unmapped is not proof of semantic absence.'
    elif f=='qualifier_set' and isinstance(entry,dict):
        fields=['identity','parameterization','units','lifecycle'] if k=='concept' else ['encoding','parameterization','legacy_values','absence','divergence_ref'] if k.startswith('representation_') else ['lineage','normalization','unit','units','domain','parameters','availability','lookback','lifecycle']
        for field in fields:
            if field not in entry:continue
            for loc,value in flat(entry[field],locbase+'/'+field):
                decl(sr,p,loc,field+' '+loc,value)
        sr['scope']='Structured qualifier fields only. Free-text rule, note and definition qualifiers still require sentence atomization.'
    elif f in ['input_set','output_set','configuration_set','caller_set'] and k=='source_symbol':
        n=definitions.get((p,u['observed']['line'],u['observed']['node_type']))
        if n is not None:
            if f=='input_set':
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    arglist=n.args.posonlyargs+n.args.args+n.args.kwonlyargs
                    if n.args.vararg:arglist+=[n.args.vararg]
                    if n.args.kwarg:arglist+=[n.args.kwarg]
                    for arg in arglist:occurrence(sr,p,arg,arg.arg,'AST_SIGNATURE_PARAMETER')
                    sr['declared_projection_complete']=True
                else:
                    for base in n.bases:occurrence(sr,p,base,'class base','AST_CLASS_BASE')
            elif f=='output_set':
                for x in own_nodes(n):
                    if isinstance(x,(ast.Return,ast.Yield,ast.YieldFrom)):
                        occurrence(sr,p,x,type(x).__name__,'AST_EXPLICIT_OUTPUT')
                sr['declared_projection_complete']=True
            elif f=='configuration_set':
                for x in own_nodes(n):
                    if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Constant) and isinstance(x.slice.value,str):
                        occurrence(sr,p,x,'key '+x.slice.value,'AST_LITERAL_KEY_CANDIDATE')
                    elif isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr in ['get','pop','setdefault'] and x.args and isinstance(x.args[0],ast.Constant) and isinstance(x.args[0].value,str):
                        occurrence(sr,p,x,'key '+x.args[0].value,'AST_LITERAL_KEY_CANDIDATE')
            elif f=='caller_set':
                same_name=[x for (dp,_,_),x in definitions.items() if dp==p and x.name==n.name]
                if len(same_name)==1:
                    for cp,cn in calls.get(n.name,[]):
                        if cp==p and isinstance(cn.func,ast.Name):
                            occurrence(sr,cp,cn,n.name,'AST_SAME_FILE_UNIQUE_NAME_CALL_CANDIDATE')
        sr['scope']='Pinned src AST syntax only. Inputs exclude implicit globals/closures; outputs exclude implicit return and effects; key/call candidates can be homonyms.'
    elif f=='input_set' and k=='strategy_source_candidate':
        for n in ast.walk(trees.get(p,ast.Module(body=[],type_ignores=[]))):
            if isinstance(n,ast.arg):occurrence(sr,p,n,n.arg,'AST_SIGNATURE_PARAMETER_CANDIDATE')
        sr['scope']='All module signature parameters as candidates, not proven strategy inputs.'
    elif f=='consumer_set':
        token=None
        if k=='vector_slot':token=u['key']
        elif k.startswith('representation_') and u['observed']['producer']=='feature_pipeline':token=u['key'].split(':',1)[1]
        if token is not None:
            for cp,cn in strings.get(token,[]):occurrence(sr,cp,cn,token,'AST_STRING_HOMONYM_CANDIDATE')
        sr['scope']='Exact slot-string occurrences in pinned src only; homonyms/docstrings/inactive code remain candidates. Config leaf-name matches are excluded because their full path is unresolved.'
    elif f=='design_set':
        token=entry.get('id') if k=='ontology_identity' and isinstance(entry,dict) else u['key'] if k=='concept' else None if k=='source_symbol' else p
        for dp,line in docmentions.get(token,[]):
            addmember(sr,dp,'line:'+str(line),'mention of '+token,'TEXT_MENTION_CANDIDATE',dict(token=token,line=line))
        sr['scope']='Pinned candidate documents mentioning an ID/path. Mentions are not accepted-design or implementation bindings.'
    elif f=='reader_interpretation_binding_set' and k=='vector_slot':
        bp='configs/formulas/feature_consumer_branches_v1.json'
        for bi,branch in enumerate(B['edges']):
            positions=[i for i,name in enumerate(branch.get('vector_order') or []) if name==u['key']]
            if branch.get('surface_name')==u['key'] and not positions:positions=[None]
            for pos in positions:
                roles=dict.fromkeys(tuple_roles[f],'UNKNOWN')
                roles.update(reader_id=branch['branch_id'],quantity_id=u['key'],
                    position_or_key=pos if pos is not None else u['key'],scope='DECLARED_BRANCH_RECORD_ONLY')
                loc='edges/'+str(bi)+('/vector_order/'+str(pos) if pos is not None else '/surface_name')
                target=subject_lookup.get(('declared_consumer_edge',branch['branch_id']))
                mid=decl(sr,bp,loc,branch['branch_id']+' -> '+u['key'],roles,target)
                members[mid]['binding_roles']=roles
        sr['scope']='Explicit branch/slot declarations only. Reader interpretation, activation, timing and equivalence remain UNKNOWN.'
    elif f=='executed_evidence_set' and k=='declared_consumer_edge' and isinstance(entry,dict):
        # Not currently emitted by these templates; never relabel source references as executed tests.
        sr['scope']='No executed-run evidence inferred from branch source evidence.'
    elif f=='open_debt_set' and k=='recorded_divergence' and isinstance(entry,dict):
        for field in ['decide_in','decision']:
            if field in entry:decl(sr,p,u['locator']+'/'+field,field,entry[field])
        sr['scope']='Explicit pending-decision fields only. RECORDED/decided status does not establish debt closure.'
    elif f=='reason_variant_set' and k=='terminal_reason':
        decl(sr,p,u['locator']+'/reason',entry['reason'],dict(reason=entry['reason'],match=entry.get('match')))
        sr['scope']='Declared exact/prefix match pattern only, not enumeration of runtime reason strings.'
    elif f=='scope_inventory' and k=='scope_gap':
        # The pre-existing universe is a finite candidate projection for the named gap, not its solution.
        sr['scope']='Gap remains open; no surrogate membership fabricated from the gap label.'
    elif f in ['sentence_inventory','prose_atom_inventory','dynamic_surface_inventory','term_provenance_set']:
        sr['scope']='Requires sentence/atom spans, generated/runtime surface reconciliation or per-term provenance. No newline/token heuristic is called a semantic atom.'
    elif f.endswith('binding_set'):
        sr['scope']='Typed per-member tuple required; cross-product of separate sets is forbidden.'
    else:
        sr['scope']='No authority-specific complete resolver established for this facet/subject pair.'
    sr['member_ids']=sorted(set(sr['member_ids']))
    if sr['member_ids']:
        sr['enumeration_status']='DECLARED_PROJECTION_ENUMERATED' if sr['declared_projection_complete'] else 'CANDIDATE_MEMBERS_EXPANDED'
    elif sr['declared_projection_complete']:sr['enumeration_status']='EMPTY_DECLARED_PROJECTION'
    sr['residuals']=['Full semantic membership and negative-space completeness need independent review.',
        'Runtime/dynamic, free-text and historical-scope residuals must be reconciled before denominator freeze.']
    if sr['enumeration_status']=='UNRESOLVED':sr['residuals'].insert(0,'No concrete candidate member established; this is unknown, not an empty-set assertion.')
    allsets.append(sr)
for mid,m in sorted(members.items()):
    srclass=merged[m['set_id']]['class_id']
    member_obligations.append(dict(atom_id='lookup-member-atom:'+sha(mid.encode())[:24],
        collection_atom_id=m['set_id'],member_id=mid,subject_id=m['subject_id'],
        class_id=srclass,predicate='is_member_of_required_set',object_value=None,
        condition='WHEN_COLLECTION_IS_APPLICABLE',applicability='PENDING_INDEPENDENT_REVIEW',
        status='NOT_ASSESSED',checks=dict.fromkeys(checks,'NOT_ASSESSED'),
        observation_citation=dict(source=m['source'],locator=m['locator'],sha256=m['source_sha256']),
        evidence=[]))
save_rows('set_requirements.jsonl',allsets)
save_rows('members.jsonl',sorted(members.values(),key=lambda r:r['member_id']))
save_rows('member_obligations.jsonl',member_obligations)
# A second deterministic extraction is required to show completeness of the extractor's
# bounded projection; cached expected identities below protect serialization integrity only.
expected_sets={r['set_id']:set(r['member_ids']) for r in allsets}
expected_member_hashes={k:jid(v) for k,v in members.items()}
expected_review=jid(review)
def validate(ss,mm,oo,rv):
    assert jid(rv)==expected_review,'template review changed'
    assert {s['set_id'] for s in ss}==set(expected_sets),'collection dropped'
    assert len({s['set_id'] for s in ss})==len(ss)
    seen=[]
    for s in ss:
        assert set(s['member_ids'])==expected_sets[s['set_id']],'member dropped'
        assert s['counts_as_closed'] is False and s['semantic_completeness']=='PENDING','fabricated closure'
        assert s['independent_signoff'] is None,'fabricated reviewer'
        for mid in s['member_ids']:
            assert mid in mm and mm[mid]['set_id']==s['set_id'],'orphan or wrong collection'
            seen.append(mid)
    assert set(seen)==set(mm) and len(seen)==len(mm)
    for mid,m in mm.items():
        assert jid(m)==expected_member_hashes[mid],'changed observation'
        assert m['source_sha256']==source_hashes[m['source']],'stale source'
    assert len(oo)==len(mm) and {o['member_id'] for o in oo}==set(mm)
    assert len({o['atom_id'] for o in oo})==len(oo)
    for o in oo:
        m=mm[o['member_id']]
        assert o['collection_atom_id']==m['set_id'] and o['subject_id']==m['subject_id']
        assert o['class_id']==merged[m['set_id']]['class_id']
        assert o['status']=='NOT_ASSESSED' and o['object_value'] is None
        assert o['applicability']=='PENDING_INDEPENDENT_REVIEW'
        assert o['checks']==dict.fromkeys(checks,'NOT_ASSESSED')
        assert o['evidence']==[]
validate(allsets,members,member_obligations,review)
controls={}
# Copy only the row being mutated; the unmodified baseline objects are never mutated.
def reject(name,ss=None,mm=None,oo=None,rv=None):
    try:validate(allsets if ss is None else ss,members if mm is None else mm,member_obligations if oo is None else oo,review if rv is None else rv)
    except (AssertionError,KeyError):controls[name]='REJECTED'
    else:raise AssertionError('negative control accepted: '+name)
reject('dropped_collection',ss=allsets[1:])
idx=next(i for i,s in enumerate(allsets) if s['member_ids'])
mut=list(allsets);mut[idx]=copy.deepcopy(mut[idx]);mut[idx]['member_ids'].pop();reject('dropped_member',ss=mut)
mid=next(iter(members));mut=dict(members);mut[mid]=dict(mut[mid],source_sha256='0'*64);reject('stale_member_source',mm=mut)
mut=list(allsets);mut[0]=dict(mut[0],counts_as_closed=True);reject('fabricated_closure',ss=mut)
mut=list(allsets);mut[0]=dict(mut[0],independent_signoff='invented');reject('fabricated_independent_signoff',ss=mut)
mut=list(member_obligations);mut[0]=dict(mut[0],status='VERIFIED');reject('fabricated_member_truth',oo=mut)
mut=list(member_obligations);mut[0]=dict(mut[0],collection_atom_id='absent');reject('wrong_member_lineage',oo=mut)
mut=copy.deepcopy(review);mut[0]['representative_question']='stale';reject('changed_review_question',rv=mut)
# Validate all parent instances have exactly their v2 facets and preserve original questions.
pmap={p['assertion_id']:p for p in P};expected_links=0
by_parent=collections.defaultdict(set)
for a in merged.values():
    assert a['class_id'] in classes and a['status']=='NOT_ASSESSED' and a['object_value'] is None
    for pid in a['parent_ids']:assert pid in pmap;by_parent[pid].add(a['facet'])
for p in P:
    g=p['kind']+':'+p['requirement'];r=g if g in D2['rules'] else p['requirement']
    assert by_parent[p['assertion_id']]==set(D2['rules'][r]),p['assertion_id']
    expected_links+=len(D2['rules'][r])
changed_during_read=[p for p,h in source_hashes.items() if not (root/p).is_file() or sha((root/p).read_bytes())!=h]
outputnames=['amended_rules.json','template_review.json','amendments.jsonl','parent_amendments.jsonl','set_requirements.jsonl','members.jsonl','member_obligations.jsonl','README.md','review.md','generation.md']
inputs={}
for p in [inv/'snapshot.json',inv/'universe.jsonl',inv/'assertions.jsonl',old/'atoms.jsonl',old/'parent_coverage.jsonl',old/'decomposition_rules.json',root/'docs/governance/llm_lookup_assertion_classes.json']:
    inputs[p.relative_to(root).as_posix()]=sha(p.read_bytes())
manifest=dict(schema='lookup-set-expansion/v1',generated_at_utc=datetime.now(timezone.utc).isoformat(),
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    input_hashes=inputs,parser_source_hashes=parser_sources,source_hashes=source_hashes,
    snapshot='MATCHING_ORIGINAL_SOURCE_BYTES_ONLY; not atomic; drifted files excluded',
    source_drift=drift,missing_sources=missing,changed_during_read=changed_during_read,parse_errors=parse_errors,
    counts=dict(template_groups=len(review),amended_template_groups=sum(r['disposition']=='AMEND_REQUIRED' for r in review),
        parents=len(P),original_atoms=len(A),new_unique_atoms=len(set(new_atoms)-set(A)),
        overlay_rows=len(new_atoms),effective_requirement_atoms=len(merged),effective_parent_links=expected_links,
        set_requirements=len(allsets),expanded_sets=sum(bool(s['member_ids']) for s in allsets),
        concrete_member_observations=len(members),member_obligations=len(member_obligations)),
    collection_status_counts=dict(collections.Counter(s['enumeration_status'] for s in allsets)),
    member_method_counts=dict(collections.Counter(m['method'] for m in members.values())),
    facet_counts=dict(collections.Counter(s['facet'] for s in allsets)),
    negative_controls=controls,structural_validation='PASS',
    semantic_verification='NOT_ASSESSED',independent_signoff='PENDING',
    denominator_status='NOT_FROZEN',lookup_closure='UNMEASURED',
    counting_policy='Original and amended requirements form an overlay; member obligations add explicit candidates. Collection completeness obligations remain distinct. No combined count is a frozen or response-TRUTH denominator.',
    scope_gaps=AM['scope_gaps'],
    freeze_blockers=['Independent template and per-instance signoff','Semantic set membership and negative-space completeness',
        'Unresolved collection resolvers','Tuple relationship bindings','Per-term/sentence atomization',
        'Independent applicability and profile decisions','Original scope gaps','Drift/atomic snapshot reconciliation'],
    artifacts={n:dict(sha256=sha((out/n).read_bytes())) for n in outputnames})
save('manifest.json',manifest)
print(json.dumps(dict(counts=manifest['counts'],collection_status_counts=manifest['collection_status_counts'],
 member_method_counts=manifest['member_method_counts'],drift=drift,changed_during_read=changed_during_read,
 parse_errors=parse_errors,negative_controls=controls),indent=2))

```

## Separate read-only artifact audit

After extraction, execute the second Python block. This separately parses source fields,
checks every observation and independently enumerates each declared argument/output
projection. It is a separate implementation in the same session, not an independent reviewer.

```powershell
$recipe = Get-Content -Raw docs/analysis/llm_lookup_expansion_20261117/generation.md
$blocks = [regex]::Matches($recipe, '(?s)```python\r?\n(.*?)\r?\n```')
$blocks[1].Groups[1].Value | & .\venv\Scripts\python.exe -B -
```

```python
import ast, collections, hashlib, json, re
from pathlib import Path
import yaml
root=Path.cwd();out=root/'docs/analysis/llm_lookup_expansion_20261117'
inv=root/'docs/analysis/llm_lookup_inventory_20261117';old=root/'docs/analysis/llm_lookup_atoms_20261117'
def sha(b):return hashlib.sha256(b).hexdigest()
def jid(v):return sha(json.dumps(v,sort_keys=True,ensure_ascii=False).encode())
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
M=load(out/'manifest.json')
for p,h in M['input_hashes'].items():assert sha((root/p).read_bytes())==h,p
for p,h in M['parser_source_hashes'].items():assert sha((root/p).read_bytes())==h,p
for p,h in M['source_hashes'].items():assert sha((root/p).read_bytes())==h,p
for n,v in M['artifacts'].items():assert sha((out/n).read_bytes())==v['sha256'],n
P={r['assertion_id']:r for r in rows(inv/'assertions.jsonl')}
U={r['inventory_id']:r for r in rows(inv/'universe.jsonl')}
A={r['atom_id']:r for r in rows(old/'atoms.jsonl')}
D=load(out/'amended_rules.json');V=load(out/'template_review.json')['groups']
for r in rows(out/'amendments.jsonl'):
    if r['atom_id'] in A:A[r['atom_id']]['parent_ids']=sorted(set(A[r['atom_id']]['parent_ids']+r['parent_ids']))
    else:A[r['atom_id']]=r
parentfacets=collections.defaultdict(set)
for a in A.values():
    assert a['status']=='NOT_ASSESSED' and a['object_value'] is None
    assert a['condition']==D['facets'][a['facet']]['condition']
    for pid in a['parent_ids']:
        assert P[pid]['subject_id']==a['subject_id'];parentfacets[pid].add(a['facet'])
for pid,p in P.items():
    g=p['kind']+':'+p['requirement'];rule=g if g in D['rules'] else p['requirement']
    assert parentfacets[pid]==set(D['rules'][rule])
assert {r['group'] for r in V}=={p['kind']+':'+p['requirement'] for p in P.values()}
for r in V:assert r['representative_question']==P[r['representative_parent_id']]['question']
for r in rows(out/'parent_amendments.jsonl'):
    assert sha(P[r['parent_id']]['question'].encode())==r['question_sha256']
    assert all(r['parent_id'] in A[aid]['parent_ids'] for aid in r['added_atom_ids'])
SS={r['set_id']:r for r in rows(out/'set_requirements.jsonl')}
MM={r['member_id']:r for r in rows(out/'members.jsonl')}
OO=rows(out/'member_obligations.jsonl')
expectedsets={aid for aid,a in A.items() if D['facets'][a['facet']]['object_type']=='complete_set'}
assert set(SS)==expectedsets
used=[]
for sid,s in SS.items():
    assert s['counts_as_closed'] is False and s['semantic_completeness']=='PENDING'
    assert s['independent_signoff'] is None
    assert set(s['parent_ids'])==set(A[sid]['parent_ids'])
    for mid in s['member_ids']:assert MM[mid]['set_id']==sid;used.append(mid)
assert len(used)==len(MM) and set(used)==set(MM)
assert len(OO)==len(MM) and {o['member_id'] for o in OO}==set(MM)
for o in OO:
    m=MM[o['member_id']]
    assert o['collection_atom_id']==m['set_id'] and o['subject_id']==m['subject_id']
    assert o['status']=='NOT_ASSESSED' and o['object_value'] is None and o['evidence']==[]
    assert set(o['checks'].values())=={'NOT_ASSESSED'}
    assert o['applicability']=='PENDING_INDEPENDENT_REVIEW'
# An independent YAML parser refuses duplicates and resolves every declared field observation.
class Unique(yaml.CSafeLoader):pass
def unique(loader,node,deep=False):
    result={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        assert key not in result,'duplicate YAML key'
        result[key]=loader.construct_object(v,deep=deep)
    return result
Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,unique)
parsed={}
def document(p):
    if p not in parsed:
        t=(root/p).read_text(encoding='utf-8-sig')
        parsed[p]=json.loads(t) if p.endswith('.json') else yaml.load(t,Loader=Unique)
    return parsed[p]
def pathvalue(obj,path):
    for token in path.split('/'):
        token=token.replace('~1','/').replace('~0','~')
        obj=obj[int(token)] if isinstance(obj,list) else obj[token]
    return obj
def entry(u):
    doc=document(u['source']);kind=u['kind'];key=u['key']
    if kind=='concept':return doc['concepts'][key]
    if kind=='recorded_divergence':
        cid,_,i=key.partition('/divergences/');return doc['concepts'][cid]['divergences'][int(i)]
    if kind.startswith('representation_'):return doc[kind[len('representation_'):]][key.split(':',1)[1]]
    if kind in ['ontology_identity','vector_slot']:
        base=u['locator'].removesuffix('.lineage');sec,name=base.split('.',1);return doc[sec][name]
    if kind=='terminal_reason':return doc['entries'][int(key.split(':',1)[0])]
    raise AssertionError(kind)
byfile=collections.defaultdict(list)
for mid,m in MM.items():
    assert mid=='lookup-member:'+jid([m['set_id'],m['source'],m['locator'],m['method']])[:24]
    assert m['source_sha256']==M['source_hashes'][m['source']]
    assert m['semantic_membership']=='NOT_ASSESSED'
    u=U[m['subject_id']]
    assert not (u['kind']=='active_config_leaf' and m['method']=='AST_STRING_HOMONYM_CANDIDATE')
    assert not (u['kind']=='source_symbol' and m['method']=='TEXT_MENTION_CANDIDATE')
    assert m['method']!='AST_TERMINAL_NAME_CALL_CANDIDATE'
    if m['method'].startswith('AST_'):byfile[m['source']].append(m);continue
    if m['method']=='TEXT_MENTION_CANDIDATE':
        lineno=int(m['locator'].split(':')[1]);line=(root/m['source']).read_text(encoding='utf-8-sig').splitlines()[lineno-1]
        token=m['label'].removeprefix('mention of ')
        assert token in line
        assert m['observed_value_sha256']==jid(dict(token=token,line=lineno))
    elif m['method']=='DECLARED_REGISTRY_FIELD':
        if 'binding_roles' in m:
            bp=document(m['source']);parts=m['locator'].split('/');b=bp['edges'][int(parts[1])]
            roles=m['binding_roles'];assert roles['reader_id']==b['branch_id']
            expected=b['vector_order'][int(parts[3])] if parts[2]=='vector_order' else b['surface_name']
            assert expected==u['key']==roles['quantity_id']
            assert set(roles)==set(D['facets'][m['facet']]['member_roles'])
            assert m['observed_value_sha256']==jid(roles)
        elif m['locator'].startswith('concepts/'):
            assert m['observed_value_sha256']==jid(pathvalue(document(m['source']),m['locator']))
        else:
            base=u['locator'].removesuffix('.lineage') if u['kind']=='vector_slot' else u['locator']
            assert m['locator'].startswith(base+'/'),m['locator']
            value=pathvalue(entry(u),m['locator'][len(base)+1:])
            if u['kind']=='terminal_reason' and m['facet']=='reason_variant_set':
                value=dict(reason=value,match=entry(u).get('match'))
            assert m['observed_value_sha256']==jid(value),(m['source'],m['locator'])
    else:raise AssertionError(m['method'])
# Stream per source file rather than retaining all ASTs. Exact syntax is checked, not semantics.
ast_observations=0
def location(n):
    return type(n).__name__+'@'+str(n.lineno)+':'+str(n.col_offset)+'-'+str(getattr(n,'end_lineno',n.lineno))+':'+str(getattr(n,'end_col_offset',n.col_offset))
def owned(node):
    stack=list(ast.iter_child_nodes(node))
    while stack:
        n=stack.pop()
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)):continue
        yield n;stack.extend(ast.iter_child_nodes(n))
for p,ms in byfile.items():
    tree=ast.parse((root/p).read_text(encoding='utf-8-sig'))
    nodes={location(n):n for n in ast.walk(tree) if hasattr(n,'lineno')}
    defs={n.lineno:n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
    for m in ms:
        n=nodes[m['locator']]
        assert m['observed_value_sha256']==jid(ast.dump(n,include_attributes=False))
        if m['method']=='AST_SAME_FILE_UNIQUE_NAME_CALL_CANDIDATE':
            u=U[m['subject_id']]
            assert u['source']==p and isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
            assert sum(d.name==n.func.id for d in defs.values())==1
        ast_observations+=1
    # Check the extractor did not omit members of each declared argument/output projection.
    for s in SS.values():
        if not s['declared_projection_complete']:continue
        u=U[s['subject_id']]
        if u['source']!=p or u['kind']!='source_symbol':continue
        n=defs[u['observed']['line']]
        if s['facet']=='input_set':
            args=[]
            for field in ast.iter_fields(n.args):
                if field[0] in ['posonlyargs','args','kwonlyargs']:args.extend(field[1])
                elif field[0] in ['vararg','kwarg'] and field[1] is not None:args.append(field[1])
            expected={location(arg) for arg in args}
        elif s['facet']=='output_set':
            expected={location(x) for x in owned(n) if isinstance(x,(ast.Return,ast.Yield,ast.YieldFrom))}
        else:continue
        assert expected=={MM[mid]['locator'] for mid in s['member_ids']},(p,s['facet'])
for s in SS.values():
    if not s['declared_projection_complete']:continue
    u=U[s['subject_id']]
    if u['kind']=='source_symbol':continue
    e=entry(u);f=s['facet']
    if f=='parameter_set':
        field='parameterization' if 'parameterization' in e else 'parameters'
        expected=len(e[field])
    elif f=='divergence_set':expected=len(e.get('divergences') or [])
    elif f=='registry_identity_set':expected=1
    else:raise AssertionError(f)
    assert len(s['member_ids'])==expected,(u['key'],f)
assert M['counts']['concrete_member_observations']==len(MM)
assert M['counts']['set_requirements']==len(SS)
assert M['counts']['effective_requirement_atoms']==len(A)
assert M['counts']['parents']==len(P)
assert M['denominator_status']=='NOT_FROZEN' and M['lookup_closure']=='UNMEASURED'
print(json.dumps(dict(result='PASS',reviewed_template_groups=len(V),parents=len(P),
 effective_requirement_atoms=len(A),set_requirements=len(SS),members=len(MM),
 ast_observations_checked=ast_observations,declared_projection_membership='ALL_ENUMERATED_PROJECTIONS_MATCH',
 source_observation_checks='ALL_MEMBERS_CHECKED',semantic_verification='NOT_ASSESSED'),indent=2))

```
