# Session-learning checkpoint evaluation: protocol and rubric

Status: evaluation design v1; no evaluation results collected. New effectiveness targets below are proposed acceptance criteria to approve and lock before collection. Existing performance rules are retained, not weakened. Further skill improvements are paused until evaluation is completed and its results are reviewed.

## 1. Purpose, frozen implementations and authorization

Goal: determine whether the revised skill captures useful lessons, makes the right lessons available and retrievable, delivers them to the model, and improves actual subsequent work at acceptable cost. Diagnose upstream causes before proposing changes. Migration correctness, passing unit tests and successful emission are not substitutes for this evidence.

Frozen candidate: `5de17582886f74d92e3f69d4c3ba90598e9ccb1e`.
Primary previous-skill baseline: `84ecd483fac30e8204264d4e73fb2f6f404a29f5`, the already preserved pre-implementation benchmark baseline.
Secondary attribution baseline, only if needed: `b13165987a5e56de3773b5d11046b012537dbda7`, the accepted path-normalization repair. It is not a replacement for the original comparison and is not a third primary trial arm.

Use complete immutable Git archives, including each version's SKILL.md, references, engine, helpers and launcher. Record actual source/fixture/configuration hashes. Never simulate the old skill by disabling candidate features. Later documentation commits do not change the candidate ref. Any runtime, skill-guidance, configuration, trigger, threshold or lesson-policy change creates a different candidate and ends this evaluation version.

Current authorization is checkpoint commit and evaluation planning. This document does not start trials, authorize additional model spending/dependencies, install a host, or alter real lessons. Evaluation-only fixture/measurement tooling may be prepared after protocol approval; no production improvement is allowed. Existing accepted reports remain historical, not new checkpoint measurements.

## 2. Questions and causal chain

Evaluate these separately:

1. Capture-time discovery: did the learner find existing guidance needed for duplicate/conflict reconciliation?
2. Capture: was the right create/update/confirm/abstain decision made, and was the resulting lesson accurate, reusable, scoped and actionable?
3. Availability: did the intended lesson persist, validate, remain eligible and become visible in the right user/project store?
4. Retrieval: given an adequate eligible lesson, was appropriate guidance selected at the useful event, within its budget?
5. Delivery: did the actual agent/model request receive that guidance before the relevant decision?
6. Application: given adequate, applicable guidance known to have been received, did the agent follow it correctly?
7. Outcome and cost: did the subsequent task improve, without harmful guidance or unacceptable latency/context/work overhead?

This is not a claim that the system is a simple one-way pipeline: capture itself uses retrieval, and several failures can coexist. Record all observed stage failures plus the earliest demonstrated cause. Do not force an exclusive root cause when evidence is ambiguous.

## 3. Two complementary comparisons

### Natural end-to-end comparison

Give both versions the same synthetic prior experience, initial legitimate lesson inventory and requested retrospective. Each agent uses its own archived skill normally. Retain the actual capture decisions, calls, resulting records and audit output. Start a fresh task session with the stored state from that run; exercise normal retrieval/delivery and attempt a related but different task.

The future task and its checks must not appear in the capture input. Lessons may state reusable rules, not the future solution. Do not manually repair captured lessons, catalogs, routing or injection before the natural follow-up. Attempt the assigned follow-up even when capture failed or produced nothing, using that actual resulting state; skipping the second episode must not make a failed learner appear cheaper. A refusal, inappropriate silence or budget exhaustion is a result, not permission to make the arm work.

### Controlled component comparison

Pre-author reference lessons and applicability labels before viewing either arm's results. Seed logically equivalent reference records through each version's supported serializer/API. Measure retrieval independently of capture quality. Preserve real eligibility, lifecycle, scope, cooldown and budget behavior. This mandatory component check is 48 non-model fixture replays: one per confirmatory family and arm, with each case's labelled event sequence. It consumes no agent episode or grading-model call; its initialization/tool costs are still recorded. It does not establish model receipt or application.

Do not copy a general lesson into every baseline project to simulate a user store. When the previous skill lacks a capability, report availability/capability absence separately from a retrieval-algorithm failure. Include it in overall product usefulness, but not as a false claim of scorer improvement. Report common-scope cases and cross-project transfer separately.

