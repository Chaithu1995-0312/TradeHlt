# Finite lookup universes and independent decisions

Date: 2026-11-17 (Asia/Calcutta)

**Denominator NOT_FROZEN. Lookup closure UNMEASURED.**

This revision defines finite candidate domains for all **48 collection families**,
including the **45 families** containing the prior **53,524 unresolved sets**.
It preserves every one of the **74,258 collection obligations**.

The corpus contains **4,283 hashed text files**, **412,749 materialized anchors**,
and **3,092,271 factored AST-node addresses**. Twenty-five domains cover source
addresses, declared identities, required assertions, config paths and candidate
evidence containers. Their cardinalities describe candidate address spaces.

Full semantic membership, completeness, applicability, source freshness and proof
remain separate decisions. A finite source span is not a factual atom. An AST
call site is not a proved caller binding. A reason prefix may denote infinitely
many runtime strings. The contracts preserve these residuals explicitly.

## Review artifacts

| Artifact | What to look up |
|---|---|
| universe_contracts.json | Family membership criteria, finite domains, typed role carriers and required completeness witnesses |
| domains.json | Exact candidate-domain counts, factored address definitions and scope |
| source_manifest.json | Corpus boundary, hashes, file/AST counts and original-context drift |
| anchors.jsonl | Materialized AST and structured-field locators; values are hashed |
| collection_bindings.jsonl | One binding per original collection, including subject-context hash and review stratum |
| family_coverage.json | Counts and exact set/context hashes for all 129 applicability strata |
| review_packet.md | Independent review scope, requested decisions and known risks |
| review_decisions.json | Separately authored reviewer decisions and pinned input hashes |
| applicability_decisions.jsonl | Mechanical per-collection application of the reviewer’s stratum decisions |
| manifest.json | Immutable pre-review packet hashes and census diagnostics |
| validation.json | Executed structural checks and eight negative controls |
| generation.md | Replayable census recipe; replay invalidates prior review hashes |

The pre-review manifest intentionally retains PENDING review status. The separately
authored decision file supplies the later review event. It is not overwritten by the
packet generator.

## Scope and use

Select a family contract or a collection by its exact identifier, then follow its
review stratum and source citation. The large address catalogs support lookup without
requiring them to be placed wholesale into an LLM context.

The source corpus admits the original inventory plus git-listed source/tests/scripts
and governance/formula/measurement-contract text. It excludes .env files, external
data, runtime logs, results and model binaries. Supplemental files do not automatically
resolve the original scope gaps. Membership criteria remain declarative review
requirements; this revision adds no runtime proof or admission implementation.

One original document context changed:
docs/implementation_plan/test-organization-implementation-plan-2026-11-17.md.
Its original obligations are retained with ORIGINAL_CHANGED context. Capturing the newer
bytes does not silently repair the old subject binding.

This pass covers collection applicability. Scalar applicability and member-level
semantic verification remain additional obligations before denominator release.
No obligation is removed because its evidence, mapping or finite abstraction is missing.

## Review outcome

The separate reviewer approved **39 candidate carriers** for the historical pinned
address spaces and deferred **9** for representation/schema decisions. All **48 full
semantic-completeness decisions remain DEFER**. All **129 applicability strata are
REQUIRED**, mechanically applied to all **74,258** collection obligations. No N/A
exceptions were granted, and no obligation was removed or marked semantically verified.

| Deferred carrier family | Smallest missing representation decision |
|---|---|
| composition_binding_set | Ordered operand lists, finite arity, ordering and duplicate rules |
| dependency_binding_set | Directed endpoint identity, supplemental targets and compound role encodings |
| emitter_variant_binding_set | Pattern-versus-string member scope, typed decoding and runtime quotient |
| policy_decision_binding_set | Typed policy/decision/authority endpoints and conclusion/condition/scope representation |
| prose_atom_inventory | Sentence identity, atom schema and implicit/non-contiguous assertion representation |
| reader_interpretation_binding_set | Versioned reader identity, typed interpretation roles and missing-identity handling |
| requirement_binding_set | Document-requirement identity distinct from assessment-obligation identity |
| sentence_inventory | Accepted Markdown/sentence boundaries and sentence identity |
| term_provenance_set | Sentence/atom identities, term/tier vocabulary, external-ID profile and multi-anchor schema |

