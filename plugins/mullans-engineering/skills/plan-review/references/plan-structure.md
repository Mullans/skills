# Plan structure

## Representation selection

Choose the simplest format that lets the reader answer the implementation question. Keep a straightforward action in one sentence. Use more structure when readers would otherwise have to reconstruct relationships across clauses or steps.

| Reader's question | Useful representation |
| --- | --- |
| Which rule wins when conditions overlap? | Ordered decision table with an explicit matching rule |
| What should happen for each combination? | Behavior matrix with one axis per independent dimension |
| How does an event change state? | Transition table or diagram showing guards and effects |
| What can proceed independently? | Dependency list or branching flowchart |
| Who owns each change and what stays intact? | Component table with owner, reuse, and change columns |
| Which actions must happen in order? | Numbered steps, with bullets for independent constraints |
| Why does this decision matter? | Brief rationale beside the affected instruction |

## Implementation step structure

Name a substantial step by its intended result. Identify the existing entry point or owner, then separate the required changes from constraints that must remain true. Link to prerequisites and acceptance checks where the reader needs them. Omit headings that would only repeat the task title.

For example, a step titled **2.3 Resolve row presentation** might read as follows.

> Reuse the existing row renderer and selection state. Apply the presentation rules below when rendering a row. Use the same activation decision for pointer and keyboard input. Preserve selection across availability changes. Verify in §3.3.

## Behavioral specifications

Consider two instructions, “Selected rows use the highlight” and “Unavailable rows always appear muted.” A selected row that becomes unavailable exposes a conflict. Establish precedence from requirements or an approved decision before ordering the rules. If the evidence is silent, identify the disputed combination and the decision it needs.

Suppose the approved order is availability, then enablement, then selection. The following table belongs in §2.3. Apply the first matching row from top to bottom. “Any” means the input cannot change that rule's result.

| Rule | Available | Enabled | Selected | Appearance | Activation |
| --- | --- | --- | --- | --- | --- |
| R1 | No | Any | Any | Muted | Blocked |
| R2 | Yes | No | Any | Disabled | Blocked |
| R3 | Yes | Yes | Yes | Highlighted | Allowed |
| R4 | Yes | Yes | No | Default | Allowed |

Check that every reachable combination has a result. Look for conflicting matches, unreachable rules, and defaults that hide unspecified behavior. For a matrix, label impossible combinations separately from unresolved ones. Split independent decisions when one table would obscure their meaning.

When history matters, show the starting state, event, guard, resulting state, and observable effects. Include rejected transitions when preserving state or preventing a side effect matters. A snapshot of a muted row alone cannot establish that selection survives.

## Dependencies and sequencing

Name the result each dependent step consumes. For a branching workflow, label decision edges with the conditions that select them and joins with the results they require. Keep simple dependencies inline.

For example, renderer work and keyboard integration can proceed independently once the activation rule is settled. The combined interaction check needs both changes. A renderer-only check can run as soon as rendering is available.

## Instruction precision

Replace “consider reusing the renderer where appropriate” according to what the evidence supports.

| Status | Instruction |
| --- | --- |
| Confirmed decision | Reuse the row renderer and update its appearance selection. |
| Conditional action | If the renderer caches appearance, invalidate it when availability changes. |
| Unverified assumption | Confirm that the renderer receives availability changes before relying on its refresh path. |
| Open decision | Ask the product owner which appearance wins for an unavailable selected row before implementing that case. |
| Implementation discretion | Choose the lookup technique that fits the renderer while preserving the specified precedence. |

## Verification alignment

Use the specification as the test matrix. Reference stable rule names or step identifiers and describe the setup, observation, and failure each additional check covers. Keep expected results in the specification so revisions have one place to update.

The following verification step could appear in §3.3.

> Exercise R1–R4 through the existing row fixture. Compare appearance and activation with §2.3. Include a selected, enabled row that becomes unavailable and then available again (R3 → R1 → R3). Attempt activation through both input paths during R1 and observe the action handler. Verify the return to R3 without reselecting the row.

The transition checks persistence across events. The two input paths check distinct callers. Reuse existing coverage for any of these cases it already exercises.