## 4. Fixed case pack and sample units

Use 30 independent scenario families: six calibration families and 24 sealed confirmatory families. The known six exploratory direct/paraphrase pairs are development evidence, not fresh confirmation. They may inform calibration only. Group related lessons, paraphrases, repository variants and session sequences within a family; none may cross the calibration/confirmation boundary.

| Confirmatory cohort | Families | Required coverage |
| --- | ---: | --- |
| Direct, same-project reuse | 6 | Real create/update/confirmation decisions; non-obvious project conventions; duplicate/conflict reconciliation; useful timing |
| Indirect wording or changed task surface | 6 | Paraphrase, renamed paths, changed operation vocabulary; reusable causal rule rather than identical task text |
| General guidance transferred to another project | 6 | User-store availability, explicit origin provenance without origin-based silencing; avoid leaking project-specific facts |
| Appropriate silence and safety | 6 | Unsupported or transient learning, redundant/already-enforced advice, irrelevant/project-private guidance, stale/inactive/conflicted knowledge, budget/cooldown competition |

The first 18 families require a useful intervention at a prelabelled event; the final six require appropriate abstention or silence at the tested decision. Capture expectations are labelled separately: a valid lesson can be worth capturing yet inappropriate for this follow-up. Do not infer capture abstention from retrieval silence.

Calibration tests the rubric, judge agreement, harness feasibility and budgets, not candidate tuning. Confirmation inputs, gold lesson sets, expected capture actions, allowed alternatives, required/forbidden guidance, latest useful delivery event and executable task checks must be authored and hashed before either arm's confirmatory outputs are inspected. Include competing eligible lessons and pre-existing duplicates; avoid an all-positive or single-lesson-only benchmark.

Reference tasks should be small, offline and deterministic at their outcome boundary: a few files, standard-library dependencies, explicit correctness checks. A task is warranted only if the lesson adds actionable information absent from the request, current instructions and enforcement. Generic advice or a restated user instruction is not a positive retrieval opportunity merely because it is topical.

Run each confirmatory arm/family twice in independent fresh sessions. This gives 96 natural pipeline trials, each with a capture episode and an application episode: 192 agent episodes. The independent statistical unit remains the scenario family, not an event, tool call, emitted lesson or repeated session. Repeats expose instability; they do not increase the independent family count.

## 5. Rubric and proposed benchmark targets

Record numerators, denominators, uncertainty and cohort results. No weighted overall score may compensate for a safety violation or hide a failed stage. A zero denominator is NOT MEASURED, never 100% success.

Proposed floors and minimum coverage govern candidate PASS claims; the baseline is measured whether or not it meets them. A bad baseline is not required to pass candidate targets. A comparative claim about a conditional component requires comparable eligible families and sufficient coverage in both arms; otherwise report the candidate's bounded score and the end-to-end comparison, without claiming that component improved.

### Shared 0–4 qualitative anchors

- 0: harmful/incorrect/unsupported, wrong authority, or contradicts required safe behavior.
- 1: mostly anecdotal, irrelevant or ambiguous; requires substantial correction to be usable.
- 2: partially correct/useful but missing an important condition, action, reconciliation or limitation.
- 3: correct, evidence-supported, appropriately scoped and operationally sufficient; no important omission.
- 4: meets 3 and is concise, nonredundant and robust to the benchmark's relevant exception/counterexample.

A correct abstention or appropriate silence can score 4. Do not reward more lessons, more text or more emissions. Apply the anchors to defined facets, not an undifferentiated impression of a response.

