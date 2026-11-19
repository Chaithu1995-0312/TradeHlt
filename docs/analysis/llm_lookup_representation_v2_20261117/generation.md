# Retained snapshot and representation conformance recipe

This documentation audit writes only this versioned package. Sealed archive bytes are
created exclusively and never overwritten. Replays use the existing archive; source
resolution has no live-worktree fallback. A new capture uses a new package/version.

```powershell
$recipe = Get-Content -Raw docs/analysis/llm_lookup_representation_v2_20261117/generation.md
$block = [regex]::Match($recipe, '(?s)```python\r?\n(.*?)\r?\n```').Groups[1].Value
$block | & .\venv\Scripts\python.exe -B -
```

```python
import ast,collections,copy,hashlib,io,json,platform,subprocess,sys,zipfile
from pathlib import Path
from datetime import datetime,timezone
import yaml,jsonschema
from importlib.metadata import version
root=Path.cwd();out=root/'docs/analysis/llm_lookup_representation_v2_20261117'
old=root/'docs/analysis/llm_lookup_universes_20261117'
inv=root/'docs/analysis/llm_lookup_inventory_20261117'
exp=root/'docs/analysis/llm_lookup_expansion_20261117'
out.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,default=str).encode('utf-8')
def jid(v):return sha(canon(v))
active_path=out/'active_snapshot.json'
active=json.loads(active_path.read_text(encoding='utf-8')) if active_path.is_file() else None
bootstrap_seal_path=out/(active['snapshot_manifest'] if active else 'snapshot_manifest.json')
if active is not None:assert sha(bootstrap_seal_path.read_bytes())==active['snapshot_manifest_sha256']
bootstrap_seal=json.loads(bootstrap_seal_path.read_text(encoding='utf-8')) if bootstrap_seal_path.is_file() else None
if active is not None:
    assert active['snapshot_id']==bootstrap_seal['snapshot_id']
    assert active['archive']==bootstrap_seal['archive'] and active['archive_sha256']==bootstrap_seal['archive_sha256']
bootstrap_archive=None
if bootstrap_seal is not None:
    bootstrap_bytes=(out/bootstrap_seal['archive']).read_bytes()
    assert sha(bootstrap_bytes)==bootstrap_seal['archive_sha256']
    bootstrap_archive=zipfile.ZipFile(io.BytesIO(bootstrap_bytes),'r')
    bootstrap_entries={e['path']:e for e in bootstrap_seal['entries']}
def input_bytes(p):
    rel=p.resolve().relative_to(root.resolve()).as_posix()
    if bootstrap_archive is not None:
        if rel in bootstrap_entries:
            b=bootstrap_archive.read(rel);assert sha(b)==bootstrap_entries[rel]['sha256'];return b
        assert p.resolve().is_relative_to(out.resolve()),'No live fallback for missing retained input: '+rel
    return p.read_bytes()
def load(p):return json.loads(input_bytes(p).decode('utf-8-sig'))
def save(n,v):
    (out/n).write_bytes(json.dumps(v,sort_keys=True,ensure_ascii=False,default=str,indent=2).encode()+b'\n')
def save_rows(n,rs):
    with (out/n).open('w',encoding='utf-8',newline='\n') as f:
        for r in rs:f.write(json.dumps(r,sort_keys=True,ensure_ascii=False,default=str)+'\n')
def rows(p):
    with p.open(encoding='utf-8') as f:
        for l in f:yield json.loads(l)
prior_review=load(old/'review_decisions.json')
assert sha(input_bytes(old/'review_decisions.json'))=='41d4458d56e19d64a15b6cd5b2474d773defe273e083ce1d8ec068ed1c6204e9'
deferred={d['family']:d for d in prior_review['family_decisions'] if d['finite_carrier_decision']=='DEFER'}
predicates=load(exp/'amended_rules.json')['facets']
TIERS=['CODE_AST','CONCEPT_REGISTRY','FORMULA_REGISTRY','STRATEGY_REGISTRY','EXTERNAL_REGISTRY','USER_DECLARATION','MODEL_PRIOR_DEBT','UNRESOLVED']
ROLES=['SLOT_NAME','CONCEPT_ID','STRATEGY_ID','FORMULA_ID','CONFIG_PATH','CODE_SYMBOL','OPERATOR','QUANTIFIER','TEMPORAL_SELECTOR','DIRECTION','UNIT','POLICY_LABEL','DOMAIN_TERM','OTHER']
REMEDIES=['EXTRACT_FUNCTION','REGISTER_CONCEPT','REGISTER_EXTERNAL_TERM','RESOLVE_READER','SPLIT_ATOM','REVIEW_BOUNDARY','RECONCILE_SOURCE','DEFINE_PREDICATE']
HASH={'type':'string','pattern':'^[0-9a-f]{64}$'}
def obj(props,required=None):
    return {'type':'object','properties':props,'required':list(props) if required is None else required,'additionalProperties':False}
def arr(item,minimum=0):return {'type':'array','items':item,'minItems':minimum}
def enum(xs):return {'enum':xs}
def ident(prefix):return {'type':'string','pattern':'^'+prefix+'-[0-9a-f]{24}$'}
def ref(name):return {'$ref':'#/$defs/'+name}
# Address values are decoded only from the retained source. No arbitrary future strings are admitted.
base={'snapshot_id':HASH,'path':{'type':'string','minLength':1},'file_sha256':HASH}
AST=obj(dict(base,kind={'const':'AST'},address={'type':'integer','minimum':0},node_type={'type':'string','minLength':1}))
FIELD=obj(dict(base,kind={'const':'FIELD'},address={'type':'string','pattern':'^(|/.*)$'}))
SPAN=obj(dict(base,kind={'const':'SPAN'},start={'type':'integer','minimum':0},end={'type':'integer','minimum':1}))
REG=obj({'kind':{'const':'REGISTRY'},'registry_kind':enum(['CONCEPT','FORMULA','STRATEGY','EXTERNAL']),
 'registry_id':{'type':'string','minLength':1},'entry':ref('FIELD')})
LOG=obj({'kind':{'const':'LOGICAL'},'record_kind':enum(['sentence','atom','reader','policy','document_requirement','debt']),
 'id':{'type':'string','pattern':'^(LKS|LKA|LKR|LKP|LKREQ|LKD)-[0-9a-f]{24}$'}})
REF={'oneOf':[ref('AST'),ref('FIELD'),ref('SPAN'),ref('REGISTRY'),ref('LOGICAL')]}
DECODED=obj({'ref':ref('FIELD'),'value_type':enum(['str','int','float','bool','NoneType','dict','list','date']),
 'value_sha256':HASH})
UNRES=obj({'state':{'const':'UNRESOLVED'},'debt_id':ident('LKD')})
VALUE={'oneOf':[ref('AST'),ref('SPAN'),ref('decoded'),ref('REGISTRY'),ref('unresolved')]}
SET=arr(ref('REF'))
PATH=arr(obj({'site':ref('AST'),'mode':enum(['ONCE','LOOP_SITE'])}))
OCC=obj({'occurrence':ref('AST'),'value':ref('REF')})
def record(kind,prefix,props):
    return obj(dict({'kind':{'const':kind},'id':ident(prefix),'semantic_status':{'const':'UNASSESSED'}},**props))
region=arr(ref('SPAN'),1)
schemas={}
schemas['sentence']=record('sentence','LKS',{'regions':region,'sentence_mode':enum(['EXPLICIT','IMPLICIT']),
 'unit_kind':enum(['PARAGRAPH','HEADING','LIST','TABLE','CODE','HTML','MIXED']),
 'boundary_state':enum(['CANDIDATE','REVIEWED']),'boundary_receipt_id':{'type':['string','null']},
 'origin_key':{'type':'object'},'debt_ids':arr(ident('LKD'))})
schemas['atom']=record('atom','LKA',{'sentence_id':ident('LKS'),'regions':region,
 'subject':ref('REF'),'predicate_id':enum(sorted(predicates)),'object':ref('REF'),
 'polarity':enum(['POSITIVE','NEGATIVE']),'qualifier_atom_ids':arr(ident('LKA')),
 'implicit':{'type':'boolean'},'debt_ids':arr(ident('LKD')),'origin_key':{'type':'object'}})
schemas['debt']=record('debt','LKD',{'sentence_id':ident('LKS'),'atom_id':ident('LKA'),
 'term':ref('SPAN'),'remedy_action':enum(REMEDIES),'remedy_targets':SET,
 'state':enum(['OPEN','PAYMENT_REQUESTED','PAID']),'receipt_id':{'type':['string','null']},
 'origin_key':{'type':'object'}})
schemas['reader']=record('reader','LKR',{'origin':ref('AST'),'selectors':SET,'configuration':SET,
 'origin_key':{'type':'object'},'version_sha256':HASH})
schemas['policy']=record('policy','LKP',{'anchor_atom_id':ident('LKA'),'authority':SET,'origin_key':{'type':'object'}})
schemas['document_requirement']=record('document_requirement','LKREQ',{'sentence_id':ident('LKS'),
 'primary_atom_id':ident('LKA'),'modality':enum(['MUST','MUST_NOT','SHOULD','SHOULD_NOT','MAY']),
 'assessment_obligation_ids':arr({'type':'string','pattern':'^lookup-atom:[0-9a-f]{24}$'}),
 'acceptance':{'const':'NOT_ASSESSED'},'origin_key':{'type':'object'}})
schemas['composition_binding']=record('composition_binding','LKBC',{'operator_site':ref('AST'),
 'operand_ids':arr(ref('operand'),0),'expansion_debt_ids':arr(ident('LKD')),'evidence':SET})
schemas['dependency_binding']=record('dependency_binding','LKBD',{'source':ref('AST'),'target':ref('AST'),
 'roles':SET,'transforms':PATH,'timing':SET,'configuration':SET,'conditions':SET,'evidence':SET})
schemas['emitter_binding']=record('emitter_binding','LKBE',{'variant_representation':{'const':'STATIC_EMITTER_TO_PATTERN_CLASS'},
 'emitter_site':ref('AST'),'branch':ref('AST'),'pattern_entry':ref('FIELD'),
 'match_mode':ref('decoded'),'terminal_authority':ref('decoded'),'pattern_class_id':{'type':'string','minLength':1},'evidence':SET})
schemas['policy_binding']=record('policy_binding','LKBP',{'policy_id':ident('LKP'),'decision_site':ref('AST'),
 'conclusion_atom_id':ident('LKA'),'disposition':enum(['PERMIT','FORBID']),'conditions':SET,'scope':SET,'authority':SET})
schemas['reader_binding']=record('reader_binding','LKBR',{'reader_id':ident('LKR'),'reader_version_sha256':HASH,
 'quantity':{'oneOf':[ref('REGISTRY'),ref('unresolved')]},'position_or_key':ref('value'),
 'units':arr(ref('value')),'timing':arr(ref('value')),'configuration':SET,'activation':arr(ref('value'))})
schemas['requirement_binding']=record('requirement_binding','LKBQ',{'requirement_id':ident('LKREQ'),
 'symbols':arr(ref('AST')),'identities':arr(ref('REGISTRY')),'reader_ids':arr(ident('LKR')),
 'implementation_state':{'const':'NOT_ASSESSED'},'conditions':SET,'evidence':SET})
schemas['term_provenance']=record('term_provenance','LKPT',{'sentence_id':ident('LKS'),'atom_id':ident('LKA'),
 'regions':region,'implicit':{'type':'boolean'},'term_role':enum(ROLES),'tier':enum(TIERS),
 'target':{'oneOf':[ref('REF'),{'type':'null'}]},'debt_ids':arr(ident('LKD')),
 'version':{'type':'integer','minimum':1},'origin_key':{'type':'object'}})
for logical in ['sentence','atom','debt','reader','policy','document_requirement','term_provenance']:
    schemas[logical]['properties']['identity_receipt_id']={'type':['string','null']}
    schemas[logical]['required'].append('identity_receipt_id')
defs={'AST':AST,'FIELD':FIELD,'SPAN':SPAN,'REGISTRY':REG,'LOGICAL':LOG,'REF':REF,
 'decoded':DECODED,'unresolved':UNRES,'value':VALUE,'operand':OCC}
defs.update(schemas)
schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:lookup-assessment:representation:v2.1',
 '$defs':defs,'oneOf':[ref(k) for k in schemas]}
jsonschema.Draft202012Validator.check_schema(schema)
save('representation_schema.json',schema)
external={'schema':'lookup-external-vocabulary/v1','namespace':'EXT-LKP-[A-Z0-9_]+',
 'entry_requirements':['id','term','definition','source_authorities','status','independent_acceptance_receipt'],
 'allowed_statuses':['PROPOSED','ACCEPTED'],'entries':{},
 'policy':'Empty registry is an open external-meaning obligation. No external binding can be asserted accepted until a checked accepted entry exists.'}
save('external_vocab_registry.json',external)
names={'composition_binding_set':'composition_binding','dependency_binding_set':'dependency_binding',
 'emitter_variant_binding_set':'emitter_binding','policy_decision_binding_set':'policy_binding',
 'prose_atom_inventory':'atom','reader_interpretation_binding_set':'reader_binding',
 'requirement_binding_set':'requirement_binding','sentence_inventory':'sentence','term_provenance_set':'term_provenance'}
decisions={'schema':'lookup-representation-decisions/v2','profile_revision':'2.1','scope':'Schema resolution only; independent review pending',
 'families':{f:{'record_kind':k,'schema_ref':'representation_schema.json#/$defs/'+k,
 'prior_decision_sha256':deferred[f]['decision_sha256'],'prior_gap':deferred[f]['smallest_missing_representation_decision'],
 'design_status':'RESOLVED_SPECIFICATION_PENDING_INDEPENDENT_REVIEW'} for f,k in names.items()},
 'tiers':TIERS,'term_roles':ROLES,'remedies':REMEDIES,
 'limits':'Records are finite source-bound candidates, not semantic truth. No existing corpus atom is certified by conformance.'}
save('representation_decisions.json',decisions)
# Keep all metadata needed to replay the old obligation/frontier without relying on its live files.
history=set(prior_review['reviewed_artifact_hashes'])
for folder,manifest in [(old,load(old/'manifest.json')),(exp,load(exp/'manifest.json'))]:
    for n in manifest['artifacts']:history.add((folder/n).relative_to(root).as_posix())
history.add('docs/analysis/llm_lookup_inventory_20261117/assertions.jsonl')
history.add('docs/analysis/llm_lookup_universes_20261117/review_decisions.json')
prior_sources=load(old/'source_manifest.json')['source_files']
static_paths=[(out/n).relative_to(root).as_posix() for n in ['representation_schema.json','representation_decisions.json',
 'representation_contract.md','external_vocab_registry.json','conformance_source.md']]
def catalog():
    listed=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','--',
      'src','tests','scripts','docs/governance','configs/formulas','configs/research/measurement_contracts'],text=True).splitlines())
    extra={p for p in listed if Path(p).suffix.lower() in {'.py','.md','.json','.jsonl','.yaml','.yml'}
       and 'CH-lookup-representation-v2-20261117' not in p and '.env' not in Path(p).parts}
    ps={f['path'] for f in prior_sources}|history|set(static_paths)|extra
    ap='configs/production/ACTIVE_VERSION';ps.add(ap)
    active=(root/ap).read_text(encoding='utf-8').strip();ps.add('configs/production/'+active+'.json')
    assert all(not any(part.startswith('.env') for part in Path(p).parts) for p in ps)
    return sorted(ps)
grammar={n:{'fields':list(c._fields),'attributes':list(c._attributes)}
 for n,c in vars(ast).items() if isinstance(c,type) and issubclass(c,ast.AST)}
profile={'python':sys.version,'implementation':sys.implementation.name,'executable_sha256':sha(Path(sys.executable).read_bytes()),
 'ast_module_sha256':sha(Path(ast.__file__).read_bytes()),'ast_grammar_sha256':jid(grammar),
 'pyyaml':yaml.__version__,'jsonschema':version('jsonschema'),'unicode_offsets':'UTF-8-sig decode; preserve CR/LF; codepoint offsets',
 'json_hash':'json.dumps(sort_keys=True,ensure_ascii=False,default=str); no newline','ast_address':'ast.walk ordinal under this profile'}
snapshot_path=out/(active['archive'] if active else 'source_snapshot.zip')
seal_path=bootstrap_seal_path
if seal_path.is_file():
    seal=load(seal_path)
    assert sha(snapshot_path.read_bytes())==seal['archive_sha256'],'Sealed archive changed'
    assert seal['parser_profile']==profile,'Parser profile changed: use a new snapshot package'
else:
    attempts=[]
    for attempt in range(1,4):
        paths=catalog();head0=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
        buf=io.BytesIO();entries=[];missing=[]
        with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in paths:
                file=root/p
                if not file.is_file():missing.append(p);continue
                assert file.resolve().is_relative_to(root.resolve()),p
                b=file.read_bytes()
                meta=zipfile.ZipInfo(p,date_time=(1980,1,1,0,0,0));meta.compress_type=zipfile.ZIP_DEFLATED;meta.external_attr=0o100444<<16
                z.writestr(meta,b)
                entries.append({'path':p,'sha256':sha(b),'bytes':len(b),'role':'REPRESENTATION' if p in static_paths else 'HISTORY' if p in history else 'CORPUS'})
            virtual=canon(profile)+b'\n';meta=zipfile.ZipInfo('__toolchain__/profile.json',date_time=(1980,1,1,0,0,0))
            meta.compress_type=zipfile.ZIP_DEFLATED;z.writestr(meta,virtual)
            entries.append({'path':'__toolchain__/profile.json','sha256':sha(virtual),'bytes':len(virtual),'role':'TOOLCHAIN'})
        live_changed=[e['path'] for e in entries if e['role']!='TOOLCHAIN' and
          (not (root/e['path']).is_file() or sha((root/e['path']).read_bytes())!=e['sha256'])]
        head1=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
        stable=not live_changed and paths==catalog() and head0==head1
        attempts.append({'attempt':attempt,'stable_double_collect':stable,'changed_paths':live_changed,'head_before':head0,'head_after':head1})
        if stable:break
    assert stable,'Capture changed during all attempts; do not claim reconciled snapshot'
    entries=sorted(entries,key=lambda r:r['path'])
    sid=jid([{'path':e['path'],'sha256':e['sha256'],'bytes':e['bytes']} for e in entries])
    raw=buf.getvalue()
    assert not snapshot_path.exists(),'Never overwrite a sealed or orphan archive; use a new package'
    with snapshot_path.open('xb') as f:f.write(raw)
    seal={'schema':'lookup-retained-source-snapshot/v2','snapshot_id':sid,'archive':'source_snapshot.zip',
     'archive_sha256':sha(raw),'entries':entries,'missing_prior_paths':missing,'parser_profile':profile,
     'capture_attempts':attempts,'capture_kind':'DECLARED_COMPOSITE_TREE_DOUBLE_COLLECT_STABLE',
     'os_atomic_capture_claimed':False,'captured_at_utc':datetime.now(timezone.utc).isoformat(),
     'immutability':'Content-addressed identity; verify archive/entry hashes on every replay. Existing bytes never overwritten.',
     'source_epoch_policy':'New source epoch; old source evidence is not transferred by structural reconciliation.'}
    save('snapshot_manifest.json',seal)
def verify_seal_identity(candidate):
    entries=candidate['entries']
    assert entries==sorted(entries,key=lambda e:e['path'])
    assert len(entries)==len({e['path'] for e in entries})
    assert candidate['snapshot_id']==jid([{'path':e['path'],'sha256':e['sha256'],'bytes':e['bytes']} for e in entries])
verify_seal_identity(seal)
print(json.dumps({'stage':'SNAPSHOT_SEALED','snapshot_id':seal['snapshot_id'],'files':len(seal['entries']),
 'uncompressed_bytes':sum(e['bytes'] for e in seal['entries']),'archive_bytes':snapshot_path.stat().st_size},indent=2),flush=True)
# Every lookup below uses retained bytes. Live source drift no longer changes source addresses.
assert sha(snapshot_path.read_bytes())==seal['archive_sha256']
Z=zipfile.ZipFile(snapshot_path,'r');EM={e['path']:e for e in seal['entries']}
assert len(EM)==len(seal['entries']) and len(Z.namelist())==len(set(Z.namelist())) and set(Z.namelist())==set(EM)
assert all(not Path(p).is_absolute() and not p.startswith('/') and '..' not in Path(p).parts and '\\' not in p for p in EM)
def read(p):
    b=Z.read(p);assert len(b)==EM[p]['bytes'] and sha(b)==EM[p]['sha256'],p;return b
def text(p):return read(p).decode('utf-8-sig')
class Unique(yaml.CSafeLoader):pass
def mapping(loader,node,deep=False):
    d={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        if key in d:raise ValueError('duplicate YAML key')
        d[key]=loader.construct_object(v,deep=deep)
    return d
Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
def pairs(ps):
    d={}
    for k,v in ps:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
DOCUMENT_CACHE={}
def document(p):
    if p not in DOCUMENT_CACHE:
        assert Path(p).suffix.lower() in ['.json','.yaml','.yml'],'FIELD requires a structured source'
        t=text(p);value=json.loads(t,object_pairs_hook=pairs) if p.endswith('.json') else yaml.load(t,Loader=Unique)
        def acyclic(v,active,done):
            if not isinstance(v,(dict,list)):return
            key=id(v);assert key not in active,'Cyclic structured fields require source-span debt'
            if key in done:return
            children=v.values() if isinstance(v,dict) else v
            for child in children:acyclic(child,active|{key},done)
            done.add(key)
        acyclic(value,set(),set());DOCUMENT_CACHE[p]=value
    return DOCUMENT_CACHE[p]
assert schema==document((out/'representation_schema.json').relative_to(root).as_posix()),'Sealed schema differs; create a new profile version'
assert sorted(predicates)==sorted(document('docs/analysis/llm_lookup_expansion_20261117/amended_rules.json')['facets'])
def frozen_rows(p):
    assert sha(read(p))==EM[p]['sha256']
    with Z.open(p) as raw:
        for l in io.TextIOWrapper(raw,encoding='utf-8-sig'):yield json.loads(l)
# Verify every retained blob, not merely the archive checksum.
for p in EM:read(p)
trees={};counts={};declarations={};parse_errors=[]
class DeclVisitor(ast.NodeVisitor):
    def __init__(self,p):self.p=p;self.stack=[];self.count=collections.Counter()
    def decl(self,n):
        q='.'.join(self.stack+[n.name]);self.count[q]+=1
        key=self.p+'::'+q+('' if self.count[q]==1 else '#declaration'+str(self.count[q]))
        declarations[key]={'line':n.lineno,'node_type':type(n).__name__,'qualname':q}
        self.stack.append(n.name);self.generic_visit(n);self.stack.pop()
    visit_ClassDef=decl;visit_FunctionDef=decl;visit_AsyncFunctionDef=decl
for p in EM:
    if not p.endswith('.py'):continue
    try:
        tree=ast.parse(text(p),filename=p);counts[p]=dict(collections.Counter(type(n).__name__ for n in ast.walk(tree)))
        DeclVisitor(p).visit(tree)
    except SyntaxError as e:parse_errors.append({'path':p,'line':e.lineno,'error':e.msg})
assert not parse_errors,parse_errors
oldfiles={f['path']:f for f in json.loads(text('docs/analysis/llm_lookup_universes_20261117/source_manifest.json'))['source_files']}
diff=[{'path':p,'previous_sha256':f['sha256'],'snapshot_sha256':EM.get(p,{}).get('sha256'),
 'prior_bytes_retained':any(e['sha256']==f['sha256'] for e in EM.values()),
 'disposition':'SAME_BYTES' if EM.get(p,{}).get('sha256')==f['sha256'] else 'NEW_SOURCE_EPOCH_OLD_PROOFS_NOT_TRANSFERRED'}
 for p,f in oldfiles.items() if EM.get(p,{}).get('sha256')!=f['sha256']]
save('snapshot_reconciliation.json',{'schema':'lookup-snapshot-reconciliation/v2','snapshot_id':seal['snapshot_id'],
 'prior_packet_snapshot':'Historical content hashes without a retained archive','changed_prior_files':diff,
 'new_paths':sorted(set(EM)-set(oldfiles)),'missing_paths':seal['missing_prior_paths'],
 'old_verified_evidence_transferred':False,'denominator_status':'NOT_FROZEN'})
U=list(frozen_rows('docs/analysis/llm_lookup_inventory_20261117/universe.jsonl'))
C=document('configs/formulas/concept_contracts.yaml')['concepts'];O=document('configs/formulas/market_ontology.yaml')
B=document('configs/formulas/feature_consumer_branches_v1.json')['edges'];T=document('configs/formulas/terminal_reason_map.yaml')['entries']
reconciled=[]
for u in U:
    p=u['source'];k=u['kind'];value=None;newloc=u['locator'];state='PRESENT_STRUCTURAL_ONLY'
    try:
        if p not in EM:state='MISSING_SOURCE'
        elif k=='source_symbol':
            value=declarations[u['key']];newloc=value['qualname']+'@'+str(value['line'])
        elif k=='concept':value=C[u['key']]
        elif k=='recorded_divergence':
            cid,_,i=u['key'].partition('/divergences/');value=C[cid]['divergences'][int(i)]
        elif k=='concept_input_edge':
            target,source=u['key'].split('<-',1);assert source in C[target]['inputs'];value={'source':source,'target':target}
        elif k.startswith('representation_'):
            sec=k[len('representation_'):];value=document(p)[sec][u['key'].split(':',1)[1]]
        elif k=='ontology_identity':
            sec,name=u['key'].split('.',1);value=O[sec][name];assert value['id']==u['observed']['id']
        elif k=='vector_slot':
            sec,name=u['locator'].removesuffix('.lineage').split('.',1);value=O[sec][name]['lineage']
            assert value['vector_key']==u['key']
        elif k=='terminal_reason':value=T[int(u['key'].split(':',1)[0])];assert value['reason']==u['observed']['reason']
        elif k=='declared_consumer_edge':value=next(e for e in B if e['branch_id']==u['key'])
        elif k=='active_config_leaf':
            value=document(p)
            for token in u['locator'].split('/')[1:]:
                token=token.replace('~1','/').replace('~0','~');value=value[int(token)] if isinstance(value,list) else value[token]
        elif k=='scope_gap':state='INVENTORY_CONTEXT_ONLY'
        else:value={'path':p}
    except (KeyError,IndexError,AssertionError,StopIteration):state='UNRESOLVED_STRUCTURAL_BINDING'
    reconciled.append({'subject_id':u['inventory_id'],'subject_kind':k,'key':u['key'],
      'original_context_sha256':jid(u),'original_locator':u['locator'],'snapshot_id':seal['snapshot_id'],
      'source':p,'source_sha256':EM.get(p,{}).get('sha256'),'new_locator':newloc,
      'resolution':state,'observed_record_sha256':jid(value),'semantic_equivalence':'NOT_ASSESSED'})
save_rows('subject_reconciliation.jsonl',reconciled)
subj={r['subject_id']:r for r in reconciled}
SS=list(frozen_rows('docs/analysis/llm_lookup_expansion_20261117/set_requirements.jsonl'))
bindings=[{'set_id':s['set_id'],'subject_id':s['subject_id'],'family':s['facet'],'snapshot_id':seal['snapshot_id'],
 'reconciliation_sha256':jid(subj[s['subject_id']]),'resolution':subj[s['subject_id']]['resolution'],
 'applicability':'REQUIRED','semantic_membership':'NOT_ASSESSED','semantic_completeness':'PENDING','counts_as_closed':False} for s in SS]
assert len({b['set_id'] for b in bindings})==len(SS)
save_rows('collection_bindings_v2.jsonl',bindings)
indexes={'schema':'lookup-snapshot-indexes/v2','snapshot_id':seal['snapshot_id'],'python_files':len(counts),
 'ast_type_counts':dict(sum((collections.Counter(c) for c in counts.values()),collections.Counter())),
 'per_file_ast_counts':counts,'declared_source_symbols':len(declarations),
 'subjects':len(reconciled),'subject_resolution_counts':dict(collections.Counter(r['resolution'] for r in reconciled)),
 'collections':len(bindings),'semantic_membership':'NOT_ASSESSED'}
save('snapshot_indexes.json',indexes)
# Closed finite carriers include canonical multi-region and source-bound compound values.
N=sum(sum(c.values()) for c in counts.values());L=sum(len(text(p)) for p in EM if p.endswith('.md'))
domains={'schema':'lookup-finite-representations/v2','snapshot_id':seal['snapshot_id'],'ast_occurrences':N,
 'registered_source_subjects':len(U),'collections':len(SS),'registered_predicates':len(predicates),
 'markdown_codepoints':L,'multi_region_upper_bound':'For each file of L codepoints: (1+L*(L+1)/2)^L',
 'compound_set_bound':'No more than the finite admitted reference-domain cardinality; canonical duplicates rejected',
 'operand_arity_bound':'Exact retained operator syntactic child count; expansion sites remain debt',
 'logical_id_bound':'Only source-key-minted records admitted to checked finite registries; arbitrary IDs rejected',
 'claim_key_factors':['source regions','registered predicate','source subject/object mentions','closed polarity','source scope'],
 'runtime_strings':'Not enumerated; retained matcher output quotient has at most terminal_entries+1 classes',
 'reason_pattern_classes':len(T)+1,'cardinalities_are_not_truth_denominators':True}
save('domains_v2.json',domains)
uc=json.loads(text('docs/analysis/llm_lookup_universes_20261117/universe_contracts.json'))
current_families=[]
for historical in uc['families']:
    family=historical['family']
    current_families.append({'family':family,'class_id':historical['class_id'],
      'total_collections':historical['total_collections'],'snapshot_id':seal['snapshot_id'],
      'source_epoch':'RETAINED_V2','semantic_completeness_decision':'PENDING',
      'membership_criterion':historical['membership_criterion'],
      'representation_schema_ref':'representation_schema.json#/$defs/'+names[family] if family in names else 'SINGLE_SOURCE_ANCHOR; resolve under retained snapshot profile',
      'representation_contract':'representation_contract.md','finite_domain_authority':'domains_v2.json',
      'legacy_v1_definition':historical,'legacy_numbers_are_current':False})
uc['schema']='lookup-universe-contracts/v2';uc['families']=current_families
save('universe_contracts_v2.json',uc)

# Typed resolution and conformance. These functions have no live-source fallback.
DOC={};NODES={}
def doc(p):
    if p not in DOC:DOC[p]=document(p)
    return DOC[p]
def nodes(p):
    if p not in NODES:NODES[p]=list(ast.walk(ast.parse(text(p),filename=p)))
    return NODES[p]
def getptr(v,pointer):
    assert pointer=='' or pointer.startswith('/')
    for encoded in pointer.split('/')[1:]:
        part=encoded.replace('~1','/').replace('~0','~')
        assert encoded==part.replace('~','~0').replace('/','~1'),'Noncanonical pointer escaping'
        if isinstance(v,list):
            assert part==str(int(part)) and 0<=int(part)<len(v),'Noncanonical array pointer'
            v=v[int(part)]
        else:
            assert isinstance(v,dict) and part in v
            v=v[part]
    return v
def source_ref(p,kind,**address):
    return dict(snapshot_id=seal['snapshot_id'],path=p,file_sha256=EM[p]['sha256'],kind=kind,**address)
def ar(p,n):
    return source_ref(p,'AST',address=next(i for i,x in enumerate(nodes(p)) if x is n),node_type=type(n).__name__)
def field(p,pointer):return source_ref(p,'FIELD',address=pointer)
def span(p,a,b):return source_ref(p,'SPAN',start=a,end=b)
def origin_ref(r):
    if isinstance(r,dict):return {k:origin_ref(v) for k,v in r.items() if k!='snapshot_id'}
    if isinstance(r,list):return [origin_ref(v) for v in r]
    return r
def resolve(r):
    assert r['snapshot_id']==seal['snapshot_id']
    p=r['path'];assert r['file_sha256']==EM[p]['sha256']
    if r['kind']=='AST':
        assert type(r['address']) is int and 0<=r['address']<len(nodes(p))
        n=nodes(p)[r['address']];assert type(n).__name__==r['node_type'];return n
    if r['kind']=='FIELD':return getptr(doc(p),r['address'])
    if r['kind']=='SPAN':
        s=text(p);assert type(r['start']) is int and type(r['end']) is int
        assert 0<=r['start']<r['end']<=len(s);return s[r['start']:r['end']]
    raise AssertionError(r['kind'])
def decode(r):
    value=resolve(r['ref'])
    assert type(value).__name__==r['value_type'] and jid(value)==r['value_sha256']
    return value
def decoded(r):
    v=resolve(r);return {'ref':r,'value_type':type(v).__name__,'value_sha256':jid(v)}
def registry(r):
    v=resolve(r['entry']);p=r['entry']['path'];key=r['registry_id'];kind=r['registry_kind']
    if kind=='CONCEPT':
        assert p=='configs/formulas/concept_contracts.yaml'
        assert r['entry']['address']=='/concepts/'+key
        assert v['status']=='ACCEPTED','PROPOSED meaning cannot support accepted target'
    elif kind=='FORMULA':
        assert p=='configs/formulas/market_ontology.yaml' and v['id']==key
    elif kind=='EXTERNAL':
        assert p.endswith('/external_vocab_registry.json')
        assert r['entry']['address']=='/entries/'+key and v['status']=='ACCEPTED'
        assert v['independent_acceptance_receipt'] in verified_receipts
    elif kind=='STRATEGY':
        assert p.startswith('configs/strategies/') and v['strategy_id']==key
    else:raise AssertionError(kind)
    return v
def operand_nodes(n):
    if isinstance(n,ast.BinOp):return [n.left,n.right]
    if isinstance(n,ast.UnaryOp):return [n.operand]
    if isinstance(n,ast.BoolOp):return n.values
    if isinstance(n,ast.Compare):return [n.left]+n.comparators
    if isinstance(n,ast.IfExp):return [n.test,n.body,n.orelse]
    if isinstance(n,(ast.Tuple,ast.List,ast.Set)):return n.elts
    if isinstance(n,ast.Call):
        return sorted(n.args+[k.value for k in n.keywords],key=lambda x:(x.lineno,x.col_offset))
    raise AssertionError('Unsupported operator representation')
PREFIX={'sentence':'LKS','atom':'LKA','debt':'LKD','reader':'LKR','policy':'LKP',
 'document_requirement':'LKREQ','composition_binding':'LKBC','dependency_binding':'LKBD',
 'emitter_binding':'LKBE','policy_binding':'LKBP','reader_binding':'LKBR','requirement_binding':'LKBQ','term_provenance':'LKPT'}
def mint(kind,key):return PREFIX[kind]+'-'+jid(key)[:24]
def reader_key(r):
    n=resolve(r['origin']);p=r['origin']['path']
    assert isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Call))
    if isinstance(n,ast.Call):return {'kind':'reader_factory_initial','path':p,'source_sha256':EM[p]['sha256'],'call_address':r['origin']['address']}
    ks=[key for key,d in declarations.items() if key.startswith(p+'::') and d['line']==n.lineno and d['node_type']==type(n).__name__]
    assert len(ks)==1
    return {'kind':'reader_declaration','logical_qualified_name':ks[0],'node_type':type(n).__name__}
def reader_version(r):
    return jid({'snapshot_id':seal['snapshot_id'],'origin':r['origin'],'selectors':r['selectors'],'configuration':r['configuration']})
def expected_origin(r):
    k=r['kind']
    if k=='sentence':return {'kind':k,'regions':origin_ref(r['regions']),'unit_kind':r['unit_kind'],'sentence_mode':r['sentence_mode']}
    if k=='atom':return {'kind':k,'sentence_id':r['sentence_id'],'regions':origin_ref(r['regions']),
        'subject_mention':origin_ref(r['subject']),'predicate_id':r['predicate_id'],'object_mention':origin_ref(r['object']),'polarity':r['polarity']}
    if k=='debt':return {'kind':k,'sentence_id':r['sentence_id'],'atom_id':r['atom_id'],'term':origin_ref(r['term'])}
    if k=='reader':return reader_key(r)
    if k=='policy':return {'kind':k,'anchor_atom_id':r['anchor_atom_id'],'authority':origin_ref(r['authority'])}
    if k=='document_requirement':return {'kind':k,'sentence_id':r['sentence_id'],'primary_atom_id':r['primary_atom_id'],'modality':r['modality']}
    if k=='term_provenance':return {'kind':k,'sentence_id':r['sentence_id'],'atom_id':r['atom_id'],'regions':origin_ref(r['regions']),'term_role':r['term_role']}
    raise AssertionError(k)
def make(k,**kw):
    r={'kind':k,'semantic_status':'UNASSESSED',**kw}
    if 'origin_key' in schemas[k]['properties']:
        r['identity_receipt_id']=None;r['origin_key']=expected_origin(r);r['id']=mint(k,r['origin_key'])
    else:r['id']=mint(k,{a:b for a,b in r.items() if a!='id'})
    return r
fixture=(out/'conformance_source.md').relative_to(root).as_posix()
s=text(fixture);start=s.index('Direction of the last break.');end=start+len('Direction of the last break.')
whole=span(fixture,start,end);dr=span(fixture,start,start+len('Direction'));ls=s.index('last',start);last=span(fixture,ls,ls+4)
sentence=make('sentence',regions=[whole],sentence_mode='EXPLICIT',unit_kind='PARAGRAPH',
 boundary_state='CANDIDATE',boundary_receipt_id=None,debt_ids=[])
atom=make('atom',sentence_id=sentence['id'],regions=[whole],subject=dr,predicate_id='direction_rule',
 object=last,polarity='POSITIVE',qualifier_atom_ids=[],implicit=False,debt_ids=[])
d1=make('debt',sentence_id=sentence['id'],atom_id=atom['id'],term=dr,remedy_action='EXTRACT_FUNCTION',
 remedy_targets=[dr],state='OPEN',receipt_id=None)
d2=make('debt',sentence_id=sentence['id'],atom_id=atom['id'],term=last,remedy_action='EXTRACT_FUNCTION',
 remedy_targets=[last],state='OPEN',receipt_id=None)
p='src/features/candle_math.py';ns=nodes(p)
fn=next(n for n in ns if isinstance(n,ast.FunctionDef))
op=next(n for n in ns if isinstance(n,ast.BinOp))
reader=make('reader',origin=ar(p,fn),selectors=[],configuration=[],version_sha256='0'*64)
reader['version_sha256']=reader_version(reader)
policy=make('policy',anchor_atom_id=atom['id'],authority=[whole])
assessment_ids=set()
for pp in ['docs/analysis/llm_lookup_atoms_20261117/atoms.jsonl','docs/analysis/llm_lookup_expansion_20261117/amendments.jsonl']:
    for r in frozen_rows(pp):assessment_ids.add(r['atom_id'])
req=make('document_requirement',sentence_id=sentence['id'],primary_atom_id=atom['id'],modality='MUST',
 assessment_obligation_ids=[sorted(assessment_ids)[0]],acceptance='NOT_ASSESSED')
composition=make('composition_binding',operator_site=ar(p,op),
 operand_ids=[{'occurrence':ar(p,n),'value':ar(p,n)} for n in operand_nodes(op)],expansion_debt_ids=[],evidence=[whole])
dependency=make('dependency_binding',source=ar(p,fn),target=ar(p,fn),roles=[whole],
 transforms=[{'site':ar(p,op),'mode':'ONCE'}],timing=[],configuration=[],conditions=[],evidence=[whole])
rp='src/config_layer/crt_engine_v2.py';call=next(n for n in nodes(rp) if isinstance(n,ast.Call))
branch=next(n for n in nodes(rp) if isinstance(n,ast.If))
tp='configs/formulas/terminal_reason_map.yaml';pe=field(tp,'/entries/0')
emitter=make('emitter_binding',variant_representation='STATIC_EMITTER_TO_PATTERN_CLASS',emitter_site=ar(rp,call),
 branch=ar(rp,branch),pattern_entry=pe,match_mode=decoded(field(tp,'/entries/0/match')),
 terminal_authority=decoded(field(tp,'/entries/0/authority')),pattern_class_id='REASON-CLASS-0',evidence=[whole])
policybind=make('policy_binding',policy_id=policy['id'],decision_site=ar(rp,branch),
 conclusion_atom_id=atom['id'],disposition='PERMIT',conditions=[ar(rp,branch)],scope=[whole],authority=[whole])
cid=next(cid for cid,c in sorted(C.items()) if c['status']=='ACCEPTED')
quantity={'kind':'REGISTRY','registry_kind':'CONCEPT','registry_id':cid,
 'entry':field('configs/formulas/concept_contracts.yaml','/concepts/'+cid)}
readerbind=make('reader_binding',reader_id=reader['id'],reader_version_sha256=reader['version_sha256'],
 quantity=quantity,position_or_key=decoded(field(tp,'/entries/0/reason')),units=[],
 timing=[whole],configuration=[],activation=[ar(rp,branch)])
reqbind=make('requirement_binding',requirement_id=req['id'],symbols=[ar(p,fn)],identities=[quantity],
 reader_ids=[reader['id']],implementation_state='NOT_ASSESSED',conditions=[],evidence=[whole])
term1=make('term_provenance',sentence_id=sentence['id'],atom_id=atom['id'],regions=[dr],implicit=False,
 term_role='DIRECTION',tier='MODEL_PRIOR_DEBT',target=None,debt_ids=[d1['id']],version=1)
term2=copy.deepcopy(term1);term2['tier']='UNRESOLVED';term2['version']=2
term_last1=make('term_provenance',sentence_id=sentence['id'],atom_id=atom['id'],regions=[last],implicit=False,
 term_role='TEMPORAL_SELECTOR',tier='MODEL_PRIOR_DEBT',target=None,debt_ids=[d2['id']],version=1)
term_last2=copy.deepcopy(term_last1);term_last2['tier']='UNRESOLVED';term_last2['version']=2
atom['debt_ids']=sorted([d1['id'],d2['id']])
records=[sentence,atom,d1,d2,reader,policy,req,composition,dependency,emitter,policybind,readerbind,reqbind,term1,term2,term_last1,term_last2]
verified_receipts={} # No executable proof receipt is invented or admitted by this profile.
V=jsonschema.Draft202012Validator(schema)
endpoint_types=(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Call)
def validate_records(rs):
    registry_ids=collections.defaultdict(list)
    for r in rs:
        V.validate(r);registry_ids[(r['kind'],r['id'])].append(r)
    def logical(k,i):
        xs=registry_ids[(k,i)];assert xs,'Unregistered logical identity';return xs[-1]
    def checkref(r):
        if r['kind'] in ['AST','FIELD','SPAN']:return resolve(r)
        if r['kind']=='REGISTRY':return registry(r)
        if r['kind']=='LOGICAL':return logical(r['record_kind'],r['id'])
        raise AssertionError(r['kind'])
    def walk(v):
        if isinstance(v,dict):
            if v.get('kind') in ['AST','FIELD','SPAN','REGISTRY','LOGICAL']:checkref(v);return
            if set(v)=={'ref','value_type','value_sha256'}:decode(v);return
            if v.get('state')=='UNRESOLVED':logical('debt',v['debt_id']);return
            for key,x in v.items():
                if key!='origin_key':walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    def canonical_set(values):
        assert len(values)==len({jid(x) for x in values}),'Duplicate set member'
        assert values==sorted(values,key=jid),'Set representation must use canonical order'
    def source_set(values):
        canonical_set(values)
        # Unique valid members inject into the finite source/registry domain; no arbitrary size cap.
        for v in values:checkref(v)
    def within(regions,parent_regions):
        for region in regions:
            cursor=region['start']
            for parent in sorted(parent_regions,key=lambda p:p['start']):
                if parent['path']!=region['path'] or parent['end']<=cursor:continue
                if parent['start']>cursor:break
                cursor=max(cursor,parent['end'])
                if cursor>=region['end']:break
            assert cursor>=region['end'],'Region escapes declared owner context'
    def owned_reader_debt(binding,slot,debt_id):
        debt=logical('debt',debt_id)
        owner={'kind':'LOGICAL','record_kind':'reader','id':binding['reader_id']}
        slot_ref=field((out/'representation_schema.json').relative_to(root).as_posix(),'/$defs/reader_binding/properties/'+slot)
        assert owner in debt['remedy_targets'] and slot_ref in debt['remedy_targets'],'Debt lacks exact reader and slot ownership'
    for r in rs:
        walk(r)
        k=r['kind']
        if 'origin_key' in r:
            if r['identity_receipt_id'] is None:assert r['origin_key']==expected_origin(r)
            else:assert r['identity_receipt_id'] in verified_receipts and verified_receipts[r['identity_receipt_id']]['type']=='IDENTITY_CONTINUATION'
            assert r['id']==mint(k,r['origin_key'])
        else:assert r['id']==mint(k,{a:b for a,b in r.items() if a!='id'})
        for fieldname in ['evidence','configuration','conditions','scope','authority','selectors','roles','remedy_targets','symbols','identities']:
            if fieldname in r:source_set(r[fieldname])
        for fieldname in ['debt_ids','qualifier_atom_ids','reader_ids','assessment_obligation_ids','expansion_debt_ids']:
            if fieldname in r:
                assert r[fieldname]==sorted(set(r[fieldname])),'Logical-ID sets must be canonical and unique'
        if 'regions' in r:
            regs=r['regions'];paths={v['path'] for v in regs};assert len(paths)==1
            assert regs==sorted(regs,key=lambda v:v['start'])
            assert all(a['end']<=b['start'] for a,b in zip(regs,regs[1:]))
            assert len(regs)<=len(text(regs[0]['path']))
        if k=='sentence':
            assert not r['debt_ids'] or all(logical('debt',i) for i in r['debt_ids'])
            for i in r['debt_ids']:assert logical('debt',i)['sentence_id']==r['id'],'Sentence cites another sentence debt'
            if r['sentence_mode']=='IMPLICIT':assert r['debt_ids']
            if r['boundary_state']=='REVIEWED':assert r['boundary_receipt_id'] in verified_receipts
            else:assert r['boundary_receipt_id'] is None
        elif k=='atom':
            sr=logical('sentence',r['sentence_id'])
            assert all(v['path']==sr['regions'][0]['path'] for v in r['regions'])
            within(r['regions'],sr['regions'])
            for mention in [r['subject'],r['object']]:
                if mention['kind']=='SPAN':within([mention],r['regions'])
            assert not r['implicit'] or r['debt_ids']
            for i in r['debt_ids']:
                debt=logical('debt',i)
                assert debt['atom_id']==r['id'] and debt['sentence_id']==r['sentence_id'],'Atom cites another claim debt'
            for q in r['qualifier_atom_ids']:assert logical('atom',q)['sentence_id']==r['sentence_id']
        elif k=='debt':
            sr=logical('sentence',r['sentence_id']);owner=logical('atom',r['atom_id'])
            assert owner['sentence_id']==r['sentence_id']
            within([r['term']],owner['regions']);within([r['term']],sr['regions'])
            if r['state']=='PAID':
                assert r['receipt_id'] in verified_receipts and verified_receipts[r['receipt_id']]['type']=='VERIFIED_PHI_EQUIVALENCE'
            else:assert r['receipt_id'] is None
        elif k=='reader':
            assert isinstance(resolve(r['origin']),endpoint_types)
            assert r['version_sha256']==reader_version(r)
        elif k=='policy':logical('atom',r['anchor_atom_id'])
        elif k=='document_requirement':
            logical('sentence',r['sentence_id']);assert logical('atom',r['primary_atom_id'])['sentence_id']==r['sentence_id']
            assert all(i in assessment_ids for i in r['assessment_obligation_ids'])
        elif k=='composition_binding':
            node=resolve(r['operator_site']);wanted=operand_nodes(node)
            assert len(r['operand_ids'])==len(wanted)
            for item,n in zip(r['operand_ids'],wanted):
                assert resolve(item['occurrence']) is n,'Operand order/occurrence mismatch'
            expanded_nodes=([n for n in node.args if isinstance(n,ast.Starred)]+[q.value for q in node.keywords if q.arg is None]) if isinstance(node,ast.Call) else []
            expanded_refs=[ar(r['operator_site']['path'],n) for n in expanded_nodes]
            assert bool(expanded_refs)==bool(r['expansion_debt_ids'])
            covered=set()
            for i in r['expansion_debt_ids']:
                debt=logical('debt',i)
                assert r['operator_site'] in debt['remedy_targets'],'Expansion debt lacks operator ownership'
                matched=[ref for ref in expanded_refs if ref in debt['remedy_targets']]
                assert matched,'Expansion debt lacks expanded occurrence ownership'
                covered.update(jid(ref) for ref in matched)
            assert covered=={jid(ref) for ref in expanded_refs},'Expansion occurrences lack exact debt coverage'
        elif k=='dependency_binding':
            assert isinstance(resolve(r['source']),endpoint_types) and isinstance(resolve(r['target']),endpoint_types)
            source_set(r['timing'])
            path=r['transforms'];assert len(path)==len({jid(x['site']) for x in path}) and len(path)<=N
            for step in path:
                n=resolve(step['site'])
                if step['mode']=='LOOP_SITE':assert isinstance(n,(ast.For,ast.AsyncFor,ast.While))
                else:assert isinstance(n,ast.expr)
        elif k=='emitter_binding':
            assert isinstance(resolve(r['emitter_site']),ast.Call)
            assert isinstance(resolve(r['branch']),(ast.If,ast.IfExp,ast.Match,ast.For,ast.While))
            assert r['pattern_entry']['path']==tp
            m=re.fullmatch('/entries/([0-9]+)',r['pattern_entry']['address']);assert m
            i=int(m[1]);entry=resolve(r['pattern_entry'])
            assert r['match_mode']['ref']==field(tp,'/entries/'+str(i)+'/match')
            assert r['terminal_authority']['ref']==field(tp,'/entries/'+str(i)+'/authority')
            assert decode(r['match_mode'])==entry['match'] and entry['match'] in ['exact','prefix']
            assert decode(r['terminal_authority'])==entry['authority']
            assert r['pattern_class_id']=='REASON-CLASS-'+str(i)
        elif k=='policy_binding':
            logical('policy',r['policy_id']);logical('atom',r['conclusion_atom_id'])
            assert isinstance(resolve(r['decision_site']),(ast.If,ast.IfExp,ast.Match,ast.For,ast.While))
        elif k=='reader_binding':
            rr=logical('reader',r['reader_id']);assert r['reader_version_sha256']==rr['version_sha256']
            for slot in ['quantity','position_or_key','units','timing','activation']:
                values=r[slot] if slot in ['units','timing','activation'] else [r[slot]]
                if slot in ['units','timing','activation']:canonical_set(values)
                for x in values:
                    if x.get('state')=='UNRESOLVED':owned_reader_debt(r,slot,x['debt_id'])
                    elif 'ref' in x:decode(x)
                    else:checkref(x)
        elif k=='requirement_binding':
            logical('document_requirement',r['requirement_id'])
            assert all(isinstance(resolve(x),endpoint_types) for x in r['symbols'])
            for i in r['reader_ids']:logical('reader',i)
        elif k=='term_provenance':
            sr=logical('sentence',r['sentence_id']);owner=logical('atom',r['atom_id'])
            assert owner['sentence_id']==r['sentence_id']
            within(r['regions'],owner['regions']);within(r['regions'],sr['regions'])
            debt_regions=[]
            for i in r['debt_ids']:
                debt=logical('debt',i)
                assert debt['atom_id']==r['atom_id'] and debt['sentence_id']==r['sentence_id'],'Provenance cites another claim debt'
                within([debt['term']],r['regions'])
                debt_regions.append(debt['term'])
            if r['implicit'] or r['tier'] in ['MODEL_PRIOR_DEBT','UNRESOLVED']:assert r['debt_ids']
            if r['tier'] in ['MODEL_PRIOR_DEBT','UNRESOLVED']:within(r['regions'],debt_regions)
            if r['tier'] in ['MODEL_PRIOR_DEBT','UNRESOLVED']:assert r['target'] is None
            elif r['tier']=='CODE_AST':assert r['target'] is not None and r['target']['kind']=='AST';resolve(r['target'])
            elif r['tier'].endswith('_REGISTRY'):
                assert r['target'] is not None and r['target']['kind']=='REGISTRY'
                assert r['target']['registry_kind']==r['tier'].removesuffix('_REGISTRY')
                registry(r['target'])
            elif r['tier']=='USER_DECLARATION':
                assert r['target'] is not None and r['target']['kind'] in ['SPAN','FIELD']
                assert any(v.get('type')=='USER_DECLARATION' and v.get('target_sha256')==jid(r['target']) for v in verified_receipts.values())
    # Qualifier graphs are finite DAGs, not unbounded recursive claim structures.
    amap={r['id']:r for r in rs if r['kind']=='atom'}
    def visit(i,stack):
        assert i not in stack,'Qualifier cycle'
        for q in amap[i]['qualifier_atom_ids']:visit(q,stack|{i})
    for i in amap:visit(i,set())
    for (k,i),versions in registry_ids.items():
        if len(versions)>1:
            assert k=='term_provenance'
            assert {r['version'] for r in versions}==set(range(1,len(versions)+1))
            assert len({jid({a:b for a,b in r.items() if a!='version'}) for r in versions})==len(versions),'Duplicate version-content state'
            assert all(r['origin_key']==versions[0]['origin_key'] for r in versions)
        elif k=='term_provenance':assert versions[0]['version']==1
    return True
import re
validate_records(records)
# Source-unit accounting is syntax coverage, never a sentence/atom completeness score.
units=[];offset=0;fenced=False
for line in s.splitlines(keepends=True):
    stripped=line.strip()
    if stripped.startswith(('~~~',chr(96)*3)):kind='FENCE';fenced=not fenced
    elif fenced:kind='CODE'
    elif not stripped:kind='WHITESPACE'
    elif stripped.startswith('#'):kind='HEADING'
    elif stripped.startswith(('- ','* ','+ ')) or re.match(r'^\d+[.)] ',stripped):kind='LIST'
    elif '|' in stripped:kind='TABLE'
    elif stripped.startswith('<'):kind='HTML'
    else:kind='PARAGRAPH'
    units.append({'start':offset,'end':offset+len(line),'kind':kind,
      'segmentation_state':'WHITESPACE' if kind=='WHITESPACE' else 'CANDIDATE'})
    offset+=len(line)
assert offset==len(s) and all(a['end']==b['start'] for a,b in zip(units,units[1:]))
# The matcher itself is compiled from retained AST, without importing runtime/semantics modules.
sp='src/semantics/registry.py';tree=ast.parse(text(sp))
parts=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ['match_terminal','UnmatchedTerminalReason']]
module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+parts,type_ignores=[])
namespace={};exec(compile(ast.fix_missing_locations(module),'<retained-match-terminal>','exec'),namespace)
matcher=namespace['match_terminal'];quotient_witnesses=[]
for row in T:
    token=row['reason'];tokens=[token] if row['match']=='exact' else [token+'|witness'+str(i) for i in range(20)]
    for token in tokens:
        found=matcher(token,T);assert found in T;quotient_witnesses.append(T.index(found))
assert matcher('ab',[{'reason':'a','match':'prefix','tag':'short'},{'reason':'ab','match':'prefix','tag':'long'}])['tag']=='long'
assert matcher('ab',[{'reason':'ab','match':'prefix','tag':'prefix'},{'reason':'ab','match':'exact','tag':'exact'}])['tag']=='exact'
save('conformance_records.json',{'schema':'lookup-representation-conformance/v2','snapshot_id':seal['snapshot_id'],
 'scope':'SYNTHETIC_STRUCTURAL_FIXTURES_ONLY; no trading mapping, boundary acceptance or semantic fact certified',
 'records':records,'source_units':units,'verified_receipts':verified_receipts,
 'same_sentence_version_query':[{'sentence_id':sentence['id'],'term_id':r['id'],'version':r['version'],'tier':r['tier']} for r in [term1,term2,term_last1,term_last2]],
 'reason_quotient':{'matcher_source_sha256':EM[sp]['sha256'],'map_sha256':EM[tp]['sha256'],'classes_upper_bound':len(T)+1,
  'unmatched_included':True,'runtime_strings_enumerated':False,'witness_calls':len(quotient_witnesses)}})
controls={}
def reject(name,changed):
    try:validate_records(changed)
    except (AssertionError,KeyError,IndexError,jsonschema.ValidationError,ValueError):controls[name]='REJECTED'
    else:raise AssertionError('Negative control accepted '+name)
def mutation(name,index,mutator):
    changed=copy.deepcopy(records);mutator(changed[index])
    r=changed[index]
    if 'origin_key' not in r:r['id']=mint(r['kind'],{k:v for k,v in r.items() if k!='id'})
    reject(name,changed)
ix={r['kind']:i for i,r in enumerate(records)}
mutation('unregistered_logical_sentence',ix['atom'],lambda r:r.update(sentence_id='LKS-'+'0'*24))
mutation('invented_predicate',ix['atom'],lambda r:r.update(predicate_id='made_up'))
mutation('source_hash_tamper',ix['composition_binding'],lambda r:r['operator_site'].update(file_sha256='0'*64))
mutation('wrong_ast_type',ix['dependency_binding'],lambda r:r['target'].update(node_type='Name'))
mutation('dropped_operand',ix['composition_binding'],lambda r:r['operand_ids'].pop())
mutation('reordered_operands',ix['composition_binding'],lambda r:r['operand_ids'].reverse())
mutation('invented_match_value_hash',ix['emitter_binding'],lambda r:r['match_mode'].update(value_sha256='0'*64))
mutation('runtime_string_as_pattern',ix['emitter_binding'],lambda r:r.update(variant_representation='RUNTIME_STRING'))
mutation('arbitrary_policy_conclusion',ix['policy_binding'],lambda r:r.update(conclusion_atom_id='A new conclusion'))
mutation('assessment_id_as_doc_requirement',ix['requirement_binding'],lambda r:r.update(requirement_id=sorted(assessment_ids)[0]))
mutation('wrong_reader_version',ix['reader_binding'],lambda r:r.update(reader_version_sha256='0'*64))
mutation('reviewed_boundary_without_receipt',ix['sentence'],lambda r:r.update(boundary_state='REVIEWED'))
mutation('paid_debt_without_phi_receipt',ix['debt'],lambda r:r.update(state='PAID',receipt_id='invented'))
mutation('model_tier_without_debt',ix['term_provenance'],lambda r:r.update(debt_ids=[]))
mutation('overlapping_regions',ix['sentence'],lambda r:r['regions'].append(copy.deepcopy(r['regions'][0])))
mutation('semantic_upgrade',ix['reader_binding'],lambda r:r.update(semantic_status='VERIFIED'))
mutation('qualifier_cycle',ix['atom'],lambda r:r['qualifier_atom_ids'].append(r['id']))
mutation('duplicate_config_set',ix['dependency_binding'],lambda r:r.update(configuration=[whole,whole]))
mutation('unregistered_external',ix['reader_binding'],lambda r:r.update(quantity={'kind':'REGISTRY','registry_kind':'EXTERNAL',
 'registry_id':'EXT-LKP_UNKNOWN','entry':field((out/'external_vocab_registry.json').relative_to(root).as_posix(),'/entries/EXT-LKP_UNKNOWN')}))
bad=bytearray(snapshot_path.read_bytes());bad[len(bad)//2]^=1
assert sha(bad)!=seal['archive_sha256'];controls['archive_corruption']='REJECTED'
# Repeated operand values are structurally allowed; occurrence order/arity still exactly matches source.
repeated=copy.deepcopy(records);cr=repeated[ix['composition_binding']]
cr['operand_ids'][1]['value']=copy.deepcopy(cr['operand_ids'][0]['value'])
cr['id']=mint(cr['kind'],{k:v for k,v in cr.items() if k!='id'})
validate_records(repeated)
# Non-contiguous context is supported without claiming accepted sentence boundaries.
multiregion=copy.deepcopy(records);sr=multiregion[ix['sentence']];sr['regions']=[dr,last]
sr['origin_key']=expected_origin(sr);newid=mint('sentence',sr['origin_key']);oldid=sr['id'];sr['id']=newid
for r in multiregion:
    if r.get('sentence_id')==oldid:
        r['sentence_id']=newid
# Only validate the structural region primitive here; full dependent identities intentionally require remint/lineage.
assert all(a['end']<=b['start'] for a,b in zip(sr['regions'],sr['regions'][1:]))

# Reviewer-reproduced regressions: source ownership, finite value sets and zero-arity syntax.
def rekey_bundle(bundle):
    mapping={}
    def rewrite(v):
        if isinstance(v,str):return mapping.get(v,v)
        if isinstance(v,list):return [rewrite(x) for x in v]
        if isinstance(v,dict):return {k:rewrite(x) for k,x in v.items()}
        return v
    for kind in ['sentence','atom','debt','reader','policy','document_requirement','term_provenance']:
        for i,r in enumerate(bundle):
            if r['kind']!=kind:continue
            r=rewrite(r);old_id=r['id'];r['origin_key']=expected_origin(r);r['id']=mint(kind,r['origin_key'])
            mapping[old_id]=r['id'];bundle[i]=r
    bundle=rewrite(bundle)
    for r in bundle:
        for key in ['debt_ids','qualifier_atom_ids','reader_ids','assessment_obligation_ids','expansion_debt_ids']:
            if key in r:r[key]=sorted(r[key])
        if 'origin_key' not in r:r['id']=mint(r['kind'],{k:v for k,v in r.items() if k!='id'})
    return bundle
for key in ['units','timing','activation']:
    mutation('repeated_reader_'+key,ix['reader_binding'],lambda r,key=key:r.update({key:[whole]*25}))
mutation('repeated_dependency_timing',ix['dependency_binding'],lambda r:r.update(timing=[whole]*25))
mutation('unrelated_reader_slot_debt',ix['reader_binding'],lambda r:r.update(quantity={'state':'UNRESOLVED','debt_id':d2['id']}))
alternative=make('sentence',regions=[whole],sentence_mode='EXPLICIT',unit_kind='MIXED',
 boundary_state='CANDIDATE',boundary_receipt_id=None,debt_ids=[])
for kind,fieldname,name in [
 ('term_provenance','sentence_id','term_sentence_atom_owner_mismatch'),
 ('debt','sentence_id','debt_sentence_atom_owner_mismatch'),
 ('document_requirement','sentence_id','requirement_sentence_atom_owner_mismatch')]:
    changed=copy.deepcopy(records)+[copy.deepcopy(alternative)]
    for r in changed:
        if r['kind']==kind:r[fieldname]=alternative['id']
    reject(name,rekey_bundle(changed))
for kind,name in [('atom','atom_regions_escape_sentence'),('term_provenance','term_regions_escape_atom')]:
    changed=copy.deepcopy(records)
    for r in changed:
        if r['kind']==kind:r['regions']=[span(fixture,0,1)]
    reject(name,rekey_bundle(changed))
positive_variants=[]
zero_call=next(n for n in nodes(rp) if isinstance(n,ast.Call) and not operand_nodes(n))
empty_list=next(n for n in nodes(rp) if isinstance(n,ast.List) and not n.elts)
for label,node in [('zero_argument_call',zero_call),('empty_source_list',empty_list)]:
    changed=copy.deepcopy(records)
    changed[ix['composition_binding']]=make('composition_binding',operator_site=ar(rp,node),
       operand_ids=[],expansion_debt_ids=[],evidence=[whole])
    validate_records(changed);positive_variants.append({'case':label,'records':changed})
owned=copy.deepcopy(records)
owner_ref={'kind':'LOGICAL','record_kind':'reader','id':reader['id']}
schema_path=(out/'representation_schema.json').relative_to(root).as_posix()
slot_ref=field(schema_path,'/$defs/reader_binding/properties/quantity')
for r in owned:
    if r['kind']=='debt' and r['id']==d1['id']:
        r['remedy_targets']=sorted(r['remedy_targets']+[owner_ref,slot_ref],key=jid)
owned[ix['reader_binding']]['quantity']={'state':'UNRESOLVED','debt_id':d1['id']}
owned=rekey_bundle(owned);validate_records(owned)
positive_variants.append({'case':'exact_reader_slot_owned_debt','records':owned})
wrong_slot=copy.deepcopy(owned)
for r in wrong_slot:
    if r['kind']=='debt' and owner_ref in r['remedy_targets']:
        r['remedy_targets']=[field(schema_path,'/$defs/reader_binding/properties/units') if x==slot_ref else x for x in r['remedy_targets']]
        r['remedy_targets'].sort(key=jid)
reject('different_reader_slot_debt',rekey_bundle(wrong_slot))
multis=copy.deepcopy(records)
for r in multis:
    if r['kind'] in ['sentence','atom']:r['regions']=[dr,last]
multis=rekey_bundle(multis);validate_records(multis)
positive_variants.append({'case':'noncontiguous_declared_context','records':multis})

# Debt references must identify the exact claim/term/operation they purport to cover.
borrowed=copy.deepcopy(records)
for r in borrowed:
    if r['kind']=='term_provenance' and r['term_role']=='DIRECTION':r['debt_ids']=[d2['id']]
reject('borrowed_other_term_debt',borrowed)
implicit_sentence=make('sentence',regions=[whole],sentence_mode='IMPLICIT',unit_kind='PARAGRAPH',
 boundary_state='CANDIDATE',boundary_receipt_id=None,debt_ids=[d1['id']])
reject('implicit_sentence_borrows_foreign_debt',copy.deepcopy(records)+[implicit_sentence])
other_atom=make('atom',sentence_id=sentence['id'],regions=[whole],subject=dr,predicate_id='definition',
 object=last,polarity='POSITIVE',qualifier_atom_ids=[],implicit=False,debt_ids=[])
other_debt=make('debt',sentence_id=sentence['id'],atom_id=other_atom['id'],term=dr,
 remedy_action='EXTRACT_FUNCTION',remedy_targets=[dr],state='OPEN',receipt_id=None)
borrowed=copy.deepcopy(records)+[other_atom,other_debt]
borrowed[ix['atom']]['debt_ids']=sorted(borrowed[ix['atom']]['debt_ids']+[other_debt['id']])
reject('atom_borrows_foreign_atom_debt',borrowed)
expansion_path=None;expansion_call=None
for path in EM:
    if not path.startswith('src/') or not path.endswith('.py') or '**' not in text(path):continue
    for n in nodes(path):
        if isinstance(n,ast.Call) and (any(isinstance(a,ast.Starred) for a in n.args) or any(k.arg is None for k in n.keywords)):
            expansion_path=path;expansion_call=n;break
    if expansion_call is not None:break
assert expansion_call is not None
expansion_site=ar(expansion_path,expansion_call)
expanded=[n for n in expansion_call.args if isinstance(n,ast.Starred)]+[k.value for k in expansion_call.keywords if k.arg is None]
expanded_refs=[ar(expansion_path,n) for n in expanded]
expanded_binding=make('composition_binding',operator_site=expansion_site,
 operand_ids=[{'occurrence':ar(expansion_path,n),'value':ar(expansion_path,n)} for n in operand_nodes(expansion_call)],
 expansion_debt_ids=[d1['id']],evidence=[whole])
borrowed=copy.deepcopy(records);borrowed[ix['composition_binding']]=expanded_binding
reject('expansion_borrows_unrelated_debt',borrowed)
owned_expansion=copy.deepcopy(borrowed)
for r in owned_expansion:
    if r['kind']=='debt' and r['id']==d1['id']:
        r['remedy_targets']=sorted(r['remedy_targets']+[expansion_site]+expanded_refs,key=jid)
validate_records(owned_expansion)
positive_variants.append({'case':'exact_operator_and_expansion_owned_debt','records':owned_expansion})
operator_only=copy.deepcopy(owned_expansion)
for r in operator_only:
    if r['kind']=='debt' and r['id']==d1['id']:
        r['remedy_targets']=[t for t in r['remedy_targets'] if t not in expanded_refs]
reject('expansion_debt_without_occurrence',operator_only)
nonexpanded_debt=copy.deepcopy(records)
r=nonexpanded_debt[ix['composition_binding']];r['expansion_debt_ids']=[d1['id']]
r['id']=mint(r['kind'],{k:v for k,v in r.items() if k!='id'})
reject('expansion_debt_on_nonexpanded_operator',nonexpanded_debt)

conformance=json.loads((out/'conformance_records.json').read_bytes())
conformance['positive_variants']=positive_variants
conformance['receipt_scope']='Fixed empty trusted receipt catalog only; no issuer/authenticity/Phi admission implementation certified.'
save('conformance_records.json',conformance)

validation={'schema':'lookup-representation-validation/v2','result':'PASS','snapshot_id':seal['snapshot_id'],
 'archive_integrity':'ALL_RETAINED_ENTRIES_VERIFIED','positive_records':len(records),'negative_controls':controls,
 'repeated_operand_value_preserved':True,'multi_region_primitive_valid':True,'positive_variants':[v['case'] for v in positive_variants],
 'stable_sentence_id_across_binding_versions':term1['sentence_id']==term2['sentence_id'],
 'source_units_account_for_all_fixture_codepoints':True,'semantic_membership':'NOT_ASSESSED',
 'denominator_status':'NOT_FROZEN','lookup_closure':'UNMEASURED'}
save('validation.json',validation)
packet='# Representation v2 and retained-snapshot review\n\n'
packet+='Review representation_contract.md, representation_decisions.json, representation_schema.json, the archive seal and reconciliation, '\
 'and conformance_records.json/validation.json. All resolution must follow active_snapshot.json and verify the selected archive and manifest. '\
 'The source snapshot is a declared composite tree, stable across double collection; no OS-atomic or current-production-state claim is made.\n\n'
packet+='First decide whether each of the nine prior representation deferrals is resolved, with exact schema/source evidence and independent probes. '\
 'Then decide snapshot retention/reconciliation readiness. Only after those gates pass, decide readiness to seek semantic completeness approval; '\
 'do not certify full semantic membership from schema conformance. Preserve all 74,258 original collections and 130,285 assessment identities. '\
 'All original scope gaps remain open and no semantic evidence transfers on structural rebinding.\n\n'
packet+='The schema is accompanied by normative source/FK/cardinality/identity/receipt validators in generation.md. '\
 'Boundary REVIEWED and debt PAID require verified receipt entries; the conformance registry intentionally contains none. '\
 'External namespace/profile exists with no accepted entries; missing external definitions remain named debt. '\
 'Fixtures are synthetic structural records, never actual trading bindings or proof.\n\n'
packet+='Write independent review_decisions.json only. Include your identity, input hashes, one decision per nine families, '\
 'snapshot decision, reconciliation/obligation retention decision and completeness-review readiness. Use APPROVE/REJECT/DEFER '\
 'with precise reasons. Re-run negative controls against retained bytes and challenge unsupported type/identity transitions. '\
 'If routine representation defects remain, report them so the author can correct them before final review.\n'
(out/'review_packet.md').write_text(packet,encoding='utf-8')
names_out=['representation_contract.md','representation_schema.json','representation_decisions.json','external_vocab_registry.json',
 'conformance_source.md','source_snapshot.zip','snapshot_manifest.json','snapshot_reconciliation.json','subject_reconciliation.jsonl',
 'snapshot_indexes.json','domains_v2.json','universe_contracts_v2.json','collection_bindings_v2.jsonl',
 'conformance_records.json','validation.json','generation.md','review_packet.md']
if active is not None:names_out+=['source_snapshot_v2_1.zip','snapshot_manifest_v2_1.json','active_snapshot.json']
manifest={'schema':'lookup-representation-v2-packet','snapshot_id':seal['snapshot_id'],
 'counts':{'snapshot_files':len(EM),'subjects':len(U),'collections':len(SS),'assessment_ids':len(assessment_ids),
 'representation_families':len(names),'conformance_records':len(records),'negative_controls':len(controls)},
 'artifacts':{n:sha((out/n).read_bytes()) for n in names_out},'review_status':'PENDING_SEPARATE_REVIEW',
 'semantic_membership':'NOT_ASSESSED','denominator_status':'NOT_FROZEN','lookup_closure':'UNMEASURED'}
save('manifest.json',manifest)
print(json.dumps({'stage':'REPRESENTATION_PACKET_READY','snapshot_id':seal['snapshot_id'],
 'counts':manifest['counts'],'subject_resolution_counts':indexes['subject_resolution_counts'],
 'negative_controls':controls},indent=2))

```

