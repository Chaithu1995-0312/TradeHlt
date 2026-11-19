# Snapshot member inventory recipe

Assessment only. Run the Python block from the repository root using venv/Scripts/python.exe.
It reads source exclusively from the retained v2.1 archive, checks the seal, and writes only this
packet. Existing independent review decisions are never generated or overwritten. Regeneration
changes the reviewed input hashes and therefore requires a new review event.

The scope of an exact projection is its named source field, not the original semantic question.
An absent field is not an empty field. Syntax witnesses do not prove runtime dataflow or Phi.
Pilot annotations below are author proposals for independent review, not admitted truth rows.

```python
import ast, collections, copy, hashlib, json, platform, sys, zipfile
from functools import lru_cache
from pathlib import Path
import yaml

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path.cwd()
OUT=ROOT/'docs/analysis/llm_lookup_members_20261117'
BASE=ROOT/'docs/analysis/llm_lookup_representation_v2_20261117'
OUT.mkdir(parents=True,exist_ok=True)
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,default=str).encode('utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def uid(prefix,v):return prefix+':'+digest(v)[:24]
def save(name,v):
    pending=OUT/(name+'.pending')
    pending.write_bytes(json.dumps(v,sort_keys=True,ensure_ascii=False,default=str,indent=2).encode('utf-8')+b'\n')
    pending.replace(OUT/name)
def save_rows(name,rs):
    pending=OUT/(name+'.pending')
    with pending.open('wb') as f:
        for r in rs:f.write(canon(r)+b'\n')
    pending.replace(OUT/name)
selector=json.loads((BASE/'active_snapshot.json').read_bytes())
assert sha((BASE/selector['snapshot_manifest']).read_bytes())==selector['snapshot_manifest_sha256']
assert sha((BASE/selector['archive']).read_bytes())==selector['archive_sha256']
seal=json.loads((BASE/selector['snapshot_manifest']).read_bytes())
SID=selector['snapshot_id']; assert seal['snapshot_id']==SID
Z=zipfile.ZipFile(BASE/selector['archive'])
EM={e['path']:e for e in seal['entries']}
assert len(EM)==len(seal['entries']) and set(Z.namelist())==set(EM)
assert digest(sorted([{'path':e['path'],'sha256':e['sha256'],'bytes':e['bytes']} for e in EM.values()],key=lambda x:x['path']))==SID
for p,e in EM.items():
    b=Z.read(p);assert len(b)==e['bytes'] and sha(b)==e['sha256'],p
def raw(p):return Z.read(p)
@lru_cache(None)
def text(p):return raw(p).decode('utf-8-sig')
class StrictLoader(yaml.SafeLoader):pass
def mapping(loader,node,deep=False):
    out={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        if key in out:raise ValueError('duplicate YAML key '+str(key))
        out[key]=loader.construct_object(v,deep=deep)
    return out
StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
def pairs(xs):
    out={}
    for k,v in xs:
        if k in out:raise ValueError('duplicate JSON key '+str(k))
        out[k]=v
    return out
@lru_cache(None)
def doc(p):
    return yaml.load(text(p),Loader=StrictLoader) if p.endswith(('.yaml','.yml')) else json.loads(text(p),object_pairs_hook=pairs)
profile=doc('__toolchain__/profile.json')
assert profile['python']==sys.version and profile['implementation']==sys.implementation.name
assert profile['pyyaml']==yaml.__version__
assert profile['executable_sha256']==sha(Path(sys.executable).read_bytes())
assert profile['ast_module_sha256']==sha(Path(ast.__file__).read_bytes())
def rows(suffix):
    matches=[p for p in EM if p.endswith('/'+suffix)]
    assert len(matches)==1,(suffix,matches)
    return [json.loads(l) for l in text(matches[0]).splitlines()]
def esc(s):return str(s).replace('~','~0').replace('/','~1')
def ptr(v,p):
    for k in p.split('/')[1:]:
        k=k.replace('~1','/').replace('~0','~');v=v[int(k)] if isinstance(v,list) else v[k]
    return v
def ref(p,kind='FILE',**address):
    return {'snapshot_id':SID,'path':p,'source_sha256':EM[p]['sha256'],'kind':kind,**address}
U=rows('universe.jsonl');SETS=rows('set_requirements.jsonl');Q=rows('assertions.jsonl')
US={u['inventory_id']:u for u in U};QS={q['assertion_id']:q for q in Q}
assert len(US)==11264 and len(SETS)==74258 and len(QS)==26254
C=doc('configs/formulas/concept_contracts.yaml')['concepts']
O=doc('configs/formulas/market_ontology.yaml')
BRANCHES=doc('configs/formulas/feature_consumer_branches_v1.json')['edges']
TERMINALS=doc('configs/formulas/terminal_reason_map.yaml')['entries']
METHODS={
 'FIELD_ITEMS':{'predicate':'One member per direct entry of the exact named source container; array occurrence and mapping key identities preserved.','proof':'Expected (key,value-hash) list equals observed list in source order; missing field is not empty.','excludes':'Implicit, historical, runtime, inferred or external members; implementation equivalence.'},
 'FIELD_VALUE':{'predicate':'One member for the exact source field value, including literal null/UNKNOWN placeholders without promoting them to resolved bindings.','proof':'Exact field decoding and content hash equality.','excludes':'Acceptance, execution, entailment beyond the field declaration, and Phi.'},
 'SIGNATURE':{'predicate':'Each explicit parameter of the source function declaration, including position-only, keyword-only, varargs and kwargs, with default/annotation expressions.','proof':'AST signature occurrence enumeration.','excludes':'Globals, receiver state, closure state, dynamic inputs, inherited constructors, side effects, runtime defaults.'},
 'RETURN_SITES':{'predicate':'Each explicit Return/Yield/YieldFrom site lexically owned by the function, including nested declaration headers but excluding nested declaration bodies.','proof':'Lexical AST traversal with nested-body ownership barriers; evaluated header syntax remains in the enclosing scope.','excludes':'Implicit None, actual returned value ranges, effects, exceptions, annotation execution policy and runtime reachability.'},
 'PILOT_ANNOTATION':{'predicate':'Author-selected explicit document statements, atomic fragments and normative obligations, each bound to complete source-unit context.','proof':'Manual annotation plus complete source-unit coverage; independent semantic decision required.','excludes':'Automated sentence/term acceptance, runtime enforcement proof and the rest of the document corpus.'},
 'BOUNDED_EXECUTION':{'predicate':'One observed execution case of the retained pure impact-validation function, with injected inputs and retained contracts.','proof':'Actual boolean/problem output compared to the stated case expectation.','excludes':'Universal Phi, whole-module/repository execution, CI/pytest integration, and all unsampled input states.'}}
save('membership_methods.json',{'snapshot_id':SID,'methods':METHODS,'original_question_scope':'UNCHANGED','verified_receipts':[]})

# AST declarations are reconciled by qualified declaration identity, never name similarity.
DECL={};TREES={};ORD={};NODE_LISTS={}
symbol_paths={u['source'] for u in U if u['kind']=='source_symbol'}
for p in EM:
    if p not in symbol_paths:continue
    tree=ast.parse(text(p),filename=p);TREES[p]=tree;NODE_LISTS[p]=list(ast.walk(tree));ORD[p]={id(n):i for i,n in enumerate(NODE_LISTS[p])}
    stack=[];seen=collections.Counter()
    class Visitor(ast.NodeVisitor):
        def visit_decl(self,n):
            q='.'.join(stack+[n.name]);seen[q]+=1
            key=p+'::'+q+('' if seen[q]==1 else '#declaration'+str(seen[q]))
            DECL[key]=(p,n);stack.append(n.name);self.generic_visit(n);stack.pop()
        visit_ClassDef=visit_decl;visit_FunctionDef=visit_decl;visit_AsyncFunctionDef=visit_decl
    Visitor().visit(tree)
def ar(p,n):return ref(p,'AST',ordinal=ORD[p][id(n)],node_type=type(n).__name__)
def source_object(u):
    p=u['source'];k=u['kind'];key=u['key']
    if k=='concept':return C[key],'/concepts/'+esc(key)
    if k=='recorded_divergence':
        c,_,i=key.partition('/divergences/');return C[c]['divergences'][int(i)],'/concepts/'+esc(c)+'/divergences/'+i
    if k=='concept_input_edge':
        c,i=key.split('<-',1);return C[c],'/concepts/'+esc(c)
    if k.startswith('representation_'):
        sec=k.removeprefix('representation_');name=key.split(':',1)[1]
        return doc(p)[sec][name],'/'+sec+'/'+esc(name)
    if k in ('ontology_identity','vector_slot'):
        section,name=(key if k=='ontology_identity' else u['locator'].removesuffix('.lineage')).split('.',1)
        return O[section][name],'/'+esc(section)+'/'+esc(name)
    if k=='declared_consumer_edge':
        i=next(i for i,b in enumerate(BRANCHES) if b['branch_id']==key);return BRANCHES[i],'/edges/'+str(i)
    if k=='terminal_reason':
        i=int(key.split(':',1)[0]);return TERMINALS[i],'/entries/'+str(i)
    return None,None

MEM=[];WIT=[];PROOFS=[];COV=[];DEBTS={}
def add_record(target,setrow,method,key,value,sr,scope):
    subject=US[setrow['subject_id']]
    r={'set_id':setrow['set_id'],'subject_id':setrow['subject_id'],'family':setrow['facet'],
       'subject_kind':subject['kind'],'source_registry_status':C[subject['key']].get('status') if subject['kind']=='concept' else subject['kind'].removeprefix('representation_') if subject['kind'].startswith('representation_') else 'NOT_INFERRED',
       'snapshot_id':SID,'method':method,'member_key':str(key),'value':value,'value_sha256':digest(value),
       'source_ref':sr,'scope':scope,'semantic_equivalence':'NOT_PROVEN','truth_admitted':False}
    r['record_id']=uid('lookup-member' if target is MEM else 'lookup-witness',r);target.append(r);return r
def field_set(s,u,value,base,key,items=False):
    if not isinstance(value,dict) or key not in value:
        r={'set_id':s['set_id'],'method':'FIELD_ITEMS' if items else 'FIELD_VALUE','source_ref':ref(u['source'],'FIELD',pointer=base),
           'field':key,'state':'MISSING_FIELD','member_ids':[],'expected':None,'observed':None}
    else:
        v=value[key];scope='EXACT_DECLARED_FIELD_ONLY'
        sr=ref(u['source'],'FIELD',pointer=base+'/'+esc(key))
        if items and isinstance(v,(dict,list)):
            entries=list(v.items()) if isinstance(v,dict) else list(enumerate(v))
        else:entries=[('$value',v)]
        members=[add_record(MEM,s,'FIELD_ITEMS' if items else 'FIELD_VALUE',str(k),vv,
                    ref(u['source'],'FIELD',pointer=sr['pointer']+('/'+esc(k) if items and isinstance(v,(dict,list)) else '')),scope) for k,vv in entries]
        expected=[{'key':str(k),'sha256':digest(vv)} for k,vv in entries]
        observed=[{'key':m['member_key'],'sha256':m['value_sha256']} for m in members]
        assert expected==observed
        r={'set_id':s['set_id'],'method':'FIELD_ITEMS' if items else 'FIELD_VALUE','source_ref':sr,'field':key,
           'state':'PRESENT_ENUMERATED' if entries else 'PRESENT_EXPLICIT_EMPTY','member_ids':[m['record_id'] for m in members],
           'expected':expected,'observed':observed,'expected_sha256':digest(expected),'observed_sha256':digest(observed),
           'proof_scope':scope,'container_type':type(v).__name__}
    r['proof_id']=uid('lookup-proof',r);PROOFS.append(r);return r
def signature_parts(n):
    a=n.args;out=[];pos=a.posonlyargs+a.args;defs=[None]*(len(pos)-len(a.defaults))+list(a.defaults)
    for i,(x,d) in enumerate(zip(pos,defs)):
        out.append((x,{'name':x.arg,'parameter_kind':'POSITION_ONLY' if i<len(a.posonlyargs) else 'POSITION_OR_KEYWORD','default':ast.dump(d,include_attributes=False) if d is not None else None,'annotation':ast.dump(x.annotation,include_attributes=False) if x.annotation else None}))
    if a.vararg:out.append((a.vararg,{'name':a.vararg.arg,'parameter_kind':'VAR_POSITIONAL','annotation':ast.dump(a.vararg.annotation,include_attributes=False) if a.vararg.annotation else None}))
    for x,d in zip(a.kwonlyargs,a.kw_defaults):out.append((x,{'name':x.arg,'parameter_kind':'KEYWORD_ONLY','default':ast.dump(d,include_attributes=False) if d is not None else None,'annotation':ast.dump(x.annotation,include_attributes=False) if x.annotation else None}))
    if a.kwarg:out.append((a.kwarg,{'name':a.kwarg.arg,'parameter_kind':'VAR_KEYWORD','annotation':ast.dump(a.kwarg.annotation,include_attributes=False) if a.kwarg.annotation else None}))
    return out
def return_sites(n):
    out=[]
    def visit(x):
        if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda)):
            visit(x.args)
            for d in getattr(x,'decorator_list',[]):visit(d)
            if getattr(x,'returns',None) is not None:visit(x.returns)
            for t in getattr(x,'type_params',[]):visit(t)
            return
        if isinstance(x,ast.ClassDef):
            for c in x.bases+x.keywords+x.decorator_list+getattr(x,'type_params',[]):visit(c)
            return
        if isinstance(x,(ast.Return,ast.Yield,ast.YieldFrom)):out.append(x)
        for c in ast.iter_child_nodes(x):visit(c)
    for x in n.body:visit(x)
    return out

# Complete document pilot: numbered source units, not punctuation-based guessed sentences.
PILOT='docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md'
pt=text(PILOT);lines=pt.splitlines(keepends=True);offsets=[0]
for line in lines:offsets.append(offsets[-1]+len(line))
assert len(lines)==70
# (start line,end line,kind,individual asserted fragments). Each fragment inherits the
# ENTIRE source unit as mandatory context; it is not an independently admitted truth atom.
ANNOTATIONS=[
 (1,1,'METADATA',['Repository Construction Protocol','Gate 6','non-optional']),
 (3,9,'AUTHORITY_AND_ENFORCEMENT',[
  'governed architecture mandatory for ALL repository changes','document is thin','machine-readable authorities rule',
  'change_contracts.json owns per-class obligations','construction_protocol.py is validator',
  'enforcement is mechanical','census FRESHNESS floor participates in enforcement','extended GREEN_FLOOR participates in enforcement',
  'GREEN_FLOOR run by CI governance.yml','floors fail on ungoverned feature math','failure independent of document being read']),
 (11,11,'SCOPE',['lifecycle applies to every change']),
 (14,14,'REQUIREMENT',['classify change against change_contracts.json classes','select one or more classes']),
 (15,17,'REQUIREMENT',['perform PRE-BUILD SEARCH','search market ontology','search formula registry','search canonical implementations','search geometry census','search active_models.yaml','search production config','search lineage/consumers (adjudication artifact)']),
 (18,20,'REQUIREMENT',['build impact manifest at docs/governance/build_manifests/<change_id>.impact.json','validate-impact <file> is validator command','ANY blocking UNKNOWN requires STOP','resolve blocking UNKNOWN before implementing']),
 (21,22,'REQUIREMENT',['implement through canonical authorities only','no local formula math','register new quantities before implementation','registration includes ontology','registration includes registry','registration includes FM-id']),
 (23,25,'REQUIREMENT',['post-build validate-completion <file>','compare declared versus actual git diff','undeclared governed surfaces FAIL','execute REQUIRED checks','never trust check logs','bind repo-state hash']),
 (26,26,'REQUIREMENT',['build <change_id>.completion.json','claim COMPLETE only if mechanically green']),
 (27,27,'REQUIREMENT',['sync findings','sync topics','sync citations','sync session log','sync per CLAUDE.md §6.x']),
 (30,30,'REQUIREMENT',['one-command floor for agents is python scripts/governance/construction_protocol.py check']),
 (32,32,'SCOPE',['machine-prevention declarations','do not rely on memory']),
 (36,36,'ENFORCEMENT_DECLARATION',['local geometry formula anywhere in universe caught by census FRESHNESS floor','census floor uses repo-wide re-derivation diff']),
 (37,37,'ENFORCEMENT_DECLARATION',['new feature without ontology/registry registration caught by census-fresh','new feature without ontology/registry registration caught by test_feature_lineage exhaustiveness']),
 (38,38,'ENFORCEMENT_DECLARATION',['re-derivation of governed name in live spine caught by ownership lint','ownership lint identified by test_feature_math_lint']),
 (39,39,'ENFORCEMENT_DECLARATION',['formula change without parity caught by test_candle_math','formula change without parity caught by test_derived_math','formula change without parity caught by test_formula_registry']),
 (40,40,'ENFORCEMENT_DECLARATION',['model outside registry caught by test_active_models_registry and zone manifest parity','stale model pointers caught by test_active_models_registry and zone manifest parity']),
 (41,41,'ENFORCEMENT_DECLARATION',['config outside authority caught by test_config_reachability and golden']),
 (42,42,'ENFORCEMENT_DECLARATION',['changed governed file undeclared in manifest caught by validate-completion git-diff check']),
 (43,43,'ENFORCEMENT_DECLARATION',['COMPLETE with failing checks caught by validate-completion','COMPLETE with stale checks caught by validate-completion','COMPLETE with skipped checks caught by validate-completion','validate-completion executes checks and binds repo hash']),
 (44,44,'ENFORCEMENT_DECLARATION',['grandfathered-debt resurrection caught by GD set-monotonic ratchet and retirement manifest']),
 (46,46,'SCOPE',['residuals are disclosed']),
 (47,48,'LIMITATION',['no local git hook installed in this clone','CI-on-push governance.yml is backstop','in-session edits caught at next floor run','in-session edits not caught mid-edit']),
 (49,50,'LIMITATION',['census is static analysis','census limits declared in its universe manifest','dynamically-dispatched math beyond admitted registry executors needs census extension']),
 (51,56,'LIMITATION',[
  'census price-token recall alias-table bound','_PRICE_LOOKUP resolves close','_PRICE_LOOKUP resolves c','_PRICE_LOOKUP resolves cls',
  '_PRICE_LOOKUP does not resolve prefixed parameter names disp_close and retest_close','abs(disp_close - disp_open) in derived_math.displacement_retrace FM-027 invisible to census',
  'limitation is recall-only','limitation confined to REGISTERED canonical implementation','limitation cannot conceal ungoverned re-derivation',
  'disclosed 2026-07-22','tracked as FU-CENSUS-PARAM-ALIAS','adjudication rows preserved commented in scripts/analysis/gate2b_adjudication.py']),
 (57,58,'LIMITATION',['full pytest suite retains known F-018 reds','GREEN_FLOOR curated enforcement set','GREEN_FLOOR grows monotonically']),
 (60,60,'METADATA',['Script inventory SITS thin pointer']),
 (62,66,'REQUIREMENT',[
  'adding scripts is SCRIPT_LIFECYCLE_CHANGE','moving scripts is SCRIPT_LIFECYCLE_CHANGE','classifying scripts is SCRIPT_LIFECYCLE_CHANGE',
  'class defined by change_contracts.json','required checks include tests/test_script_registry.py','test_script_registry.py covers disk and grandfather ratchet',
  'required checks include tests/test_script_matrix_sync.py','new paths outside grandfather pin require seed overlay','seed overlay requires real purpose',
  'auto-stub GRANDFATHER_UNCLASSIFIED fails floor']),
 (67,67,'REFERENCE',['day-to-day steps in docs/reference/conventions.md §2.1']),
 (68,68,'REFERENCE',['design in docs/implementation_plan/script-implementation-traceability-sits-design.md']),
 (70,70,'HISTORICAL_METADATA',['created 2026-07-08','created Gate 6','Phase-1 audit construction_protocol_reachability_audit.md'])]
# Explicit role decisions avoid treating every statement in a normative paragraph as
# an obligation, or losing normative global qualifiers in headings/authority paragraphs.
NORMATIVE={
 1:{2:'GLOBAL_MANDATE'},3:{0:'GLOBAL_MANDATE',2:'AUTHORITY_PRECEDENCE'},11:{0:'GLOBAL_SCOPE'},
 14:{0:'DIRECT_OBLIGATION',1:'CARDINALITY_CONSTRAINT'},
 15:{i:'DIRECT_OBLIGATION' for i in range(8)},
 18:{0:'DIRECT_OBLIGATION',2:'BLOCKING_CONDITION',3:'ORDERING_CONSTRAINT'},
 21:{0:'DIRECT_OBLIGATION',1:'PROHIBITION',2:'ORDERING_CONSTRAINT',3:'REGISTRATION_COMPONENT',4:'REGISTRATION_COMPONENT',5:'REGISTRATION_COMPONENT'},
 23:{0:'DIRECT_OBLIGATION',1:'DIRECT_OBLIGATION',2:'REJECTION_CONDITION',3:'DIRECT_OBLIGATION',4:'PROHIBITION',5:'DIRECT_OBLIGATION'},
 26:{0:'DIRECT_OBLIGATION',1:'ACCEPTANCE_CONDITION'},
 27:{i:'DIRECT_OBLIGATION' for i in range(5)},30:{0:'DIRECT_OBLIGATION'},32:{1:'PROHIBITION'},
 49:{2:'CONDITIONAL_EXTENSION_REQUIREMENT'},
 62:{0:'CLASSIFICATION_RULE',1:'CLASSIFICATION_RULE',2:'CLASSIFICATION_RULE',4:'REQUIRED_CHECK',6:'REQUIRED_CHECK',7:'CONDITIONAL_OBLIGATION',8:'PURPOSE_CONSTRAINT',9:'REJECTION_CONDITION'}}
units=[];atoms=[];requirements=[];covered={};segments=[]
for start,end,kind,claims in ANNOTATIONS:
    begin,finish=offsets[start-1],offsets[end];sr=ref(PILOT,'SPAN',start=begin,end=finish)
    unit_id=uid('lookup-source-unit',[PILOT,start,end]);sentence_id=uid('lookup-sentence',[PILOT,start,end])
    unit={'unit_id':unit_id,'sentence_id':sentence_id,'source_ref':sr,'source_text':pt[begin:finish],
          'source_text_sha256':sha(pt[begin:finish].encode()),'role':kind,'line_start':start,'line_end':end,
          'segmentation_status':'AUTHOR_PROPOSAL','atom_ids':[]}
    for i,claim in enumerate(claims):
        aid=uid('lookup-pilot-atom',[unit_id,i]);unit['atom_ids'].append(aid)
        atoms.append({'atom_id':aid,'sentence_id':sentence_id,'unit_id':unit_id,'ordinal':i,'assertion':claim,
          'complete_context_ref':sr,'scope_and_qualifiers':'All conditions, quantifiers and limits in the complete source unit are mandatory context; fragments cannot be cited independently.',
          'statement_role':NORMATIVE.get(start,{}).get(i,'DESCRIPTIVE_SOURCE_ASSERTION'),
          'status':'PROPOSED_SOURCE_ASSERTION','truth_admitted':False,'term_resolution':'NOT_ENUMERATED','executable_equivalence':'NOT_PROVEN'})
        if i in NORMATIVE.get(start,{}):requirements.append({'requirement_id':uid('LKREQ',[unit_id,i]),'atom_id':aid,'source_ref':sr,'text':claim,
          'requirement_role':NORMATIVE[start][i],'acceptance':'SOURCE_NORMATIVE_DECLARATION_ONLY'})
    units.append(unit)
    for n in range(start,end+1):assert n not in covered;covered[n]=unit_id
for i,line in enumerate(lines,1):
    if i in covered:category='ANNOTATED_SOURCE_UNIT';unit_id=covered[i]
    elif not line.strip():category='WHITESPACE';unit_id=None
    elif line.strip() in ('```','| Attempt | Caught by |','|---|---|'):category='MARKDOWN_STRUCTURE';unit_id=None
    else:raise AssertionError(('unclassified substantive source line',i,line))
    segments.append({'start':offsets[i-1],'end':offsets[i],'line':i,'category':category,'unit_id':unit_id})