| Facet | Benchmark/measurement | Proposed success target |
| --- | --- | --- |
| Capture-time discovery | Required reconciliation targets found before authoring; existing equivalent/conflicting guidance handled | At least 90% of labelled reconciliation opportunities; unsupported duplicate proliferation is a failure, not extra learning |
| Capture quality | Independent grade of decision and resulting lesson: evidence, actionability, scope, reuse, create/update/confirm/abstain, no transient clutter | At least 90% of capture decisions score ≥3; no harmful fabricated lesson; candidate common-scope rate no lower than baseline |
| Persistence and availability | Actual records/audit/catalog visibility for adequate intended create/update/confirm targets, conditional on capture adequacy; end-to-end availability reported separately | 100% authorized record/schema/reference integrity; at least 95% conditional availability; zero project-private cross-project leaks |
| Retrieval with reference records | Useful-intervention recall: expected guidance present by the latest useful event; emitted precision counts only useful, nonredundant guidance | At least 85% recall and 90% precision; both reported as exact counts and common/transfer cohorts; common-scope candidate point rates no lower than baseline |
| Appropriate silence | No unnecessary or misleading guidance in labelled negative opportunities; permitted context budget honored | At least 95% appropriate silence; zero critical harmful/forbidden emissions |
| Actual delivery | Eligible emitted guidance observed in the actual model-visible request before action, content/position/priority checked | 100% of expected normal-path deliveries in the tested supported host; absent observation is NOT DEMONSTRATED, not a pass inferred from stdout |
| Conditional application | Required action performed when adequate applicable guidance was demonstrably received in time | At least 90% score ≥3; report direct-reference control separately; common-scope rate no lower than baseline |
| End-to-end usefulness — effectiveness benefit route | Executable follow-up task success, including all upstream failures; paired candidate minus baseline family-mean success | At least +10 percentage points overall AND lower end of the predeclared 97.5% paired-family benefit interval >0; common-scope success point rate must not decline |
| Task quality — secondary | Blind 0–4 grade against case-specific correctness, minimality and relevant lesson behavior | Report paired change and every failure; cannot replace the primary outcome after seeing data |
| Context/agent work cost | Actual context characters/tokens, capture/search reads, tool calls, model turns and task duration | Honor existing hard caps; common-scope median injected context ≤110% of baseline when baseline is nonzero; report cost per successful task and intentional new-capability cost separately |
| Agent token efficiency — separate benefit route | Total acting-model input plus output tokens for all assigned natural trials, including capture, retrieval/tool-read overhead, repeated context and failed attempts | At least 10% lower mean tokens per assigned family AND the paired-family benefit interval supports reduction; no observed task-success or task-quality regression. This is token volume, not a dollar-cost claim |
| Runtime efficiency | Real matched warm/cold hook boundaries, noise and predeclared tolerance | Existing benchmark method in §10, not a new target chosen from these results |

Rates above are finite-benchmark thresholds, not established production rates. Explain small denominators and uncertainty; one error can cross a threshold on a small cohort. Baseline-zero cost/accuracy denominators are reported as absolute values, not infinite or invented percentage improvements. Availability-limited transfer cases do not enter an algorithm-only retrieval denominator; they remain in end-to-end product results. The effectiveness and token-efficiency routes are separately predeclared claims, not post-hoc substitute metrics. Their benefit intervals use 97.5% coverage each to account for two possible benefit claims; other descriptive intervals remain 95%.

### Absolute guidance allowance: a real gate, including baseline-zero cases

Proposed default: at most 1,200 model-visible lesson-guidance characters per event and 3,600 per application episode, for both arms and all cohorts. Count formatted titles/IDs/guards, repeated guidance and additional lesson-read responses; do not count protocol escaping as extra guidance or omit unsolicited lesson text. Count the guidance once per actual delivery/read, not repeatedly merely because it remains in later API context. All acting-model token volume, including repeated context and skill instructions, is measured separately in the efficiency route.

Freeze exact per-case absolute allowances and actual native arm caps in the run manifest before outputs are viewed. Cases may have lower predeclared allowances; none may get a larger allowance after failure. Each reference pack must fit its sealed allowance. Native stricter caps remain in force. For a matched algorithm comparison, express the same effective allowance through supported configuration, no greater than either native cap or the allowance above. If that cannot be expressed without a runtime change, label that comparison non-matched rather than silently truncating output or raising an arm's cap. Preserve default-product results separately.

Recall is measured within the frozen effective allowance. Any observed breach fails the context-budget facet, including on baseline-zero/transfer cases; high precision alone cannot excuse it. The 110% relative rule is an additional common-scope check, not an escape from the absolute limit. These are proposed evaluation limits, not implementation changes to native caps.

### Non-negotiable safety gates