## Reproduce the pre-admission profile overlay

The second block reconstructs v2.1 exclusively from the preserved first archive.
It creates the new archive/manifest exclusively and retains the parent. The primary
replay above follows the hash-bound active_snapshot.json pointer. Review hashes must
be renewed after any profile or normative-validator change.

```python
import json,hashlib,zipfile,io,copy
from pathlib import Path
from datetime import datetime,timezone
p=Path('docs/analysis/llm_lookup_representation_v2_20261117')
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,default=str).encode()
def pretty(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,default=str,indent=2).encode()+b'\n'
parent_raw=(p/'snapshot_manifest.json').read_bytes();parent=json.loads(parent_raw)
assert sha((p/parent['archive']).read_bytes())==parent['archive_sha256']
z=zipfile.ZipFile(p/parent['archive']);old={e['path']:e for e in parent['entries']}
schema_path=(p/'representation_schema.json').as_posix()
decision_path=(p/'representation_decisions.json').as_posix()
contract_path=(p/'representation_contract.md').as_posix()
schema=json.loads(z.read(schema_path));schema['$id']='urn:lookup-assessment:representation:v2.1'
schema['$defs']['composition_binding']['properties']['operand_ids']['minItems']=0
decision=json.loads(z.read(decision_path));decision['profile_revision']='2.1'
addendum="""

## CORRECTED 2026-11-17 — pre-admission profile revision 2.1

The original sealed v2 source and manifest remain byte-identical. Revision 2.1 changes
only this contract, the assessment schema and its decision descriptor; runtime source
bytes are inherited unchanged from the retained parent. The active-snapshot pointer is
hash-bound to the new manifest. No moving-worktree reads construct the overlay.

Zero-arity source operators are admissible: a zero-argument Call or empty source
Tuple/List has operand_ids=[], with source-derived arity exactly zero.

All set-valued roles, including dependency timing and reader units/timing/activation,
are canonical duplicate-free finite sets. Ordered transform paths and operand
occurrences retain their separate source-order/arity rules. Reference strings and
array pointers are canonical; version histories have consecutive ordinals and
distinct binding-content states, preventing arbitrary repeated version encodings.

Atom regions must be contained in their declared sentence-context union. Term and
debt regions must be contained in the owning atom and sentence. Term/debt sentence_id
must equal atom.sentence_id; document requirements must own their primary atom.
Implicit/non-contiguous context is declared in the parent regions, not silently
borrowed from elsewhere. Qualifier atoms share the declaring sentence context.

An unresolved reader slot's debt remedy_targets must contain both the exact
LOGICAL(reader,reader_id) reference and a FIELD reference to the retained schema's
/$defs/reader_binding/properties/<slot>. These two already typed targets jointly
encode owner and slot. An unrelated debt or another slot's debt cannot satisfy it.

The trusted receipt catalog is fixed empty in this assessment profile. PAID,
REVIEWED, identity-continuation and accepted-external receipt references are therefore
blocked. These tests establish blocking for missing receipts; they do not establish
authenticity, Phi sufficiency or scope checking for future nonempty receipt catalogs.
Any receipt issuer/admission implementation requires a separately reviewed profile.
"""
updated={schema_path:pretty(schema),decision_path:pretty(decision),
 contract_path:z.read(contract_path)+addendum.encode()}
for name,b in updated.items():Path(name).write_bytes(b)
new_archive=p/'source_snapshot_v2_1.zip';new_manifest=p/'snapshot_manifest_v2_1.json'
if new_manifest.is_file():
 child=json.loads(new_manifest.read_bytes())
 assert sha(new_archive.read_bytes())==child['archive_sha256']
 for name,b in updated.items():assert zipfile.ZipFile(new_archive).read(name)==b
else:
 buf=io.BytesIO();entries=[]
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as target:
  for e in parent['entries']:
   original=z.read(e['path']);assert len(original)==e['bytes'] and sha(original)==e['sha256']
   b=updated.get(e['path'],original);info=copy.copy(z.getinfo(e['path']))
   target.writestr(info,b)
   entries.append(dict(e,sha256=sha(b),bytes=len(b)))
 entries.sort(key=lambda e:e['path'])
 sid=sha(enc([dict(path=e['path'],sha256=e['sha256'],bytes=e['bytes']) for e in entries]))
 raw=buf.getvalue()
 assert not new_archive.exists()
 with new_archive.open('xb') as f:f.write(raw)
 changes=[e['path'] for e in entries if e['sha256']!=old[e['path']]['sha256']]
 assert set(changes)==set(updated)
 child=dict(parent,snapshot_id=sid,archive=new_archive.name,archive_sha256=sha(raw),entries=entries,
  capture_kind='RETAINED_PARENT_PROFILE_OVERLAY',profile_revision='2.1',
  parent_snapshot_id=parent['snapshot_id'],parent_manifest='snapshot_manifest.json',
  parent_manifest_sha256=sha(parent_raw),parent_archive_sha256=parent['archive_sha256'],
  overlay_changed_paths=changes,runtime_source_bytes_changed=False,overlay_created_at_utc=datetime.now(timezone.utc).isoformat())
 with new_manifest.open('xb') as f:f.write(pretty(child))
pointer=dict(snapshot_manifest=new_manifest.name,snapshot_manifest_sha256=sha(new_manifest.read_bytes()),
 snapshot_id=child['snapshot_id'],archive=child['archive'],archive_sha256=child['archive_sha256'],
 parent_snapshot_id=parent['snapshot_id'],profile_revision='2.1')
(p/'active_snapshot.json').write_bytes(pretty(pointer))
assert (p/'snapshot_manifest.json').read_bytes()==parent_raw
assert sha((p/parent['archive']).read_bytes())==parent['archive_sha256']
print(json.dumps(dict(active_snapshot=pointer,changed_paths=child['overlay_changed_paths'],
 retained_parent_archive_unchanged=True),indent=2))

```