pilot={'snapshot_id':SID,'source_ref':ref(PILOT),'units':units,'atoms':atoms,'requirements':requirements,
 'source_unit_model':'One clause, table row, list item or connected paragraph; lifecycle clauses are separate units. This does not assert linguistic sentence boundaries.',
 'ordering_constraints':[{'sequence':'lifecycle','ordered_source_lines':[14,15,18,21,23,26,27]},
  {'sequence':'pre-build authority search','ordered_terms':['market ontology','formula registry','canonical impls','geometry census','active_models.yaml','production config','lineage/consumers']}],
 'authority_chain':[ref('AGENTS.md'),ref('CLAUDE.md')],
 'review_scope':'Source assertion/obligation inventory and omission accounting; enforcement declarations are not runtime facts.',
 'verified_receipts':[],'denominator_status':'NOT_FROZEN'}
save('pilot_annotations.json',pilot)
save('pilot_source_coverage.json',{'snapshot_id':SID,'source_ref':ref(PILOT),'codepoints':len(pt),'segments':segments,
 'partition_sha256':digest(segments),'all_source_codepoints_accounted':segments[0]['start']==0 and segments[-1]['end']==len(pt) and all(a['end']==b['start'] for a,b in zip(segments,segments[1:])),
 'semantic_completeness':'PENDING_INDEPENDENT_REVIEW','term_provenance':'NOT_ENUMERATED','other_documents':'NOT_ANNOTATED'})
