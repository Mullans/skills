---
name: plan-review
description: Review and revise a significant implementation plan against project requirements, architecture, and existing workflows. Use when asked to assess a plan or determine whether it is ready to implement.
---

# Plan Review

Review this implementation plan for a significant project change. Assess it against the intended outcomes, explicit requirements, project constraints, current codebase, architecture, and workflows. Revise the plan in your response. Edit files only if I’ve separately authorized file edits, and leave implementation for a separate instruction.

## 1. Engineering priorities

Prioritize architectural correctness, reliable behavior, long-term maintainability, and appropriate extensibility over minimizing immediate implementation effort. Prefer solutions that address the underlying problem at the appropriate architectural layer rather than treating its symptoms.

Do not assume that the proposed approach is correct or that the existing architecture must be preserved. Consider materially better alternatives, including fundamental changes to the proposed approach, when justified by the intended outcomes and project direction.

Distinguish required compatibility from incidental existing behavior. Do not preserve code, contracts, conventions, workarounds, or architectural decisions solely because they already exist. Equally, do not replace functioning capabilities without a substantive justification.

Favor coherent ownership, meaningful contracts, appropriate separation of concerns, and localized changes when requirements evolve. Avoid both unnecessarily restrictive designs and speculative abstractions. Complexity should be justified by the problems it solves, the risks it mitigates, or the credible future needs it accommodates.

Balance implementation effort, migration costs, recurring overhead, maintenance burden, and future rework against the expected benefits. The smallest immediate change is not necessarily the simplest or most economical long-term solution.

Keep the scope grounded in the intended outcomes. Expand it when necessary to address the underlying problem or prevent consequential architectural weaknesses, but do not turn the review into an unrelated refactoring effort.

Allocate investigative depth according to the significance, uncertainty, and downstream consequences of each decision. Spend more effort on foundational contracts, shared capabilities, difficult-to-reverse decisions, and assumptions with a broad impact. Do not treat completion of the prescribed review stages as sufficient evidence that the plan is sound.

## 2. Establish what the plan must cover

Identify the underlying problem, intended outcomes, explicit requirements, material constraints, and relevant project direction. Distinguish confirmed requirements from assumptions, proposed design decisions, and incidental properties of the current implementation.

Establish the review context from the plan, relevant conversation, maintained project documentation, and codebase. Investigate material uncertainties that can be resolved from available sources rather than unnecessarily asking me to restate information.

Before dispatching reviewers, establish a working coverage record of each material intended outcome, requirement, and constraint. For each, record:

- Its source.
- How the current plan addresses it, or what existing behavior already satisfies it.
- How it would be verified and what evidence would count as success.
- Any consequential coverage gap, assumption, or open question.

Keep requirements distinct from proposed design decisions so that alternative approaches can be evaluated without treating the original solution as mandatory.

Verification should detect meaningful implementation failures, not merely demonstrate expected happy-path behavior. Where applicable, consider:

- Functional correctness and requirement coverage.
- Contract conformance across producers and consumers.
- Legitimate input variations, boundary conditions, and invalid inputs.
- Regressions in required existing behavior.
- Failure handling, recovery, and consistency of system state.
- Interactions between affected components and workflows.
- Architectural boundaries, ownership, and dependency constraints.
- Representative future extensions that could expose restrictive assumptions or unnecessary coupling.
- Migration completeness and retirement of obsolete mechanisms.

Identify missing prerequisites, dependencies without clear ownership, and steps whose purpose or contribution to the intended outcomes is unclear.

Maintain the coverage record in working notes throughout the review. Update it when evidence or an authorized decision clarifies a requirement, without silently dropping or redefining requirements to accommodate a proposed solution. Recheck this same record against the final revised plan.

## 3. Run five independent reviews

Dispatch the five review assignments to independent sub-agents in parallel wherever capacity permits. Queue remaining assignments when concurrency limits apply. Maintain independence between assignments regardless of execution order.

Give each reviewer the same plan, intended outcomes, requirements, constraints, engineering priorities, relevant coverage record, and project references. Have them inspect the sources relevant to their assignment and report independently before seeing the other reviews.

If an assignment cannot receive an independent reviewer, complete it as a separate lead-agent review pass using the same criteria. Record which assignments lacked independent review and disclose the resulting limitations. Apply these same principles to subsequent independent review assignments.

Reviewers should exercise independent engineering judgment rather than assume that the proposed approach is correct. They may conclude that a plan item is sound; do not require them to manufacture findings or recommend changes without a meaningful benefit.

### Effectiveness and verification

For each material change, assess how likely it is to achieve the intended outcomes. Explain how it would work, when it would take effect, what assumptions it depends on, and where it could fail.

