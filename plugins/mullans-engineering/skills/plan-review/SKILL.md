---
name: plan-review
description: Review and revise a significant implementation plan against project requirements, architecture, and existing workflows.
disable-model-invocation: true
---

# Plan Review

Review this implementation plan for a significant project change. Assess it against the intended outcomes, explicit requirements, project constraints, current codebase, architecture, and workflows. Revise the plan in your response. Edit files only if I’ve separately authorized file edits, and leave implementation for a separate instruction.

Produce the smallest coherent plan that reliably achieves the requested outcomes. Preserve architectural correctness, maintainability, compatibility commitments, and meaningful verification. A larger change can be simpler over the life of the system when it corrects the underlying problem at its owner. Removing unnecessary work is a successful review outcome.

## 1. Establish scope and evidence

Identify the requested deliverable, completion criteria, review scope, and approved decisions from the conversation, plan, and maintained project guidance. Separate required behavior from proposed mechanisms, assumptions, and incidental current behavior.

Keep the plan within the requested endpoint. Include live experiments, packaging, distribution, deployment, or release only where the requested outcome calls for them. Distinguish necessary build or test prerequisites from subsequent lifecycle work. Respect applicable authorizations.

For a localized revision, preserve settled decisions and unaffected steps. Follow consequential dependencies beyond the immediate edit. If evidence challenges an approved decision or meeting the outcome requires a material change of scope, explain the conflict, recommend a resolution, and surface the decision for my approval. Continue unaffected review work.

### Establish the baseline before proposing work

Inspect relevant implementation owners, normal entry points, callers, tests, and maintained documentation. Trace the closest existing candidates far enough to establish what they actually do. Investigate independent questions in parallel where useful.

Keep one brief working coverage record. For each material outcome or constraint, capture:

- Its source, required behavior, and how the current plan addresses it.
- What already works, where it lives, and which evidence supports reuse.
- The observed defect, missing connection, or consequential uncertainty, if any.
- What can remain unchanged, what must change, and who owns the change.
- What failure would matter, which existing checks cover it, and what evidence is still needed.

For regressions, use the actual known-working artifact or observed behavior when available. Verify the relationship between source, build, version, configuration, and observations before claiming a comparison with a release. Label proxies and explain any uncertainty that affects the correction or acceptance criteria.

Resolve consequential questions from available evidence during review. When runtime access, an experiment, or a user decision is still needed, identify the smallest investigation or decision that would change the plan. Specify what depends on it. Keep the record current as evidence changes.

### Identify where structure affects correctness

Choose a format that exposes relationships and contradictions. Use decision tables for precedence, matrices for combinations of expected behavior, and diagrams for complex dependencies or transitions when they clarify the work.

When you encounter dense instructions, interacting rules, substantial steps, or non-trivial dependencies during inspection or revision, consult the relevant sections of [Plan structure](references/plan-structure.md). Share those sections with reviewers whose assignments depend on interpreting or evaluating that material.

## 2. Review according to risk

Choose independent assignments based on uncertainty, affected consumers, failure impact, and reversibility. Cover the relevant perspectives below, combining them where they depend on the same evidence. Adapt these starting points as the risks warrant.

- For a localized repair or revision, use one broad independent reviewer focused on the change and its dependencies.
- For cross-component work, split complementary assignments where independent scrutiny adds value.
- For foundational contracts, complex migrations, or difficult-to-reverse decisions, use multiple specialists to examine distinct risks and interactions.

Dispatch independent sub-agents in parallel where capacity permits. Queue remaining assignments as needed. Give each the plan, outcomes, constraints, engineering priorities, relevant working record, and project references. Have them check the evidence themselves and report before seeing other reviews. If independent review is unavailable, perform the affected assignment as a separate lead pass and disclose the limitation. Apply this fallback to fresh assessments and rechecks too.

### Effectiveness and verification

Trace how each material change produces the required behavior, when it takes effect, and which assumptions or interactions could defeat it. Check whether the approach addresses the cause. Challenge verification with representative failures that could pass the proposed checks. Identify both missing evidence and checks that add no distinct confidence.

### Architecture and long-term suitability