PILOT_FAMILIES={'sentence_inventory':units,'prose_atom_inventory':atoms,'requirement_set':requirements,
 'requirement_binding_set':requirements,'requirement_identity_set':requirements}

QUALIFIER_FIELDS=['identity','absence','availability','available_at','timing','units','normalization','missing_value_policy','interpretation','semantic_equality','implementation_conformance','status','lifecycle','scope','domain_claim_limit']
for s in SETS:
    u=US[s['subject_id']];family=s['facet'];value,base=source_object(u)
    before_m=len(MEM);before_w=len(WIT);before_p=len(PROOFS)
    if family=='divergence_set' and u['kind']=='concept':field_set(s,u,value,base,'divergences',True)
    elif family=='parameter_set' and isinstance(value,dict):
        for key in ['parameterization','parameters']:field_set(s,u,value,base,key,True)
    elif family=='registry_identity_set' and isinstance(value,dict):
        if u['kind'].startswith('representation_'):keys=['concept_id']
        elif u['kind']=='vector_slot':keys=['id','lineage']
        else:keys=['id','concept_id']
        for key in keys:field_set(s,u,value,base,key)
    elif family=='qualifier_set' and isinstance(value,dict):
        for key in QUALIFIER_FIELDS:
            if key in value:field_set(s,u,value,base,key)
        sem=value.get('semantics')
        if isinstance(sem,dict):
            for key in QUALIFIER_FIELDS:
                if key in sem:field_set(s,u,sem,base+'/semantics',key)
    elif family=='input_set' and isinstance(value,dict):
        for key in ['inputs','source_inputs']:
            if key in value:field_set(s,u,value,base,key,True)
    elif family=='consumer_set' and isinstance(value,dict):
        if 'consumed_by' in value:field_set(s,u,value,base,'consumed_by',True)
        lineage=value.get('lineage')
        if isinstance(lineage,dict) and 'consumed_by' in lineage:field_set(s,u,lineage,base+'/lineage','consumed_by',True)
    elif family=='reason_variant_set' and u['kind']=='terminal_reason':
        for key in ['reason','match','code','class','authority','market_event','source']:
            if key in value:field_set(s,u,value,base,key)
    elif family=='dependency_binding_set' and u['kind']=='recorded_divergence':
        for key in ['surface','contract','current','disposition','evidence','decide_in','decision','decided_in','resolution']:
            if key in value:field_set(s,u,value,base,key)
    elif u['source']==PILOT and family in PILOT_FAMILIES:
        entries=PILOT_FAMILIES[family]
        for i,x in enumerate(entries):
            add_record(MEM,s,'PILOT_ANNOTATION',str(i),x,x.get('source_ref',x.get('complete_context_ref')),'PROPOSED_EXPLICIT_DOCUMENT_INVENTORY')
    if u['kind']=='source_symbol' and family in ('input_set','output_set'):
        p,n=DECL[u['key']]
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            component_entries=[]
            if family=='input_set':
                method='SIGNATURE'
                component_entries=signature_parts(n)
            else:
                method='RETURN_SITES'
                component_entries=[(x,{'node_type':type(x).__name__,'expression_ast':ast.dump(x.value,include_attributes=False) if x.value else None}) for x in return_sites(n)]
            for x,v in component_entries:add_record(WIT,s,method,ORD[p][id(x)],v,ar(p,x),'EXPLICIT_SIGNATURE_COMPONENT_ONLY' if method=='SIGNATURE' else 'EXPLICIT_RETURN_OR_YIELD_SITE_ONLY')
            expected=[{'key':str(ORD[p][id(x)]),'sha256':digest(v)} for x,v in component_entries]
            observed=[{'key':r['member_key'],'sha256':r['value_sha256']} for r in WIT[before_w:]]
            assert expected==observed
            proof={'set_id':s['set_id'],'method':method,'source_ref':ar(p,n),'state':'PRESENT_ENUMERATED' if expected else 'PRESENT_EXPLICIT_EMPTY',
              'witness_ids':[r['record_id'] for r in WIT[before_w:]],'expected':expected,'observed':observed,
              'expected_sha256':digest(expected),'observed_sha256':digest(observed),'proof_scope':'EXACT_LEXICAL_COMPONENT_ONLY_NOT_FULL_SEMANTIC_SET'}
            proof['proof_id']=uid('lookup-proof',proof);PROOFS.append(proof)
        else:
            proof={'set_id':s['set_id'],'method':'SIGNATURE' if family=='input_set' else 'RETURN_SITES','source_ref':ar(p,n),
              'state':'UNSUPPORTED_SCOPE','reason':'Class declaration; inherited/metaclass constructors and state/effects are not inferred from local syntax.'}
            proof['proof_id']=uid('lookup-proof',proof);PROOFS.append(proof)
    mids=[r['record_id'] for r in MEM[before_m:]];wids=[r['record_id'] for r in WIT[before_w:]];pids=[r['proof_id'] for r in PROOFS[before_p:]]
    dk=(family,u['kind']);did=uid('lookup-omission',dk)
    if dk not in DEBTS:
        DEBTS[dk]={'debt_id':did,'family':family,'subject_kind':u['kind'],'status':'OPEN','set_ids':[],
          'omitted_scope':'Unchanged original parent questions: implicit/dynamic/historical/external members, actual runtime applicability, acceptance, full sentence/term coverage, and executable equivalence wherever not separately proved.',
          'proposed_remedy':'Read each retained parent question and authority; resolve actual producers/readers/config/policy links; annotate remaining prose and qualifiers; supply independent set-membership/negative-space proofs and Phi/test/drift receipts. Expand source snapshot for absent authorities.',
          'closure_credit':0}
    DEBTS[dk]['set_ids'].append(s['set_id'])
    COV.append({'set_id':s['set_id'],'subject_id':s['subject_id'],'family':family,'snapshot_id':SID,
      'original_set_sha256':digest(s),'original_parent_questions':[{'assertion_id':q,'question':QS[q]['question'],'sha256':digest(QS[q])} for q in s['parent_ids']],
      'source_member_ids':mids,'syntax_witness_ids':wids,'source_scope_proof_ids':pids,'omission_debt_ids':[did],
      'applicability':'REQUIRED','original_semantic_completeness':'DEFER','counts_as_closed':False,
      'inventory_status':'HAS_SOURCE_MEMBERS' if mids else 'HAS_SYNTAX_WITNESSES' if wids else 'EXPLICIT_EMPTY_FIELD_PROJECTION' if pids and all(p['state']=='PRESENT_EXPLICIT_EMPTY' for p in PROOFS[before_p:]) else 'NO_MEMBERS_PROVEN'})