The reviewer independently replayed the full original source census before concurrent
edits appeared. A subsequent freshness pass stopped on changed sources. Root rechecked
and confirmed the same drift in src/retrieval/config.py and tests/flow_review/test_frc_401.py.
The decisions apply to the pinned packet; they do not certify current-source freshness.
The earlier test-organization document drift remains a separate original-context issue.

The reviewer recorded CPython 3.12.14, PyYAML 6.0.3 and the ast.py hash. AST ordinal
approval is scoped to that replay profile. Input/version changes invalidate reuse.
All 177 independent decision hashes and 22 pinned input hashes were checked before
application. Six decision-application negative controls rejected dropped obligations,
false N/A, wrong strata, semantic upgrades, stale contexts and forged review hashes.

The completion manifest binds the untouched review file, derived applicability rows
and final document hashes. The pre-review manifest remains an immutable earlier event.

## Reproduce the decision application

Run this block after the independent decision file exists. It verifies the reviewer’s
hashes and exact stratum contexts, retains all obligations, and writes only the derived
applicability output. Current source drift is reported separately from the historical
review scope. The independent decision file is preserved verbatim.

```powershell
$readme = Get-Content -Raw docs/analysis/llm_lookup_universes_20261117/README.md
$block = [regex]::Match($readme, '(?s)```python\r?\n(.*?)\r?\n```').Groups[1].Value
$block | & .\venv\Scripts\python.exe -B -
```