Challenge the proposed approach and existing architecture where credible alternatives could materially improve outcomes. Compare ownership, responsibilities, dependency direction, coupling, reliability, migration cost, and maintenance burden. Use plausible future changes grounded in project direction to expose restrictive assumptions and disproportionate rework.

For shared contracts, schemas, interfaces, or validation, distinguish domain invariants and safety requirements from incidental representations. Check producers and consumers, legitimate variations, invalid inputs, error semantics, recovery, and compatibility. Identify valid behavior that could be rejected and invalid behavior that could be accepted. Establish where each invariant belongs.

### Codebase integration and lifecycle

Check the baseline against actual inputs, semantics, failure handling, and workflows. Decide whether to reuse a capability unchanged, repair or extend its owner, replace it, create a distinct responsibility, or retire obsolete behavior. If no suitable candidate exists, identify the closest candidates or areas inspected and the concrete limitation. Avoid competing sources of truth.

Ground compatibility in actual consumers, documented commitments, and operational needs. Trace affected callers, supported data, and workflows. For migrations, examine dependency order, intermediate states, interruption, recovery, and cleanup. Justify any adapter, fallback, or temporary parallel path against simpler alternatives. Establish its owner, lifetime, removal criteria, and required approvals.

### Complexity and operational cost

Compare one-time implementation and migration effort with recurring maintenance, performance, infrastructure, debugging, and recovery costs. Include agent reads, tokens, tool calls, approvals, and user effort where material. Distinguish normal operation from exceptional cases. State consequential assumptions and use qualitative estimates when evidence is limited. Identify simpler approaches that preserve required guarantees.

### Plan clarity, documentation, and guidance

Check whether two implementers could reasonably derive different actions or expected results from the same step. Identify the specific ambiguity, contradiction, or missing case and suggest a clearer representation.

Check whether people and agents encounter authoritative guidance at the decision point with the context and capabilities to act. Preserve consequential rationale and non-obvious constraints where future changes depend on them. Identify stale references, duplicated rules, competing owners, and unnecessary documentation.

### Reviewer findings

Report consequential findings with the affected requirement or step, supporting source or explicit assumption, practical failure or cost, and smallest useful revision with its tradeoffs. Reference files, symbols, callers, tests, or maintained guidance where available. Distinguish observed facts, predictions, and open questions.

For added work, explain what would go wrong without it and why the existing path or a simpler correction is insufficient. Identify work that can be removed, merged, or satisfied by existing capabilities. A supported conclusion that no change is needed is valuable. There is no finding quota.

## 3. Reconcile and revise

Own the final judgment. Verify material findings against project sources, resolve conflicts on the evidence, and compare credible alternatives against the same requirements and engineering priorities. Track each consequential finding as incorporated, rejected, deferred, or unresolved. Explain consequential rejections and deferrals, including any effect on readiness.

Consolidate by underlying requirement and implementation owner. Merge overlapping proposals and remove work already satisfied. Give each complex behavior one authoritative specification. Reference it from implementation and verification, adding only the details each task needs.

State established requirements and decisions directly. Separate independent instructions. Replace vague qualifications with explicit conditions, bounded implementation discretion, or open questions whose answers affect the work. Restructure dense passages in the revised plan itself.

Specify the required behavior and existing integration path first. Prescribe new mechanisms only when a demonstrated limitation or requirement justifies them. Make routine reversible decisions and disclose material assumptions. Incorporate supported corrections directly into the plan.

### Order work by dependency

Separate activities by purpose. Show which work can proceed in parallel and where results must converge. Apply prerequisites only to dependent work. Omit unnecessary phases.

- **Diagnosis** resolves a consequential unknown before dependent implementation. Define the question, evidence needed, decision criteria, and how plausible results change the next step. Using a profiler to discover a cause belongs here.
- **Implementation** identifies the responsible component, what to reuse unchanged, the specific correction, and constraints to preserve. Include ordering and transition details where they affect correctness.
- **Verification** tests defined expectations and meaningful failure cases. Using a profiler against an established performance criterion belongs here. Allow test-first development and focused checks alongside implementation. Schedule integrated checks when their dependencies are available.
- **Additional operational work**, when requested, has its own purpose, prerequisites, and authorization. Keep any separately requested live experiment distinct from agent-run acceptance checks.