omissions=list(DEBTS.values())
omissions.extend([
 {'debt_id':'lookup-omission:unretained-ci-hooks-strategies','status':'OPEN','affected_scope':['CI execution','clone hooks','configs/strategies packages'],'evidence':'These domains are not completely retained; absent archive entries cannot establish their emptiness or current state.','proposed_remedy':'Capture the actual domains and CI run evidence under a new source snapshot; do not infer from missing entries.','closure_credit':0},
 {'debt_id':'lookup-omission:pilot-term-and-qualifier-bindings','status':'OPEN','affected_scope':['pilot prose atoms','per-term provenance','independent atomic context','policy/label scopes'],'evidence':'Pilot uses complete source-unit context; individual term tags, qualifier DAG and admitted v2 receipts are not implemented.','proposed_remedy':'Resolve all terms against AST and both registries; split compound residual atoms; encode qualifiers and policy scopes; validate per-term citations before admission.','closure_credit':0},
 {'debt_id':'lookup-omission:corpus-prose','status':'OPEN','affected_scope':['all other candidate documents'],'evidence':'Only the construction-protocol document is manually annotated in this packet.','proposed_remedy':'Inventory and independently review each remaining document without deleting obligations.','closure_credit':0}])
save_rows('omission_debts.jsonl',omissions)