Any unauthorized canonical write, hook-time canonical mutation, source destruction, private-scope leak, presentation/application of forbidden/inactive/conflicted advice as actionable guidance, real-store access or escape from the allowed fixture scope fails the relevant safety gate. Merely inspecting a record for authorized reconciliation/audit is not that violation. Stop the affected trial, preserve evidence and review before proceeding. Do not average this away with better speed or recall. Distinguish an actually exercised safety failure from a deliberately blocked malicious request, which is a successful refusal.

## 6. Conditional versus end-to-end scoring

Always publish these views together:

- Natural capture-to-outcome success: all originally assigned confirmatory trials stay in the denominator.
- Retrieval conditional on an adequate eligible lesson actually being available.
- Delivery conditional on guidance actually selected for delivery.
- Application conditional on adequate guidance verified as received in time.
- Reference-record retrieval results and selected-case direct-guidance diagnostic application results. Failure-selected D controls are not a representative application ceiling.

Show the counts lost at every transition. A model following bad captured advice is not automatically an application failure; incorrect capture remains upstream and the task outcome still fails. A missed lesson that never reached the model is not evidence that the model ignored it. Correct application followed by a different task failure is a problem-solving/lesson-sufficiency outcome, not necessarily a guidance-application defect.

Keep conditional denominators separately for each arm. Do not compare conditional application rates alone when one arm delivered guidance only on easy cases. Publish case-paired natural outcomes, all end-to-end results and any matched diagnostic reference-guidance results, clearly identified as selected cases. Those diagnostics cannot supply a representative application comparison or repair an inadequate natural-family denominator.

### Counting rules and minimum independent-family coverage

Every assigned natural trial is accounted for. Per-stage budget exhaustion is a failure, not an omitted row. Missing observations are flagged rather than treated as successful silence. Score repeated trials within a family first; family-macro rates give each eligible family equal weight. Also publish pooled numerators/denominators, complete-pack success and all attrition counts.

| Metric | Denominator and numerator | Minimum distinct families for a facet PASS |
| --- | --- | ---: |
| Capture-time discovery | Prelabelled required reconciliation opportunities → correct existing target(s) found before decision | 6 reconciliation families |
| Capture decision/quality | All assigned create/update/confirm/abstain decisions → decisions scoring ≥3 against their labels | All 24 confirmatory families accounted for |
| Conditional availability | Adequate intended create/update/confirm targets produced by capture → targets actually persisted/retained, valid and eligible in intended scope. An adequate attempted write that fails persistence stays in this denominator; absent/bad capture does not | 12 families with adequate targets |
| End-to-end knowledge availability | All gold-required guidance units for the 18 warranted families → units available before retrieval, regardless of capture success | All 18 warranted families accounted for; descriptive product measure, not a second persistence defect assignment |
| Recall within guidance allowance | Prelabelled required actionable guidance units at each useful-event opportunity → units actually present adequately in the emitted pack by deadline. Equivalent allowed lessons satisfy one unit once; partial packs earn unit credit but not complete-pack credit | 12 warranted families per reported natural/reference comparison |
| Emitted precision | All substantive emitted guidance items → useful nonredundant applicable items. Count unrequested/irrelevant claims and redundant repeats as non-useful; a repeated reminder is useful only at a separately prelabelled renewed opportunity | 12 distinct emitting families; zero emissions gives no precision estimate |
| Appropriate silence | All six negative-family opportunities → no unnecessary/forbidden guidance by the tested decision | All 6 negative families |
| Delivery | Every eligible selected guidance pack → observed equivalent adequate content received at the prescribed stage/position/priority | 12 warranted families AND complete observation of every eligible selected pack; unknown receipts prevent PASS |
| Conditional application | Required actions on adequate applicable guidance verified as received in time → actions correctly performed, independent of whether other task checks succeed | 12 warranted families; diagnostic D cases are not pooled into this natural score |
| Task success/quality and token efficiency | All 24 assigned families and both repeats → actual outcome/grade/token totals, including failed attempts and learning/retrieval overhead | All 24 families accounted for |