```python
import json,hashlib,collections,copy,ast,sys
from pathlib import Path
from datetime import datetime,timezone
import yaml
root=Path.cwd();out=root/'docs/analysis/llm_lookup_universes_20261117'
def sha(b):return hashlib.sha256(b).hexdigest()
def jid(v):return sha(json.dumps(v,sort_keys=True,ensure_ascii=False).encode())
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
reviewpath=out/'review_decisions.json';rb=reviewpath.read_bytes();rv=json.loads(rb.decode('utf-8'))
review_file_hash=sha(rb)
assert review_file_hash=='41d4458d56e19d64a15b6cd5b2474d773defe273e083ce1d8ec068ed1c6204e9'
assert rv['independent_of_packet_author'] is True
assert rv['reviewer_identity']['canonical_agent_task']=='/root/independent_universe_review'
assert rv['review_sha256']==jid({k:v for k,v in rv.items() if k!='review_sha256'})
for p,h in rv['reviewed_artifact_hashes'].items():assert sha((root/p).read_bytes())==h,p
profile=rv['parser_serialization_profile']
assert sys.version==profile['python'] and yaml.__version__==profile['pyyaml']
assert sha(Path(ast.__file__).read_bytes())==profile['ast_module_sha256']
family={d['family']:d for d in rv['family_decisions']}
strata={d['stratum_id']:d for d in rv['applicability_decisions']}
contracts=load(out/'universe_contracts.json')['families']
coverage=load(out/'family_coverage.json')['strata']
bindings=rows(out/'collection_bindings.jsonl')
assert set(family)=={r['family'] for r in contracts} and len(family)==len(rv['family_decisions'])
assert set(strata)=={s['stratum_id'] for s in coverage} and len(strata)==len(rv['applicability_decisions'])
for d in list(family.values())+list(strata.values()):
    assert d['decision_sha256']==jid({k:v for k,v in d.items() if k!='decision_sha256'})
    assert d['reason'] and d['scope'] and d['evidence']
for d in family.values():
    assert d['finite_carrier_decision'] in ['APPROVE','REJECT','DEFER']
    assert d['semantic_completeness_decision']=='DEFER'
assert load(root/'docs/governance/llm_lookup_assertion_classes.json')['applicability']['default']=='REQUIRED'
bs=collections.defaultdict(list)
for b in bindings:bs[b['stratum_id']].append(b)
for s in coverage:
    d=strata[s['stratum_id']];group=sorted(bs[s['stratum_id']],key=lambda r:r['set_id'])
    assert d['count']==s['count']==len(group)
    assert d['set_ids_sha256']==s['set_ids_sha256']==jid([b['set_id'] for b in group])
    assert d['context_rows_sha256']==s['context_rows_sha256']==jid(group)
    assert all(b['assertion_condition']=='ALWAYS' for b in group)
    assert d['decision']=='REQUIRED'
bmap={b['set_id']:b for b in bindings}
applications=[]
for b in sorted(bindings,key=lambda r:r['set_id']):
    d=strata[b['stratum_id']];f=family[b['family']]
    row=dict(set_id=b['set_id'],stratum_id=b['stratum_id'],decision=d['decision'],
        reviewer_task=rv['reviewer_identity']['canonical_agent_task'],
        review_file_sha256=review_file_hash,review_sha256=rv['review_sha256'],
        review_decision_sha256=d['decision_sha256'],
        original_subject_context_sha256=b['original_subject_context_sha256'],
        source_cohort=b['source_cohort'],review_scope='PINNED_PACKET_OBLIGATION_RETENTION_ONLY',
        carrier_decision=f['finite_carrier_decision'],
        semantic_completeness_decision=f['semantic_completeness_decision'],
        semantic_membership='NOT_ASSESSED',counts_as_closed=False)
    row['application_sha256']=jid(row);applications.append(row)
def validate_apps(rs):
    assert len(rs)==len(bindings) and {r['set_id'] for r in rs}==set(bmap)
    for r in rs:
        b=bmap[r['set_id']];d=strata[b['stratum_id']];f=family[b['family']]
        assert r['stratum_id']==b['stratum_id'] and r['decision']==d['decision']
        assert r['review_decision_sha256']==d['decision_sha256']
        assert r['review_file_sha256']==review_file_hash and r['review_sha256']==rv['review_sha256']
        assert r['original_subject_context_sha256']==b['original_subject_context_sha256']
        assert r['source_cohort']==b['source_cohort']
        assert r['carrier_decision']==f['finite_carrier_decision']
        assert r['semantic_completeness_decision']==f['semantic_completeness_decision']=='DEFER'
        assert r['semantic_membership']=='NOT_ASSESSED' and r['counts_as_closed'] is False
        assert r['review_scope']=='PINNED_PACKET_OBLIGATION_RETENTION_ONLY'
        assert r['application_sha256']==jid({k:v for k,v in r.items() if k!='application_sha256'})
validate_apps(applications)
controls={}
def reject(name,rs):
    try:validate_apps(rs)
    except (AssertionError,KeyError):controls[name]='REJECTED'
    else:raise AssertionError(name)
reject('dropped_obligation',applications[1:])
for name,field,value in [
 ('false_not_applicable','decision','NOT_APPLICABLE'),
 ('wrong_review_stratum','stratum_id','absent'),
 ('semantic_truth_upgrade','semantic_membership','VERIFIED'),
 ('stale_subject_context','original_subject_context_sha256','0'*64),
 ('forged_review_file_hash','review_file_sha256','0'*64)]:
    changed=list(applications);changed[0]=dict(changed[0]);changed[0][field]=value
    changed[0]['application_sha256']=jid({k:v for k,v in changed[0].items() if k!='application_sha256'})
    reject(name,changed)
with (out/'applicability_decisions.jsonl').open('w',encoding='utf-8',newline='\n') as f:
    for r in applications:f.write(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n')
# A current-source check is a separate epoch. It cannot rebind the historical decisions.
epoch=datetime.now(timezone.utc).isoformat();drift=[]
for f in load(out/'source_manifest.json')['source_files']:
    p=root/f['path'];current=sha(p.read_bytes()) if p.is_file() else None
    if current!=f['sha256']:drift.append(dict(path=f['path'],packet_sha256=f['sha256'],observed_current_sha256=current))
print(json.dumps(dict(result='PASS',review_file_sha256=review_file_hash,canonical_review_sha256=rv['review_sha256'],
 family_decisions=len(family),stratum_decisions=len(strata),retained_collections=len(applications),
 applicability_counts=dict(collections.Counter(r['decision'] for r in applications)),
 carrier_counts=dict(collections.Counter(d['finite_carrier_decision'] for d in family.values())),
 semantic_completeness_counts=dict(collections.Counter(d['semantic_completeness_decision'] for d in family.values())),
 application_sha256=sha((out/'applicability_decisions.jsonl').read_bytes()),
 negative_controls=controls,current_source_check_started_at_utc=epoch,current_source_drift=drift,
 denominator_status='NOT_FROZEN',lookup_closure='UNMEASURED'),indent=2))

```