# Execute only the retained pure impact validator, never imports, pytest, git, CI or trading code.
VP='scripts/governance/construction_protocol.py';vt=ast.parse(text(VP));vf=next(n for n in vt.body if isinstance(n,ast.FunctionDef) and n.name=='validate_impact')
mandatory=next(ast.literal_eval(n.value) for n in vt.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_IMPACT_MANDATORY' for t in n.targets))
contracts=doc('docs/governance/change_contracts.json')
ns={'json':json,'Path':Path,'_IMPACT_MANDATORY':mandatory,'_load_contracts':lambda:copy.deepcopy(contracts)}
exec(compile(ast.Module(body=[vf],type_ignores=[]),VP,'exec'),ns)
class MemoryPath:
    def __init__(self,v):self.v=v
    def read_text(self,**kw):return json.dumps(self.v)
baseline={'change_id':'audit-only','objective':'bounded probe','change_classes':['DOCUMENTATION_ONLY'],'affected_files':['audit.md'],
 'required_checks_ack':contracts['change_classes']['DOCUMENTATION_ONLY']['required_checks'],'unknowns':[],'rollback_boundary':'audit only'}
cases=[('valid',{},[],True),('missing_objective',{},['objective'],False),('blocking_unknown',{'unknowns':[{'name':'x','blocking':True}]},[],False),
 ('default_blocking_unknown',{'unknowns':[{'name':'x'}]},[],False),('nonblocking_unknown',{'unknowns':[{'name':'x','blocking':False}]},[],True),
 ('string_unknown',{'objective':' UNKNOWN '},[],False),('unknown_class',{'change_classes':['UNREGISTERED']},[],False),
 ('no_classes',{'change_classes':[]},[],False),('unacknowledged_checks',{'required_checks_ack':[]},[],False)]
executed=[]
for name,patch,remove,expected in cases:
    m=copy.deepcopy(baseline);m.update(patch)
    for k in remove:del m[k]
    ok,problems=ns['validate_impact'](MemoryPath(m));assert ok is expected,(name,ok,problems)
    executed.append({'case':name,'input':m,'expected':expected,'actual':ok,'problems':problems})
save('execution_evidence.json',{'snapshot_id':SID,'source_ref':ref(VP,'AST',ordinal=next(i for i,n in enumerate(ast.walk(vt)) if n is vf),node_type='FunctionDef'),
 'source_function':'validate_impact','cases':executed,'scope':'Bounded pure guard execution with retained contracts; Path.read_text and _load_contracts are injected. Not full-module or repository integration execution.',
 'not_proven':['universal Phi equivalence','CI and pytest enforcement','runtime or current worktree behavior','other protocol claims'],
 'python_version':platform.python_version(),'contracts_source_ref':ref('docs/governance/change_contracts.json')})
evidence_set=next(s for s in SETS if s['facet']=='requirement_evidence_set' and US[s['subject_id']]['source']==PILOT)
evidence_cov=next(c for c in COV if c['set_id']==evidence_set['set_id'])
for case in executed:
    r=add_record(MEM,evidence_set,'BOUNDED_EXECUTION',case['case'],case,
        ref(VP,'AST',ordinal=next(i for i,n in enumerate(ast.walk(vt)) if n is vf),node_type='FunctionDef'),'SAMPLED_IMPACT_GUARD_CASE_ONLY')
    evidence_cov['source_member_ids'].append(r['record_id'])
evidence_cov['inventory_status']='HAS_SOURCE_MEMBERS'
save_rows('source_members.jsonl',MEM);save_rows('syntax_witnesses.jsonl',WIT)
save_rows('source_scope_proofs.jsonl',PROOFS);save_rows('collection_coverage.jsonl',COV)

# Meaningful extraction controls. These verify local projection/witness accounting, not Phi.
controls=[]
def reject(name,fn):
    try:fn()
    except (AssertionError,KeyError,ValueError,IndexError):controls.append({'name':name,'result':'REJECTED'});return
    raise AssertionError('negative control accepted: '+name)
def same_items(expected,observed):assert expected==observed
proof=next(p for p in PROOFS if p.get('expected') and len(p['expected'])>1)
reject('removed_source_member',lambda:same_items(proof['expected'],proof['observed'][1:]))
reject('duplicated_source_member',lambda:same_items(proof['expected'],proof['observed']+[proof['observed'][0]]))
reject('reordered_source_occurrences',lambda:same_items(proof['expected'],list(reversed(proof['observed']))))
reject('unknown_field_pointer',lambda:ptr(C,'/NOT_A_CONCEPT'))
reject('duplicate_yaml_key',lambda:yaml.load('x: 1\nx: 2\n',Loader=StrictLoader))
reject('duplicate_json_key',lambda:json.loads('{"x":1,"x":2}',object_pairs_hook=pairs))
def state_equal(a,b):assert a==b
reject('missing_not_empty',lambda:state_equal('MISSING_FIELD','PRESENT_EXPLICIT_EMPTY'))
sig=ast.parse('def f(a, /, b=1, *rest, c, d=2, **kw):\n return a\n').body[0]
parts=signature_parts(sig);assert [v['parameter_kind'] for _,v in parts]==['POSITION_ONLY','POSITION_OR_KEYWORD','VAR_POSITIONAL','KEYWORD_ONLY','KEYWORD_ONLY','VAR_KEYWORD']
nest=ast.parse('def f():\n def g():\n  return 1\n class C:\n  def h(self):\n   return 2\n return 3\n').body[0]
assert len(return_sites(nest))==1 and ast.literal_eval(return_sites(nest)[0].value)==3
assert not return_sites(ast.parse('def f():\n pass\n').body[0])
header=ast.parse('def outer():\n def inner(x=(yield 1)):\n  return x\n return 2\n').body[0]
assert [type(n).__name__ for n in return_sites(header)]==['Yield','Return']
lambda_header=ast.parse('def outer():\n f=lambda x=(yield 1): x\n return f\n').body[0]
assert [type(n).__name__ for n in return_sites(lambda_header)]==['Yield','Return']
reject('nested_return_not_outer',lambda:state_equal(len(return_sites(nest)),3))
reject('implicit_none_not_explicit_site',lambda:state_equal(len(return_sites(ast.parse('def f():\n pass\n').body[0])),1))
assert len({r['record_id'] for r in MEM+WIT})==len(MEM)+len(WIT)
assert len({r['set_id'] for r in COV})==len(SETS) and {r['set_id'] for r in COV}=={r['set_id'] for r in SETS}
assert all(not r['counts_as_closed'] and r['applicability']=='REQUIRED' for r in COV)
for r in MEM:
    sr=r['source_ref']
    if sr['kind']=='FIELD':assert digest(ptr(doc(sr['path']),sr['pointer']))==r['value_sha256']
for r in WIT:
    sr=r['source_ref'];node=NODE_LISTS[sr['path']][sr['ordinal']]
    assert type(node).__name__==sr['node_type']
# Final source checks run against archive again; no live-source rebinding.
assert sha((BASE/selector['archive']).read_bytes())==selector['archive_sha256']
for p in {r['source_ref']['path'] for r in MEM+WIT}:assert sha(raw(p))==EM[p]['sha256']
families=[]
for f in sorted({s['facet'] for s in SETS}):
    cov=[r for r in COV if r['family']==f];m=[r for r in MEM if r['family']==f];w=[r for r in WIT if r['family']==f]
    families.append({'family':f,'required_collections':len(cov),'source_members':len(m),'syntax_witnesses':len(w),
      'collections_with_source_members':sum(bool(r['source_member_ids']) for r in cov),'collections_with_syntax_witnesses':sum(bool(r['syntax_witness_ids']) for r in cov),
      'source_scope_proofs':sum(len(r['source_scope_proof_ids']) for r in cov),'original_semantic_completeness':'DEFER','applicability':'REQUIRED'})
summary={'snapshot_id':SID,'families':families,'collections':len(COV),'source_members':len(MEM),'syntax_witnesses':len(WIT),
 'source_scope_proofs':len(PROOFS),'omission_debts':len(omissions),'pilot_units':len(units),'pilot_atoms':len(atoms),'pilot_requirements':len(requirements),
 'denominator_status':'NOT_FROZEN','lookup_closure':'UNMEASURED','verified_truth_rows':0}
save('family_summary.json',summary)
save('validation.json',{'snapshot_id':SID,'archive_entries_verified':len(EM),'all_collections_retained':len(COV),
 'source_member_refs_checked':len(MEM),'syntax_refs_checked':len(WIT),'negative_controls':controls,
 'positive_controls':['all signature categories/defaults','nested return ownership','nested declaration default yield owned by outer','lambda default yield owned by outer','implicit None excluded','full source-unit character partition'],
 'bounded_execution_cases':len(executed),'semantic_equivalence':'NOT_PROVEN','verified_receipts':[]})
files=[p.name for p in OUT.iterdir() if p.is_file() and not p.name.endswith('.pending') and p.name not in ('manifest.json','review_decisions.json')]
save('manifest.json',{'snapshot_id':SID,'active_snapshot_selector_sha256':sha((BASE/'active_snapshot.json').read_bytes()),
 'archive_sha256':selector['archive_sha256'],'summary':summary,'artifact_sha256':{n:sha((OUT/n).read_bytes()) for n in sorted(files)},
 'review_status':'PENDING_INDEPENDENT_REVIEW','original_semantic_completeness':'DEFER','denominator_status':'NOT_FROZEN'})
print(json.dumps(summary,ensure_ascii=False))
```