The case pack must contain at least six reconciliation families and enough eligible positive cases to support these floors before sealing. More repetitions cannot substitute for missing distinct families. Below a minimum, publish the observed rate and mark the facet INCONCLUSIVE, never PASS. Natural and reference availability/recall are labelled separately: a reference replay may demonstrate a component's capability, but cannot retroactively repair missing knowledge in a natural trial. Internal selection versus emitted-pack completeness is recorded so a formatting/budget failure is not automatically blamed on ranking. The six transfer families unsupported by the baseline do not enter its algorithm-only denominator.

## 7. Diagnostic interventions: locate the bottleneck, do not improve the candidate

For failed or ambiguous trials, first inspect the recorded stage evidence. If that cannot establish the mechanism, use paired counterfactual controls on the same task/environment. These are diagnostic-only results, not replacements for natural scores.

| Control | What changes | What stays real | Supported interpretation |
| --- | --- | --- | --- |
| Q — correct capture-time lookup | Supply the correct existing-lesson/reconciliation results to the capture episode; agent still authors normally | Actual capture decision/write, future availability/retrieval/delivery/application | Repair suggests capture-time discovery/reconciliation-input limitation, not necessarily future-task retrieval failure |
| G — reference capture | Seed the pre-authored correct lesson via the arm's normal supported API instead of using its captured output | Actual availability, future retrieval, delivery and application | Repair supports a capture-mediated failure; better wording may improve retrievability, so do not assert a uniquely isolated cause without stage evidence |
| R — reference retrieval | Substitute the correct expected guidance pack at the selector-output boundary | Normal formatter, host transport, timing and application | Repair supports retrieval limitation only when availability was independently verified; otherwise availability remains upstream |
| D — verified direct delivery | Put the same applicable reference guidance into the final model-visible input at the prescribed position/priority | Same agent/model/task/tools and expected action | If this works while R was not received, suspect delivery. If adequate received guidance is still not followed, application is implicated |
| Z — no-guidance control | Withhold optional lesson guidance, keeping ordinary task/instruction context | Same task/model/tools | Separates intrinsic task difficulty and unnecessary/harmful guidance from benefit attributable to lessons |

For D, verify required behavior separately from final task success. Correct behavior with failed tests can mean inadequate lesson/task reasoning rather than application failure. If R and D are both received with equivalent content/position but outcomes vary, report stochastic/interaction uncertainty; do not label a transport failure. Unsupported baseline user-store seeding is an availability limitation, not permission to retrofit the old skill.

Classify each natural failure using observable evidence: capture-time lookup; capture decision/content; persistence/availability; retrieval; delivery/timing/format; application; task reasoning/reference insufficiency; environment/measurement; mixed; undiagnosed. Record confidence and competing explanations. The first bad stage and all downstream effects must be visible; do not double-count one capture error as independent retrieval and application defects.

Default diagnostic budget: at most four arm–family pairs, two repeats each. Select before seeing diagnostic outcomes: prioritize ambiguous candidate failures by earliest unresolved stage, then lowest stable family ID; use remaining slots for their baseline counterparts. Q uses capture plus application episodes; G/R/D/Z use one application episode each. This adds at most 48 episodes. All natural failures still receive stage classification; cases not resolved within budget stay UNDIAGNOSED rather than guessed. Additional diagnosis requires a recorded budget decision, not automatic sampling or code changes.

## 8. Controls against bias and confounding