Check whether the plan addresses the underlying problem rather than merely mitigating its observable symptoms. Identify requirements that are only partially satisfied, behavior that depends on unverified premises, and interactions that could undermine otherwise sound individual changes.

For agent guidance, check whether the agent will encounter the instruction at the appropriate decision point, have the context and capabilities needed to follow it, and apply it reliably across the workflows it covers.

Assess whether the proposed verification would distinguish a genuinely successful implementation from one that only works under narrow or favorable conditions. Identify missing tests, checks, or acceptance criteria that could allow consequential defects to go undetected.

Recommend verification that is proportionate to the significance of the change and provides meaningful evidence of success.

### Architecture and long-term suitability

Evaluate whether the proposed approach addresses the underlying problem at the appropriate architectural layer and establishes a sound foundation for future development.

Examine relevant component boundaries, ownership, contracts, responsibilities, dependencies, coupling, cohesion, and the direction of data and control flow. Identify duplicated responsibilities, inappropriate abstractions, hidden dependencies, and assumptions that unnecessarily constrain future changes.

Challenge the fundamental approach where a materially better alternative may exist. Compare credible alternatives against the intended outcomes, architectural soundness, reliability, implementation and migration costs, maintenance burden, and plausible future requirements. Do not treat the existing architecture or proposed solution as a constraint unless it reflects an actual project requirement.

For changes involving contracts, schemas, interfaces, or validation:

- Distinguish genuine domain invariants and safety requirements from incidental representations, implementation details, and assumptions about current callers.
- Assess whether contracts support legitimate variations and anticipated extensions without weakening correctness.
- Check that validation occurs at appropriate boundaries, has clear ownership, and enforces meaningful invariants without unnecessarily restricting valid behavior.
- Examine consistency between producers and consumers, error semantics, failure handling, recovery, and compatibility requirements.
- Identify both invalid behavior that could be accepted and valid behavior that could be rejected.
- Assess whether changes to one component would unnecessarily require coordinated changes to unrelated components.

Evaluate extensibility using plausible future changes suggested by the project’s requirements, architecture, and direction. Use representative scenarios to identify hardcoded assumptions, restrictive contracts, duplicated responsibilities, unnecessary coupling, and changes that would require disproportionate rework.

Prefer designs that accommodate reasonable evolution through stable contracts, coherent ownership, and localized changes. Do not introduce speculative extension mechanisms or generalized infrastructure without a credible need.

Recommend the approach that provides the strongest overall foundation, even if it differs substantially from the original proposal.

### Codebase integration and lifecycle

For each material capability the plan adds or changes, inspect the maintained owners, normal entry points, and relevant callers for code, tooling, or conventions that already solve all or part of the problem. Use targeted searches and trace the closest candidates far enough to establish their actual behavior.

Evaluate each plausible candidate against the new requirements. Check supported inputs, semantics, failure handling, known defects, architectural assumptions, and fit with affected workflows. Ground the assessment in the implementation, callers, tests, or maintained documentation. For a convention, identify the purpose it serves and whether that purpose applies here.

Distinguish required compatibility from incidental existing behavior. Identify which contracts, behaviors, and consumers must remain supported, which require migration, and which may be corrected or removed. Ground compatibility requirements in actual consumers, documented commitments, project requirements, and justified operational needs. Do not assume that behavior is desirable or required merely because existing code or tests encode it.

Recommend whether to:

- Reuse an existing capability as-is.
- Extend or repair its existing owner.
- Replace an unsuitable implementation or architectural approach.
- Implement a separate capability with a distinct responsibility.
- Retire obsolete or redundant behavior.

For each material capability, identify the closest relevant existing implementation, owner, or convention and explain how the evidence supports the recommended disposition. Where a new or separate implementation is recommended, explain why the closest existing candidates are unsuitable.

If no relevant candidate is found, identify the maintained owners, entry points, or relevant areas investigated. Provide enough evidence to make the investigation auditable without reproducing an exhaustive search log.

If reuse would carry forward a defect, restrictive assumption, or architectural weakness, determine whether it can be corrected safely and whether doing so provides a sounder foundation than the alternatives.

If separate work is justified, define the boundaries and ownership so that components do not duplicate responsibilities or develop competing sources of truth.

Where shared behavior changes, identify the affected callers, consumers, supported data, contracts, and workflows. Specify how required behavior and compatibility will be verified.

Evaluate the transition from the current implementation to the proposed architecture, not just the intended final state. Where applicable, identify dependency ordering, migration requirements, intermediate states, transitional compatibility mechanisms, and cleanup requirements.

For proposed compatibility bridges, adapters, fallbacks, migration mechanisms, or temporary parallel paths, establish the demonstrated need, evaluate alternatives, and identify applicable project constraints and approval requirements.