Keep unresolved diagnosis, design selection, and repair out of validation steps. On failure, route an understood defect to repair and an unexplained failure to diagnosis, then repeat affected checks. Revisit broader decisions only when the evidence warrants it.

### Choose sufficient verification

For each changed behavior or affected contract, connect a credible failure to an existing check or a specific missing check and its expected result. Consider boundary cases, regressions, component interactions, and partial failure where relevant. Scale coverage to potential impact across consumers.

Distinguish reusing a check from relying on its previous result. Reuse prior evidence only while its assumptions about code, dependencies, configuration, and environment still hold. Rerun existing checks where the change could invalidate the result. Add checks for distinct failure modes or boundaries. Preserve required project checks and avoid broad requalification of unaffected behavior.

### Conditional independent risk assessment

After reconciliation, obtain a fresh independent assessment when consequential architectural choices, difficult-to-reverse transitions, or interactions leave material risk in the combined plan. Always obtain targeted independent scrutiny of a materially new architecture, contract, ownership boundary, or implementation strategy before treating it as settled. One assessment can cover both needs.

Give the fresh reviewer the revised plan, outcomes, constraints, priorities, and relevant evidence. Ask them to challenge consequential assumptions with project-grounded scenarios, including inherited defects, interaction failures, and recovery gaps. Request only risks that could change the approach, verification, or verdict, with evidence, likelihood, impact, and the narrowest useful response.

Verify findings and incorporate supported mitigations. If a mitigation materially changes a reviewed decision, recheck that decision and its dependencies independently. Stop when consequential issues are addressed or explicitly surfaced. Avoid repeating the full review for localized changes.

## 4. Check readiness and deliver

Compare the revised plan with the working coverage record. Confirm each outcome has verified existing support or a sound implementation path. Check ownership, compatibility, dependencies, necessary migrations, recovery, acceptance criteria, and applicable approvals. Preserve established constraints and make unresolved risks explicit.

Make a final simplification pass. Remove duplicated tasks, redundant checks, unsupported machinery, and work beyond the endpoint. Ensure the implementer can immediately distinguish reuse, actual changes, and verification.

Check that an unfamiliar implementer can determine what runs when, which rule applies when conditions overlap, and how to verify the expected result from the same specification. Resolve contradictory or materially ambiguous instructions before declaring readiness. Recheck affected requirements and references after edits.

Present the revised plan first. Make it executable without reconstructing decisions from reviewer reports or the conversation. Include rationale where it constrains implementation. For a localized revision to an available approved plan, identify the affected steps and provide their replacement text with necessary dependencies, leaving unrelated steps intact.

Follow with a concise summary of consequential changes and removals, evidence behind reuse or replacement, material alternatives and tradeoffs, outstanding assumptions, and decisions or authorizations needed. Disclose incomplete investigations, unavailable evidence, and any required independent assignments performed by the lead. Explain the effect on confidence. Omit search logs, the full working record, and individual reports unless essential to a decision.

Give one readiness verdict:

- **Ready:** The plan establishes a sound approach, covers the material requirements, provides meaningful verification, and has no unresolved issue that blocks the proposed work.
- **Ready with conditions:** The proposed approach is sufficiently established, but specific checks, prerequisites, bounded decisions, or authorizations must be resolved before identified steps. State each condition, why it matters, when it must be satisfied, and how its possible outcomes affect subsequent work. Identify what work can proceed independently where applicable.
- **Needs revision:** A material requirement remains uncovered, the architectural approach is inadequately justified, an unresolved issue could invalidate the approach, or a consequential design decision remains insufficiently evaluated.

Do not require certainty about every implementation detail to declare a plan ready. A bounded decision may remain conditional when its plausible outcomes have been sufficiently evaluated and the plan establishes how to proceed under each. Distinguish such decisions from unresolved issues that could require substantial redesign or undermine the ability to meet a material requirement.

The verdict applies to the plan. Existing approval requirements still apply to execution. Do not begin implementation unless separately instructed.