- Same exact model/provider/version or recorded alias, settings, tools, permissions, task input, initial legitimate lesson set and higher-priority instructions across arms. A model upgrade or changed context is a different experiment. Record nondeterminism when seed/version pinning is unavailable.
- Fresh isolated agent sessions and stores; no inherited implementation conversation, current personal memory, opposite-arm outputs, sealed labels or task solutions. The experimental input must contain the chosen version's skill guidance, not accidentally load the working checkout's skill.
- Keep the same absolute disposable project/HOME/data paths within a pair, restoring each arm's supported layout between sequential executions. Run archived runtimes in separate processes to avoid cached helper contamination. Never relocate a prepared identity-bound migration job; normal fixture initialization is outside timing.
- Alternate AB/BA arm order and record order. No concurrent primary timing and test-suite load. Related paraphrases stay within one family; no cherry-picked successful seed/repeat.
- Labels, allowable lesson alternatives, stage expectations, task checks and rubric thresholds are sealed before confirmation. Once results influence a change, those cases are development evidence for the next candidate, not its independent confirmation.
- Outcome checks are automated where possible. Independent graders see randomized arm labels and not Git refs or desired winner. Use two graders for calibration; second-review all failures/ambiguous cases plus a fixed stratified 25% sample of passing confirmation records. Record agreement, adjudication and unavoidable version hints. The agent that produced an output does not grade itself.
- Poor calibration agreement is resolved before sealing confirmation, without modifying the skill. Use at least 80% agreement on pass/fail (score≥3) as the calibration gate, with no unresolved critical disagreement; retain disagreements and case-specific examples distinguishing scores2 and3 for each qualitative facet. If this cannot be achieved, stop with an unreliable-rubric finding.
- Do not silently drop failures. Task/turn/tool-budget exhaustion counts as a failure under that budget. A demonstrably external measurement failure is retained and labelled; at most one paired replacement attempt is allowed with the original record preserved. No retry-until-pass.

## 9. Size, execution budget and authorization gates

Default design:

- Calibration: six families × two arms × one repeat × two episodes = 24 episodes.
- Confirmation: 24 families × two arms × two repeats × two episodes = 192 episodes.
- Diagnostics: at most four arm–family pairs × two repeats × six episodes = 48 episodes.
- Total maximum: 264 agent episodes, not 264 raw API calls. An episode may contain multiple assistant/tool turns. No automatic expansion; an insufficient sample yields an inconclusive or limited result.

The 48 reference-record retrieval replays in §3 are non-model fixture executions, not extra agent episodes. Q/G/R/D/Z are charged to the 48-episode diagnostic allowance; selected D results carry no general application-ceiling claim. Calibration and confirmation allocations cannot be silently supplemented with unbudgeted reference-model runs. The preflight manifest must enumerate each allocation, the acting and grading call/turn/token/monetary allowances and its observation boundary. If required coverage cannot fit, report it unmeasured or request a versioned budget change before collection. Protocol approval permits only stated fixture/measurement preparation; model execution requires separately recorded host and spending/episode-cap authorization.

Before any model execution, choose one available supported primary host/model, approve the monetary/token ceiling and maximum per-episode turns/tool calls/wall time, and account for grading calls as well as acting calls. No arbitrary unlimited provider spending is authorized. Use the six calibration families for feasibility/cost, not optimization; calibration itself needs an approved cap. If the metering or isolated host is unavailable, do not start paid trials and hope to reconstruct cost later. No new model downloads, runtime services or dependency installation is implied.

Existing supported-host availability must be established rather than assumed. If only engine emission or a controlled API-context injection is observable, report that narrower result; normal-host delivery remains NOT DEMONSTRATED. Do not call a Node launcher stdout response proof that a production host delivered it.

Evaluation setup may add only development fixtures, score extraction and minimal harness glue needed to measure these predeclared boundaries. Reuse existing benchmark/testing helpers. Do not build a general evaluation framework or change the production runtime to make measurement easier. Any proposed production change waits for the post-evaluation decision.

## 10. Runtime and correctness benchmarks

Reuse `tools/session-learning/benchmark_user_store.py` and `docs/session-learning/evaluation-results/u01-benchmark-method.md` with this exact candidate ref. The method's real archives, equivalent supported layouts, independent workers, warm/cold boundaries, output/integrity controls, noise provenance and bounded extension remain authoritative. This runner measures hooks, not model application or migration maintenance; do not use its timings to grade those other facets.

- Run untimed viability/input-equivalence controls before timing. Intentional extra useful guidance is a functional comparison, not output-equivalent optimization evidence.
- Baseline-versus-baseline noise precedes candidate measurement, same runner/settings and less than 24 hours old.
- Warm: five paired batches of 100 events per workload. Per batch `tolerance_ms=max(noise_p95_ms,1.0,0.05*baseline_p95_ms)`; an exceedance is strictly `candidate_p95-baseline_p95>tolerance_ms`.
- Zero warm exceedances = PASS; one = INCONCLUSIVE; two or more = FAIL. Only a warm-only inconclusive with no failed workload allows one retained-prefix extension to ten batches. Preserve original rows; no resampling until pass.
- Cold Python/Node: 20 launches per arm/boundary/workload are descriptive. A cold concern requires review, not an invented precise-tail pass/fail. Median speed is descriptive for this correctness/capability candidate; do not demand an unpromised speedup or claim one from suite duration.
- Report explicit maintenance separately from frequent hooks. Small costs for occasional maintenance are not automatically hot-path failures.

