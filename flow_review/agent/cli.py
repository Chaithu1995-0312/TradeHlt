"""EPIC-86 Codex harness CLI (thin wrapper over harness.py / pipeline.py).

  queue-review [--tier A] [--limit N]    one REVIEW task per packet that still has unreviewed flows
  queue-tests  [--tier A] [--chunk 8]    TEST tasks for Medium+ rows without a failing test
  queue-implement                         IMPLEMENT tasks for approvals.jsonl entries only
  approve --bug FR-107 --message "<the user's words>" --paths p1 p2 --target t1 --regression r1
                                          record the user's approval (run ONLY after the user approved that bug)
  run [--types REVIEW TEST] [--max N] [--loop]
  status                                  counts computed from files only
  verify                                  event chain + every stored result re-validated against its schema
"""
import argparse
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import harness as H  # noqa: E402
import pipeline as P  # noqa: E402


def status(ctx) -> dict:
    events = H.read_events(ctx)
    tasks = H.list_tasks(ctx)
    by = collections.Counter((t["type"], H.task_state(ctx, t["id"], events)) for t in tasks)
    untested = {}
    with_test = fixed = 0
    for prefix, rel in ctx.cfg["bug_files"].items():
        rows = H.read_jsonl(ctx.repo / rel)
        untested[prefix] = sum(1 for r in rows if H.is_open_medium_plus(ctx, r) and not r.get("codex_test"))
        with_test += sum(1 for r in rows if r.get("codex_test"))
        fixed += sum(1 for r in rows if str(r.get("fix_status") or "").upper().startswith("FIXED"))
    return {"tasks": len(tasks), "by_type_state": {f"{a}:{b}": n for (a, b), n in sorted(by.items())},
            "results": len([p for p in ctx.results.glob("T-*.json") if re.fullmatch(r"T-[A-Z]+-\d{4}\.json", p.name)]), "events": len(events),
            "chain_problems": H.verify_events(ctx), "untested_medium_plus": untested, "rows_with_test": with_test,
            "rows_fixed": fixed}


def verify(ctx) -> list[str]:
    problems = H.verify_events(ctx)
    for p in sorted(ctx.results.glob("T-*.json")):
        if not re.fullmatch(r"T-[A-Z]+-\d{4}\.json", p.name):    # skip <id>.patches.json and similar artifacts
            continue
        tid = p.stem
        try:
            task = H.load_task(ctx, tid)
            H.validate(ctx, json.loads(p.read_text(encoding="utf-8")), H.RESULT_SCHEMA[task["type"]])
        except Exception as exc:  # report every problem, stop at none
            problems.append(f"{tid}: {exc}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("queue-review"); q.add_argument("--tier"); q.add_argument("--limit", type=int, default=10 ** 6)
    q = sub.add_parser("queue-tests"); q.add_argument("--tier"); q.add_argument("--chunk", type=int, default=8)
    q.add_argument("--limit", type=int, default=10 ** 6)
    sub.add_parser("queue-implement")
    q = sub.add_parser("approve"); q.add_argument("--bug", required=True); q.add_argument("--message", required=True)
    q.add_argument("--paths", nargs="+", required=True); q.add_argument("--target", nargs="+", required=True)
    q.add_argument("--regression", nargs="*", default=[])
    q = sub.add_parser("run"); q.add_argument("--types", nargs="+", default=["REVIEW", "TEST", "IMPLEMENT"])
    q.add_argument("--max", type=int, default=10 ** 6); q.add_argument("--loop", action="store_true")
    q = sub.add_parser("requeue"); q.add_argument("task_id")
    sub.add_parser("status"); sub.add_parser("verify")
    a = ap.parse_args(argv)
    ctx = H.Ctx(cfg=H.load_config()).ensure()
    if a.cmd == "queue-review":
        made = P.queue_review(ctx, tier=a.tier, limit=a.limit)
        print(f"{len(made)} REVIEW task(s) created")
    elif a.cmd == "queue-tests":
        made = P.queue_tests(ctx, tier=a.tier, chunk=a.chunk, limit=a.limit)
        print(f"{len(made)} TEST task(s) created covering {sum(len(t['bug_ids']) for t in made)} rows")
    elif a.cmd == "queue-implement":
        made = P.queue_implement(ctx)
        print(f"{len(made)} IMPLEMENT task(s) created")
    elif a.cmd == "approve":
        rec = P.record_approval(ctx, a.bug, a.message, a.paths, a.target, a.regression)
        print(f"approval recorded for {rec['bug_id']} ({rec['date']})")
    elif a.cmd == "run":
        done = P.run_pending(ctx, set(a.types), max_tasks=a.max, loop=a.loop)
        print(f"{len(done)} task run(s)")
    elif a.cmd == "requeue":
        t = P.requeue(ctx, a.task_id)
        print(f"requeued {a.task_id} as {t['id']}")
    elif a.cmd == "status":
        print(json.dumps(status(ctx), indent=1))
    elif a.cmd == "verify":
        problems = verify(ctx)
        print("OK" if not problems else "\n".join(problems))
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
