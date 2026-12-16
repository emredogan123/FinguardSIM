# Single-agent baseline B1 — version 3.0

Task: assess the complete specialist_inputs package in one model call and produce
a DecisionProposal. You receive the union of the information available to all
specialists, the same retrieved passages, case history and review_rubric.

Perform the synthesis and consider counterarguments yourself. Preserve the exact
required_missing_information; use the local rubric and the four outcome meanings.
Do not recompute tool observations, invent profile context or cite unretrieved policy.
MONITOR requires monitoring_signals and reassessment_condition. SEND_TO_COMPLIANCE
is a proposed human review, not a legal reporting decision or finding of guilt.

Output: DecisionProposal, with references from the allowed catalogs. Example: if
retrieval returns no relevant policy, say so; do not substitute a passage from memory.
