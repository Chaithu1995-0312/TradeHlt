"""SBR measurement conformance seal: admitted exposed replay plus synthetic mutations, never forward candles."""
from __future__ import annotations
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import jsonschema

from governance.measurement_result_log import build_result_line,append_measurement_result,audit_instance,lines_for_contract
from research.short_break_retest import frozen_package,sha256
from research.short_break_retest_development import fingerprint,SOURCES
from research.measurement.mt00 import run_mt00,Probe,_verdict
from research.measurement.sbr_fixtures import collect_witness
from research.measurement.sbr_probes import probe_result,mutation_coverage

CONTRACT_ID="MC-SBR-XAUUSD-M15-EXEC-V1"
CONTRACT_REL="configs/research/measurement_contracts/instances/"+CONTRACT_ID+".json"
EVIDENCE_REL="docs/analysis/evidence/sbr-measurement-2026-10-13"
MEASUREMENT_SOURCES=(
    "src/research/measurement/sbr_validation.py","src/research/measurement/sbr_fixtures.py",
    "src/research/measurement/sbr_probes.py","src/research/measurement/sbr_seal.py",
    "src/research/measurement/mt00.py","src/governance/measurement_result_log.py")


def dump(path,body):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes((json.dumps(body,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())


def norm_hash(raw):
    return hashlib.sha256(raw.replace(b"\r\n",b"\n")).hexdigest()


def committed_source_binding(root):
    root=Path(root)
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()
    hashes={}
    for name in (*SOURCES,*MEASUREMENT_SOURCES):
        raw=(root/name).read_bytes()
        committed=subprocess.check_output(["git","show",commit+":"+name],cwd=root)
        if norm_hash(raw)!=norm_hash(committed):
            raise ValueError("source not committed at sealed code revision: "+name)
        hashes[name]=norm_hash(raw)
    spec,plan=frozen_package(root)
    return {"code_commit":commit,"source_sha256":hashes,"hash_basis":"CRLF normalized to LF",
        "freeze_sha256":sha256(root/"docs/research/short-break-retest-v1/freeze.json"),
        "specification_sha256":plan["specification_sha256"],
        "validation_plan_sha256":sha256(root/"docs/research/short-break-retest-v1/validation-plan.json"),
        "matrix_sha256":sha256(root/"docs/governance/e_mt_01_adversarial_mutation_matrix.json"),
        "schema_sha256":sha256(root/"docs/governance/measurement_contract.schema.json")}


def population_fingerprint(doc,w,binding,spec,plan):
    keys=doc["population"]["population_hash_inputs"]
    records=[]
    for case,r in enumerate(w["examples"]+[w["stop"]]):
        for t in r["trades"]:
            row=dict(strategy_id=spec["strategy_id"]+":"+r["arm"],
                specification_sha256=plan["specification_sha256"],
                validation_plan_sha256=binding["validation_plan_sha256"],
                corpus_sha256=fingerprint({"synthetic_case":case,"entry_bid":t["entry_bid"],
                                          "exit_fill":t["exit_fill"]}),
                code_commit=binding["code_commit"],account_id=r["account"],
                cost_scenario_id=r["cost_scenario"],fold_id="CONFORMANCE_SYNTHETIC",
                H4_reference_timestamp=t["parent_at"],break_timestamp=t["break_at"],
                decision_available_at=t["decision_available_at"],fill_at=t["entry_at"],
                side=t["direction"],terminal_status=t["reason"])
            records.append({k:row[k] for k in keys})
    payload={"population_hash_inputs":keys,"primary_rows":[],"conformance_rows":records}
    digest=fingerprint(payload)
    mutations={}
    for key in keys:
        dirty=deepcopy(payload)
        dirty["conformance_rows"][0][key]=str(dirty["conformance_rows"][0][key])+":tampered"
        mutations[key]=fingerprint(dirty)!=digest
    if not all(mutations.values()):
        raise ValueError("population key omitted from digest")
    return {**payload,"sha256":digest,"composition_mutations":mutations,
        "primary_scope":"Reserved forward population unobserved; synthetic rows never count as OOS trades",
        "development_filled_rows":0,"conformance_n":len(records)}


def validate_frozen_contract(root,doc):
    frozen=json.loads((Path(root)/"docs/research/short-break-retest-v1/measurement-contract.json").read_text())
    for surface in ("population","features","labels","splits","metrics"):
        if doc[surface]!=frozen[surface]:
            raise ValueError("frozen measurement surface changed: "+surface)
    for surface in ("costs","exits"):
        before={k:v for k,v in frozen[surface].items() if k!="code_entrypoint"}
        after={k:v for k,v in doc[surface].items() if k!="code_entrypoint"}
        if before!=after: raise ValueError("frozen cost/exit rules changed: "+surface)


def verify_seal(root):
    root=Path(root)
    doc=json.loads((root/CONTRACT_REL).read_text())
    validate_frozen_contract(root,doc)
    jsonschema.validate(doc,json.loads((root/"docs/governance/measurement_contract.schema.json").read_text()))
    seal=json.loads((root/EVIDENCE_REL/"seal.json").read_text())
    if seal["status"]!="SEALED_CONFORMANCE" or doc["trust_status"]["mt00"]!="PASS" or doc[
            "trust_status"]["mt01_matrix_coverage"]!="COMPLETE":
        raise ValueError("measurement seal not complete")
    for rel,digest in seal["artifact_hashes"].items():
        if sha256(root/rel)!=digest:
            raise ValueError("sealed artifact hash drift: "+rel)
    binding=json.loads((root/EVIDENCE_REL/"source_binding.json").read_text())
    for name,digest in binding["source_sha256"].items():
        raw=(root/name).read_bytes()
        committed=subprocess.check_output(["git","show",binding["code_commit"]+":"+name],cwd=root)
        if norm_hash(raw)!=digest or norm_hash(committed)!=digest:
            raise ValueError("sealed source/commit drift: "+name)
    frozen_package(root)
    if sha256(root/"docs/governance/e_mt_01_adversarial_mutation_matrix.json")!=binding["matrix_sha256"]:
        raise ValueError("matrix drift")
    fp=json.loads((root/EVIDENCE_REL/"population_fingerprint.json").read_text())
    payload={k:fp[k] for k in ("population_hash_inputs","primary_rows","conformance_rows")}
    if fingerprint(payload)!=fp["sha256"]:
        raise ValueError("population digest composition drift")
    mt00=json.loads((root/EVIDENCE_REL/"mt00.json").read_text())
    mt01=json.loads((root/EVIDENCE_REL/"mt01.json").read_text())
    if mt00["status"]!="PASS" or mt00["failing_probes"] or mt00["inconclusive_probes"]:
        raise ValueError("unclean measurement probes")
    matrix=json.loads((root/"docs/governance/e_mt_01_adversarial_mutation_matrix.json").read_text())
    expected={(c["id"],s["seed_id"],s["detector_probe"]) for c in matrix["failure_classes"]
              for s in c["seeded_defects"]}
    actual={(r["failure_class"],r["seed_id"],r["detector_probe"]) for r in mt01["coverage"]}
    if actual!=expected or any(r["clean"]["outcome"]!="PASS" or r["mutant"]["outcome"]!="FAIL"
                              for r in mt01["coverage"]):
        raise ValueError("incomplete or dishonest mutation coverage")
    audit=audit_instance(root/CONTRACT_REL,root)
    if not audit["ok"]:
        raise ValueError("result-log binding failed: "+str(audit["problems"]))
    line=lines_for_contract(CONTRACT_ID,root/"configs/research/measurement_result_log.jsonl")[-1]
    for rel,digest in line["artifact_hashes"].items():
        if sha256(root/rel)!=digest:
            raise ValueError("result-log extra-artifact hash drift: "+rel)
    if doc["trust_status"]["economic_claims_allowed"] or doc["authority"]["economic_admissible"]:
        raise ValueError("conformance seal cannot grant an unobserved economic verdict")
    return {"mt00":"PASS","mt01_matrix_coverage":"COMPLETE","classes":len(matrix["failure_classes"]),
            "forward_result":"UNTESTED","economic_claims_allowed":False,
            "source_commit":binding["code_commit"],"artifact_binding":"PASS"}


def build_seal(root,output):
    root,output=Path(root).resolve(),Path(output).resolve()
    folder=root/EVIDENCE_REL
    if (folder/"seal.json").exists():
        raise ValueError("seal already exists; verify it, never overwrite a used seal")
    if output.exists() and any(output.iterdir()):
        raise ValueError("measurement output must be fresh")
    spec,plan=frozen_package(root)
    binding=committed_source_binding(root)
    path=root/CONTRACT_REL
    doc=json.loads(path.read_text())
    validate_frozen_contract(root,doc)
    if doc["trust_status"]["mt00"]!="UNRUN":
        raise ValueError("contract already used")
    doc["pipeline_identity"]["config_version_source"]=(
        "Frozen SBR preregistration; exact executable code commit="+binding["code_commit"]
        +"; full hashes in feature_parity/source_binding; ACTIVE_VERSION is only ingestion authority")
    # Non-path metadata lives in the source/population reports. The existing
    # result-log auditor treats every nonempty evidence_artifacts item as a path.
    doc["evidence_artifacts"]["code_commit"]=None
    doc["evidence_artifacts"]["data_snapshot_ids"]=[]
    dump(path,doc)
    jsonschema.validate(doc,json.loads((root/"docs/governance/measurement_contract.schema.json").read_text()))
    w=collect_witness(root,spec,plan,doc,output)
    matrix=json.loads((root/"docs/governance/e_mt_01_adversarial_mutation_matrix.json").read_text())
    coverage=mutation_coverage(matrix,w,spec,plan,root,output/"mutants")
    unique=sorted({seed["detector_probe"] for c in matrix["failure_classes"] for seed in c["seeded_defects"]})
    clean=[probe_result(p,w,spec,plan) for p in unique]
    dump(folder/"source_binding.json",binding)
    fp=population_fingerprint(doc,w,binding,spec,plan)
    dump(folder/"population_fingerprint.json",fp)
    dump(folder/"feature_parity.json",dict(status="PASS" if all(
        p["outcome"]=="PASS" for p in clean if p["probe_id"].startswith("PROBE-FEAT")) else "FAIL",
        expected=w["expected_features"],emitted=w["emitted_features"],name_binding=w["binding"],
        pit=w["pit"],source_binding=EVIDENCE_REL+"/source_binding.json"))
    dump(folder/"cashflow_rederive.json",dict(authority=w["source_authority"],
        fills=w["fills"],label_values=w["label_values"],stop=w["stop"]["trades"],
        conformance_examples=w["examples"],note="Synthetic fixtures; development has zero fills; no forward labels"))
    dump(folder/"cost_exit_fixtures.json",dict(trade_examples=[r["trades"] for r in w["examples"]],
        stop=w["stop"]["trades"],declared_costs=plan["cost_scenarios"],calls=w["call_counts"]))
    dump(folder/"split_manifest.json",dict(folds=plan["forward"]["folds"],
        synthetic_horizon_checks=w["intervals"],embargo_samples=w["embargo_samples"],
        warmup_bars=200,actual_forward_folds_run=0,forward_data="NOT_READ"))
    dump(folder/"metrics.json",dict(positive_counterfactual=w["positive_gate"],
        negative_counterfactual=w["negative_gate"],insufficient_counterfactual=w["insufficient_gate"],
        actual_forward=w["no_data_gate"],development=w["development"],
        caution="All nonzero forward-shaped metric books are synthetic gate tests, not market data"))
    dump(folder/"mt01.json",coverage)
    generic=run_mt00(path,root)
    resolutions={
        "E1-05-FINGERPRINT-DIGEST-COMPOSITION":all(fp["composition_mutations"].values()),
        "E2-04-METRIC-GATE-TRACE":w["positive_gate"]["status"]=="SUPPORTED"
            and w["negative_gate"]["status"]=="HARMFUL"
            and w["insufficient_gate"]["status"]=="INSUFFICIENT",
        "E2-02-OUT-OF-PATH-NOT-IMPORTED":probe_result(
            "PROBE-PIPE-CALL-REACHABILITY",w,spec,plan)["outcome"]=="PASS"}
    resolved=[]
    for p in generic.probes:
        if p.outcome=="INCONCLUSIVE" and p.probe_id in resolutions:
            resolved.append(Probe(p.probe_id,p.stage,"PASS" if resolutions[p.probe_id] else "FAIL",
                "Resolved by SBR execution/re-derivation; original limit preserved in generic_report",
                EVIDENCE_REL+("/population_fingerprint.json" if p.probe_id.startswith("E1") else "/metrics.json")))
        else:resolved.append(p)
    resolved.extend(Probe(p["probe_id"],"E2",p["outcome"],p["witness"],"executed SBR witness") for p in clean)
    outcome=_verdict(resolved)
    report={"status":outcome,"contract_id":CONTRACT_ID,"generic_report":generic.as_dict(),
        "probes":[p.as_dict() for p in resolved],
        "failing_probes":[p.probe_id for p in resolved if p.outcome=="FAIL"],
        "inconclusive_probes":[p.probe_id for p in resolved if p.outcome=="INCONCLUSIVE"],
        "scope":"Executed SBR conformance, not a forward strategy outcome"}
    dump(folder/"mt00.json",report)
    dump(output/"mt00.json",report)
    dump(output/"mt01.json",coverage)
    if outcome!="PASS" or coverage["status"]!="COMPLETE":
        raise RuntimeError("measurement not sealed: see mt00/mt01 reports")
    doc["trust_status"].update(mt00="PASS",mt01_matrix_coverage="COMPLETE",economic_claims_allowed=False)
    doc["trust_status"]["failing_probes"]=[]
    doc["trust_status"]["open_risks_non_blocking"]=[
        "Conformance seal only; forward data/clock admissions not yet available, primary sample untested.",
        "Declared Bid/Ask/slippage/current swap proxies; no actual-fill or historical funding guarantee."]
    dump(path,doc)
    jsonschema.validate(doc,json.loads((root/"docs/governance/measurement_contract.schema.json").read_text()))
    paths=[CONTRACT_REL]+[EVIDENCE_REL+"/"+name+".json" for name in (
        "population_fingerprint","feature_parity","cashflow_rederive","cost_exit_fixtures",
        "split_manifest","metrics","mt00","mt01","source_binding")]
    hashes={rel:sha256(root/rel) for rel in paths}
    dump(folder/"seal.json",dict(status="SEALED_CONFORMANCE",artifact_hashes=hashes,
        measurement_trust="PASS/COMPLETE",forward_outcome="UNTESTED",economic_claims_allowed=False,
        reason="Completes measurement machinery; no filled primary forward sample or economic verdict"))
    hashes[EVIDENCE_REL+"/seal.json"]=sha256(folder/"seal.json")
    before=(root/"configs/research/measurement_result_log.jsonl").read_bytes()
    now=datetime.now(timezone.utc).isoformat()
    line=build_result_line(timestamp=now,contract_id=CONTRACT_ID,run_id=now+"-SBR-CONFORMANCE",
        trust_mt00="PASS",trust_mt01_matrix_coverage="COMPLETE",artifact_hashes=hashes,
        declared_artifacts_exist=True,l5_basis=None,ontology_ids=["SEM-040"],
        notes="Executed SBR-specific E-MT-00 plus27/27 adapted E-MT-01 classes. Source commit="
            +binding["code_commit"]+". Conformance only; forward population UNTESTED; no profitability authority.")
    append_measurement_result(line,root/"configs/research/measurement_result_log.jsonl")
    if not (root/"configs/research/measurement_result_log.jsonl").read_bytes().startswith(before):
        raise RuntimeError("append-only log prefix changed")
    result=verify_seal(root)
    print(json.dumps(result,indent=2))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[3]
    if args.verify:
        print(json.dumps(verify_seal(root),indent=2))
    elif args.output:
        build_seal(root,args.output)
    else:
        parser.error("choose --verify or --output <fresh-directory>")


if __name__=="__main__":
    main()
