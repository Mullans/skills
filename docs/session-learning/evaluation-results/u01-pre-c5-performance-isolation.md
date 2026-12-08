# U01 — pre-C5 performance-isolation assessment

## Decision

No measurement checkpoint is required before C5. The independent read-only assessment found no already implemented cost that would become unreliably separable after integration. This is a scheduling decision, not performance acceptance or evidence of no slowdown.

The assessed runtime is `4294fb6166b604c3fff492a5d42234bba703ca92`. Parent independently verified HEAD and that the committed tree retains the publication, owned-execution, preparation and benchmark test/runner paths below. The assessor inspected callsites, complete fixture/producer chains and frozen benchmark boundaries without running imports, tests, probes or measurements. Test-suite elapsed durations are not benchmark samples.

## Preserved boundaries and reconstructible inputs

Runtime paths below are under `plugins/mullans-productivity/skills/session-learning/scripts/`; fixture paths are under `tests/session-learning/`.

| Boundary | Evidence supporting later isolation |
| --- | --- |
| Frequent routing/readiness/discovery/retrieval: engine `store_path`, `user_store_ready`, `find_learning_root`, `handle_hook_event` | Existing frozen hook runner reconstructs project/local/mixed layouts and lifecycle state. Retain final paired hook acceptance; setup and readiness publication stay outside event timing. |
| Explicit C1 preparation/authority: coordinator `prepare_job`, `inspect_job`, authority readers | `test_user_store_coordinator.py` creates independent external authorization and disposable synthetic plans/home/project/source trees. Archived preparation-only APIs remain available. |
| C3a closed preparation: import `_prepare_domain(..., baseline=...)` | `test_user_store_preparation.py` supplies complete original bytes/context and forbids fallback filesystem reads. Derivation can be measured separately from baseline capture and whole maintenance. |
| C2 transition/world validation: migrate `_validate_transition`, `_validate_transition_world` | `test_user_store_transitions.py` reconstructs original and committed-prefix states. Full original-baseline derivation and fresh source/world validation remain independently callable. |
| Read-only C3b: import `_prepare_transition_domain` | `test_user_store_transition_import.py` retains real C1/C2 setup. Later measurement needs a maintenance-specific runner, not an assumption that the hook runner covers this API. |
| Guarded core, checked locks/callback, prearm codec, owned scaffolds/world proof | Dedicated guarded/prearm/owned tests reconstruct directories, preimages and live owning contexts. Actual FD/inode values are generated and pinned during setup; no currently open descriptor must survive until measurement. Contention would require a separately controlled contender workload. |
| First-USER publisher: import `_publish_transition_domain` | `test_user_store_transition_publication.py` and its module-qualified producer helpers retain pristine C1 and exact 17-MiB raw-plan construction. The committed API can still exercise published-unrecorded independently of future completion bookkeeping. Restore pristine input state before every publication; retries are not first-publication measurements. |

The synthetic chain includes `test_user_store_import.py`, `test_user_store_current_links.py` and `test_user_store_owned_execution.py`, reaching synthetic lesson/evidence factories and actual isolated producer CLIs. No required live-home private history, current-only cache, unpreserved workload or ephemeral lock state was identified for these boundaries.

Recreate sources and generate plans, authorization, job IDs, raw digests and inode bindings at the restored location. Copying an old prepared job into a different tree is not an equivalent fixture. Archive complete runtime modules, snapshot-relative loaders AND the collaborating maintenance fixture chain. Git history alone would not establish this reconstructibility.

## Hot path versus explicit maintenance

The assessor traced the actual Node launcher to engine `hook` (`bin/session-learning-hook.js:129–133`) and the engine's hook/routing/readiness/retrieval paths. The coordinator/import/planner modules are not imported by those hook paths; their full inventories and transaction work are explicit maintenance, not scans performed on each hook. Shared-engine changes can still affect cold parsing/import costs, so final cold screening remains relevant.

Useful source anchors at the assessed runtime: engine routing/readiness `:355–411,2862–2901`, retrieval/hook `:3603–3701,3825–3849`; migrate validation `:1366–1449`; core guarded entry `:1320–1369`; coordinator owning/world checks `:1290–1519`; import publisher `:781–871`.

## What remains necessary later

The frozen runner `tools/session-learning/benchmark_user_store.py` and `test_user_store_benchmark.py` remain unchanged from `ee3a8275ddeb3e8e4647cceb6a817114188a8252`. They time `handle_hook_event`; fixture initialization, seeding and rebuilds are outside the clocks (`benchmark_user_store.py:415–475,495–547`). They do not benchmark the new maintenance APIs, and their archived fixture subset is not the complete maintenance producer chain.

If maintenance attribution becomes necessary, use a small separate runner with archived factories and complete snapshots: absent/existing destinations, ordinary/large raw plans, retained records/context and genuine producer-backed associations. Keep setup and observation wrappers outside timing. The 17-MiB whitespace plan is a protocol-size stress fixture, not evidence of representative large-store performance. No general new framework or intermediate timing collection is justified now.

Use separate persistent processes for each runtime: `_extensions()` caches a helper under a fixed module name. Preserve complete snapshot-relative loading and equivalent effective inputs rather than mixing archived engine and current helpers.

## Final gates remain open

No U01 baseline/baseline noise or acceptance samples were collected by this assessment. Frozen baseline `84ecd483fac30e8204264d4e73fb2f6f404a29f5`, tool and method remain immutable. Final U01 acceptance still requires preceding fresh noise, separate persistent workers, paired warm batches, the existing repeatable-regression rule and bounded extension, plus descriptive cold screening. This scheduling decision changes none of those criteria.