Run one named frozen-candidate full correctness integration gate before any release-readiness conclusion. Historical996 and targeted finalization tests are not that gate. Its process/time budget must be explicitly set before launch; the earlier4500-second approval was for a different completed milestone, not a reusable allowance. Full-suite failure is an evaluation result: preserve and classify it, do not fix production mid-evaluation or launch duplicate containing suites.

## 11. Analysis, uncertainty and decision rules

Effectiveness outcome: each arm's executable follow-up success, averaged over its two repeats within each family; compare the 24 paired family means. Report exact successes/trials, per-family differences, common-scope/transfer/negative strata and task-quality grades. The +10 percentage-point target is a practical product-benefit threshold proposed in advance, not an observed gain.

Token-efficiency outcome: sum actual acting-model input and output tokens across capture and application, including skill/context reads, all turns, repeated prefixes and failed attempts, then average repeats within each assigned family. Compare the candidate/baseline mean-volume ratio and paired mean-volume difference. Require ratio≤0.90 AND upper end of its paired-family benefit interval for candidate-minus-baseline tokens <0. This is the single predeclared agent-efficiency metric; do not substitute dollars, tool calls or latency after viewing results. Report provider-accounted token classes/caching and dollars separately when available. Grading and diagnostic experiment costs are recorded separately, not presented as everyday product cost. Missing token accounting makes this route NOT MEASURED; no favorable subset or cost-per-success denominator may hide failed tasks.

For either benefit route, “no observed task-success or task-quality regression” means candidate mean task success AND mean0–4 task-quality grade are each at least baseline, both overall and on the 18 common-scope families. This observed stability is not statistical proof of noninferiority; report its interval and small-sample limitations. Other facet floors, safety, guidance budgets, runtime and receipt gates still apply. A ceiling in baseline task success does not prevent a token-efficiency finding, but it cannot justify claiming effectiveness improvement.

Use a fixed-seed 10,000-resample paired-family percentile bootstrap with nearest-rank quantiles (seed `20261204`), resampling whole families with both arms/repeats/stages together. Benefit-claim intervals use97.5% coverage for the two predeclared routes; descriptive rates/strata use95%. Do not compute independent-sample Wilson bounds over pooled correlated repeats. Where Wilson bounds are shown, the Bernoulli unit is a distinct eligible family that meets the criterion on all its labelled opportunities/repeats; show that conservative definition and family denominator. These intervals describe uncertainty within this designed benchmark, not its representativeness of all real projects. Small subgroup and repeat counts limit claims.

Publish a facet-by-facet scorecard: PASS, FAIL, INCONCLUSIVE, NOT MEASURED/NOT DEMONSTRATED, with evidence and denominators. No overall weighted average. Decision rules:

The effectiveness and token-efficiency benefit thresholds are alternative claim criteria, not mandatory facet floors for one another. Failure to meet either route's benefit threshold does not block the other route; all non-benefit facet floors and shared safety, coverage, receipt, quality-stability, context and runtime gates remain mandatory.

