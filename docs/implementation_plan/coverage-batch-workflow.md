# Coverage batch workflow

Applies to the user-authorized test organisation and coverage programme. This is
original project guidance informed by ECC's selective navigation and verification
loop, not an installation of ECC. Existing CLAUDE.md, canonical implementation,
account restrictions and construction protocol remain authoritative.

## Objective and evidence

Reach 100% executable statements and measurable branches in the reviewed active
first-party scope, with meaningful positive, negative and boundary assertions.
Keep Python, frontend and behavioral/instruction traceability results separate.
Zero missing statements and branches is the numerical acceptance test; a rounded
percentage is insufficient. Never narrow the denominator, add skips/exclusions,
or duplicate production calculations merely to increase the percentage.

The 513-case offline profile measured only 11,890/178,834 configured statements.
It is a subset baseline, not a measurement of all existing tests. Before spending
more batches closing isolated package gaps, measure broader existing safe tests
and identify failures, missing prerequisites and uncovered subsystems. Preserve
known failures as diagnostics and keep the curated governance gate distinct.

## Engineering loop

1. Plan one subsystem batch: source paths, contracts, relevant tests, dependencies,
   expected coverage gain and completion checks. Validate its impact manifest
   before repository edits. Use existing ownership and canonical calculations.
2. Test the existing relevant cohort first. For broad discovery, collect once,
   record collection errors, classify execution requirements, then run safe groups
   with bounded timeouts. Keep live broker/network, real capital, owner-gated,
   artifact-dependent and archived tests in explicit prerequisite groups. An
   unmarked test is not automatically safe: inspect fixtures and call sites.
3. Implement a coherent behavior batch. Prefer parametrized boundary and error
   cases that exercise actual contracts; preserve independent oracles. Keep
   production, analysis and test-harness responsibilities distinct. Do not merge
   independent validation math into production just to remove duplication.
4. Review the diff against its contract and unchanged baseline tests. Check that
   new assertions detect wrong decisions, not just code execution. Use an
   independently scoped review pass for critical behavior. Delegation follows
   current user authorization and host rules; this document does not grant it.
5. Verify once per completed batch: affected tests, statement and branch reports,
   required governance checks, input stability and diff ownership. Repeat only
   after new changes, failures or unresolved concerns. Execute an integration
   union at a subsystem milestone; preserve failing results with their coverage.
6. Remember a compact checkpoint and update the HTML tracker: exact scope,
   before/after counts, failure signatures, artifacts, unresolved prerequisites
   and next batch. Avoid recounting full history in every turn.
7. Improve based on measured wall time, newly covered statements/branches and
   repeated setup cost. Record token use only when available from the host; do
   not invent savings, throughput or completion dates.

## Efficiency and concurrency

- Load only the source, contract, fixtures and workflow needed for the batch.
  Keep logs and coverage JSON in artifacts; display failure summaries and counts.
- Select work by behavioral risk and expected coverage gain per execution cost.
  The largest static gap is a backlog signal, not proof of highest business risk.
- Use collection membership and per-test coverage contexts where useful to find
  existing consumers before generating tests. No automatic filename-only owner.
- Reuse evidence only when code, tests, configuration, instrumentation, command,
  relevant data/artifact identity and execution environment match. Reused evidence
  stays labelled; otherwise rerun. Prior failure checkpoints should prevent
  repeated expensive setup without a changed prerequisite.
- Keep owned files disjoint across active workers and use isolated worktrees if
  agents are authorized. Multiple agents must not commit through a shared index.
  More agents can increase aggregate tokens; benchmark a small pilot first.
- Test-process parallelism requires verified fixture/state isolation. No blanket
  pytest worker switch for broker, replay, shared output or database fixtures.
- Do not install a full agent catalogue or assume Claude hooks/slash commands
  execute in Codex. Add only a demonstrated missing capability, pinned and reviewed.

## Batch result contract

Each result records: source inventory and hashes; test selection and counts;
command/environment/data identities; passed/failed/skipped/errors; covered/total
statements and branches; exclusions and unreported files; elapsed time; freshness;
review and governance status; next action. Treat stable successful execution,
coverage completeness and governance completion as separate facts.

The local tracker and work queue live in the user's external validation output
directory. A queue derived from an old coverage report is historical planning
evidence. It cannot establish that current working-tree tests pass or measure
the coverage of tests that were not executed.

## Upstream review

Reviewed ECC commit `3f14a103a8694e51c1df9a806217a6d0b5f7a6f7`:

- [Codex navigation](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/docs/CODEX-NAVIGATION-GUIDE.md)
- [Verification loop](https://github.com/affaan-m/ECC/blob/3f14a103a8694e51c1df9a806217a6d0b5f7a6f7/skills/verification-loop/SKILL.md)

The upstream verification example uses an 80% minimum and generic build/type/lint
commands. This project retains its user's 100% target, installed tooling and
mandatory semantic/governance checks. No upstream installer, runtime code,
hooks, roles or skills were installed by this workflow change.