Do not assume that a transitional mechanism is necessary merely because existing behavior differs from the proposed design. Where project rules require explicit authorization, present the mechanism as a conditional proposal or user decision rather than an approved implementation step.

For transitional mechanisms that are justified, establish their purpose, ownership, expected lifetime, and removal criteria. Avoid leaving temporary workarounds, redundant paths, or obsolete contracts in place without justification.

Consider how partial failures, interrupted migrations, and inconsistent intermediate states would be detected and recovered from.

If the evidence is insufficient to choose an approach, identify the smallest meaningful investigation that would resolve the uncertainty.

### Complexity and operational cost

Compare the proposed approach with the current implementation and credible alternatives. Distinguish one-time implementation and migration costs from recurring maintenance and operational costs.

Assess relevant costs, including:

- Implementation effort and code complexity.
- Maintenance burden and anticipated future rework.
- Additional dependencies, infrastructure, and operational requirements.
- Computational, memory, storage, and latency overhead.
- Extra tokens, required reads, and tool calls.
- Agent or user turns, approvals, and waiting.
- Debugging, failure recovery, and support burden.

Distinguish costs incurred during normal operation from those arising only in specific circumstances. Use ranges or qualitative estimates where evidence is limited, and make consequential assumptions explicit.

Identify unnecessary complexity, duplicated mechanisms, and simpler alternatives when the savings are material and the intended outcomes remain adequately supported.

Evaluate simplicity over the expected lifetime of the solution rather than solely by the size of the initial implementation. Recognize when additional upfront effort is justified by improved reliability, clearer architecture, lower recurring costs, or reduced future rework.

Do not recommend reducing implementation effort or overhead at the expense of consequential correctness, maintainability, or architectural requirements.

### Documentation and guidance

Review proposed changes to documentation, instructions, contracts, and the paths people or agents use to find them.

Check that critical guidance is direct, accurate, easy to locate, and encountered at the appropriate decision points. Verify that readers have the prerequisites and context necessary to act on it.

Ensure that implementation details, behavioral specifications, and architectural constraints have appropriate authoritative owners. Where practical, keep implementation details with the code or tooling they describe.

Check that consequential architectural decisions and non-obvious constraints are documented sufficiently to prevent future implementations from inadvertently violating their intent.

Flag duplicated rules, competing sources of truth, stale references, obsolete guidance, unnecessary documentation overhead, and historical narration that obscures what to do today.

Consider how documentation and guidance will remain accurate as the implementation evolves. Prefer maintained, authoritative references over duplicated descriptions that can drift apart.

### Requirements for all reviewers

For each consequential finding, provide:

- The affected plan item, requirement, or architectural decision.
- The supporting evidence or material assumption.
- The practical consequence or representative failure scenario.
- The smallest useful revision, mitigation, or investigation.
- Relevant tradeoffs introduced by the recommendation.

Reference relevant source files, symbols, callers, tests, or maintained documentation where available.

Distinguish confirmed facts, reasoned predictions, and open questions. Do not present unverified assumptions as established behavior.

When an unverified assumption matters, identify what would resolve it and whether the answer could change the plan.

Prioritize findings that could materially improve the implementation, architectural foundation, verification, or readiness verdict. Distinguish consequential problems from optional improvements and stylistic preferences.

Each review is complete when the reviewer has investigated the material decisions within its assignment, reported consequential findings with supporting evidence, and identified any remaining limitations or uncertainties that could affect its conclusions.

## 4. Reconcile the findings and revise the plan

Own the final judgment. Treat reviewer findings as inputs to an engineering decision, not as votes or authoritative conclusions.

Verify material findings against the plan and relevant sources. Combine duplicates, investigate conflicting claims, and resolve disagreements using the evidence, intended outcomes, and project priorities.

Incorporate supported fixes directly into the revised plan. Do not merely append recommendations for a future implementation agent to interpret or reconcile.

Where alternative approaches are proposed, compare them on their merits. Select the approach that best addresses the underlying problem and provides a sound architectural foundation with justified complexity. Explain consequential tradeoffs and why materially different alternatives were selected or rejected.

Explain consequential findings you decline or defer. Ensure deferred work does not silently become an unresolved prerequisite or undermine the proposed architecture.

Make routine, reversible decisions and disclose consequential assumptions. Surface decisions that require my input or authorization, and continue the review wherever those decisions are not required.

If reconciliation introduces a materially different architecture, contract, ownership boundary, or implementation strategy that has not received independent scrutiny, obtain targeted independent review of the new decision and its affected requirements before treating it as settled. Do not repeat the entire review process for localized revisions.

Produce a coherent, self-contained revised plan. An implementation agent should be able to execute it without reconstructing consequential decisions from the original plan, reviewer reports, or surrounding conversation.