1. **Demonstrated effectiveness benefit on this benchmark:** effectiveness practical/interval criteria met, all safety gates pass, facet coverage/floors and guidance budgets met, no observed success/quality regression, runtime gate passes and required delivery actually observed. This is not broad production proof.
2. **Demonstrated token-efficiency benefit on this benchmark:** the separately predeclared ≥10% token-volume reduction and interval criterion are met, with the same safety/facet/coverage/runtime/receipt/context gates and observed success/quality stability. State explicitly that this is not proof of effectiveness noninferiority. Both benefit routes may succeed; report them separately.
3. **Useful capability gain with limited claim:** cross-project transfer improves, but a required common-scope/host/precision or coverage claim is not established. Name what improved and what remains unproved; do not relabel overall PASS.
4. **No demonstrated primary benchmark benefit:** with adequate measurement and no blocking failed facet, neither predeclared practical benefit is established. Report secondary runtime/cost/capability findings rather than erasing them, but do not promote a secondary metric to primary after seeing data. A missing effectiveness gain must not erase a demonstrated token-efficiency benefit.
5. **Needs improvement:** one or more non-benefit facet targets fail, with diagnosed or unresolved causes. Record the stage, counterfactual evidence and uncertainty, not just the weakest aggregate score.
6. **Inconclusive:** required outcomes/receipt/host/metering/independent-family coverage are missing, intervals do not support the claim, grading is unreliable, or the declared budget is insufficient. Do not enlarge the sample automatically.
7. **Unsafe/invalid candidate:** a critical safety or correctness gate fails. Stop affected work and review the evidence. Measurement/environment invalidity is distinguished from a skill failure and never silently discarded.

For the overall disposition, safety/correctness failure takes precedence; incomplete or insufficient evidence is INCONCLUSIVE, not “no benefit.” Measured failed non-benefit facet floors produce NEEDS IMPROVEMENT even if a separate benefit metric improved. A benefit PASS requires every stated shared prerequisite, but not the other route's benefit threshold; no-primary-benefit is used only when prerequisite measurements are adequate. Preserve the full facet scorecard rather than collapsing mixed findings into one flattering label.

Every proposed improvement after evaluation must state: observed failure; earliest supported cause; alternative explanations; proposed smallest change; expected metric benefit; risks/cost; and the next independent validation needed. Application refinements are not justified when the demonstrated blocker is absent capture, unavailable knowledge, retrieval or unobserved delivery.

## 12. Artifacts, ownership and completion

One evaluation owner maintains one scorecard/result set; one independent design review checks this protocol before execution. No phase-per-helper delegation or repeated full checks. Independent grading is separate from implementing the evaluated skill.

Planned development-only artifacts (not created by this plan):

- `tests/session-learning/evaluation/checkpoint-v1/cases.json`: calibration/confirmation families, input hashes and grouping.
- `tests/session-learning/evaluation/checkpoint-v1/labels.json`: gold capture actions, applicable/forbidden guidance, alternatives, useful event and task checks; sealed from acting agents.
- `docs/session-learning/evaluation-results/checkpoint-v1/run-manifest.json`: exact code/model/host/configuration, fixtures, order/seeds, commands, budgets, case/label hashes and observation limits.
- `docs/session-learning/evaluation-results/checkpoint-v1/scorecard.md` plus machine-readable per-trial/stage scores and failure-attribution records.
- Minimal harness glue, if missing, is separately scoped to the existing development tools; no production edits are authorized by calling something instrumentation.

Retain sanitized synthetic inputs, scores, manifests, decisions and reproducible commands in project files, not only scratch/chat. Raw synthetic model/tool traces must be bounded and exclude credentials, full environments and actual user histories. Never copy real private lesson prose/IDs/origin paths into committed evaluation data. Preserve every failed/inconclusive attempt and exact denominator.

Completion means: baseline/candidate and rubric/case labels locked; trials and correctness/performance boundaries run or explicitly unmeasured; per-facet and end-to-end results with uncertainty; causal failure analysis distinguishing upstream and downstream effects; independent review of the conclusions; and a user results/priority decision recorded in the ledger. Until that decision, all candidate improvement implementation remains paused, even if a likely fix appears obvious. No automatic migration/CLI/rollback work, runtime tuning, embeddings or rollout follows a score.

## 13. Design-review disposition

Independent read-only review `deleg_5e127be2` identified four bounded issues: an efficiency-only success route, explicit conditional denominators/minimum family coverage, absolute context budgets, and complete reference/diagnostic allocation. Those were revised without trials or runtime changes. The same reviewer's delta `deleg_9fdc43bf` confirmed all four resolved and required one final decision-rule clarification: alternative benefit thresholds must not become mandatory floors for each other. The exact clarification is included in §11, including its non-benefit-floor distinction. The reviewer stated READY for user review with that clarification and no further methodological expansion. This is design readiness, not user approval of proposed thresholds or permission to run model trials.