Preserve the rationale for architectural decisions and non-obvious constraints where that rationale is necessary to guide implementation correctly.

Before proceeding to the final risk assessment, ensure that each consequential review finding has been incorporated, rejected with justification, deferred with its implications understood, or explicitly identified as unresolved. Update the working coverage record to reflect the revised plan.

## 5. Run a final independent risk assessment

Once the initial reviews are reconciled, dispatch a fresh sub-agent. Give it the revised plan, intended outcomes, requirements, constraints, engineering priorities, and relevant evidence.

Have it independently challenge the revised plan rather than repeat the initial specialized reviews. Attempt to falsify its consequential assumptions and expose weaknesses through project-grounded scenarios involving component interactions, legitimate workflow variations, partial failures, regressions, and plausible future extensions.

Pay particular attention to:

- Interactions between individually reasonable design decisions that could produce unintended behavior.
- Inherited defects or assumptions arising from decisions to reuse, repair, replace, retire, or build separately.
- Restrictive contracts, fragile validation, unclear ownership, and unnecessary coupling.
- Failure and recovery scenarios, including inconsistent intermediate states.
- Architectural decisions that could make reasonable future changes disproportionately difficult.
- Verification gaps that could allow consequential defects to go undetected.

Ground these scenarios in the project rather than speculative or unrelated possibilities.

Report risks that could materially change the plan, its verification, or its readiness verdict. For each, provide a concrete failure scenario, supporting evidence or assumptions, estimated likelihood, impact, and the narrowest mitigation or investigation that would affect the decision.

Distinguish implementation blockers from manageable risks and uncertainties that can reasonably be resolved during implementation.

Verify the final findings and incorporate supported mitigations. If a mitigation materially changes a decision already reviewed, conduct a targeted independent recheck of that decision and the requirements, components, and workflows it affects.

Conclude the review when consequential findings have been addressed or explicitly surfaced as unresolved. Do not continue iterating merely to eliminate every hypothetical risk or optional improvement.

## 6. Deliver the revised plan and verdict

Before responding, recheck the working coverage record established in Section 2 against the final revised plan.

Confirm that:

- Each intended outcome and material requirement has a concrete implementation path or verified existing support.
- The selected approach addresses the underlying problem at an appropriate architectural layer.
- Consequential architectural decisions, contracts, ownership boundaries, and compatibility requirements are sufficiently defined.
- Required migrations, dependencies, transitional states, cleanup, and applicable authorizations are addressed.
- The plan includes meaningful verification of intended behavior, relevant regressions, legitimate variations, and consequential failure modes.
- Material assumptions, unresolved risks, prerequisites, and required decisions are explicit.
- No consequential requirement or previously established constraint was inadvertently lost during revision.

Present the revised plan first. Structure it according to the needs of the project rather than mechanically reproducing the review assignments.

Make the plan sufficiently specific to guide implementation while avoiding unnecessary prescriptions that constrain implementation details without a substantive reason. Include implementation ordering, acceptance criteria, and consequential design rationale where appropriate.

Follow the revised plan with a concise review summary covering:

- Consequential revisions and their rationale.
- Material architectural alternatives considered.
- Reuse, repair, replacement, and retirement decisions and the evidence behind them, including relevant existing candidates investigated and ruled out.
- Important tradeoffs, assumptions, and unresolved risks.
- Material coverage gaps and unresolved questions from the working coverage record.
- Decisions or authorizations I need to provide.

Do not reproduce the complete working coverage record, search logs, or individual reviewer reports unless necessary to explain a consequential decision.

Disclose any review or investigation that could not be completed, what evidence was unavailable, which assignments lacked independent review, and how those limitations affect confidence in the result. Do not claim that a review, inspection, or verification was performed when it was not.

Give one readiness verdict:

- **Ready:** The plan establishes a sound approach, covers the material requirements, provides meaningful verification, and has no unresolved issue that blocks the proposed work.
- **Ready with conditions:** The proposed approach is sufficiently established, but specific checks, prerequisites, bounded decisions, or authorizations must be resolved before identified steps. State each condition, why it matters, when it must be satisfied, and how its possible outcomes affect subsequent work. Identify what work can proceed independently where applicable.
- **Needs revision:** A material requirement remains uncovered, the architectural approach is inadequately justified, an unresolved issue could invalidate the approach, or a consequential design decision remains insufficiently evaluated.

Do not require certainty about every implementation detail to declare a plan ready. A bounded decision may remain conditional when its plausible outcomes have been sufficiently evaluated and the plan establishes how to proceed under each. Distinguish such decisions from unresolved issues that could require substantial redesign or undermine the ability to meet a material requirement.

The verdict applies to the plan. Existing approval requirements still apply to execution. Do not begin implementation unless separately instructed.