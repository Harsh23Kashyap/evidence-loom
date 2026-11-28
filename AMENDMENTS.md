# Prospective clarifications

All entries below precede actual feature scoring, fitting, development selection and held-out outcomes. No scientific freeze has happened yet.

- Input acquisition confirmed989 QA groups,839 official training and150 official test groups, six outputs each. Exactly587/252 training groups are assigned by the declared hash order. The input-only near-duplicate graph has989 singleton components; all QA annotation intervals match their source text exactly. These are intake checks, not detector outcomes.
- The protocol review clarified the selection sequence: evidence lambda first, its answer-level schedule second, strongest control third. Any failed/nonfinite declared lambda in any grid makes the whole planned study inconclusive.
- Independent executable review found that an undefined bootstrap denominator must preserve all other draws. The producer now retains6,000 positions, null for an undefined value plus its index, and forces an inconclusive/null-interval result without discarding defined values. An authored fixture checks one undefined and5,999 defined positions.
- The same review found that a constant fractional column can have a tiny nonzero NumPy standard deviation from reduction roundoff. Exactly equal min/max now identifies the constant column, its mean uses the actual value and its scale is 1. An authored1/3 constant fixture checks this behavior. Feature 6 means `log1p` of the DISTINCT content-token count.
- Before scoring, numeric reconstruction tolerances are declared as absolute/relative 1e-10, scalar stationarity<=1e-8+1e-12, and exact integer/ID/order/budget/bootstrap checks. Before held-out scoring the independent local raw-source development report must pass, match all eight development hashes/freeze, be sealed in the lock and be committed with it.

- To make exact rank ties reproducible across BLAS and the independent scalar scorer, every policy score is rounded with `round(float(score),10)` only when ranking. The answer schedule quantizes its maximum raw risk; secondary AUROC uses the same rule. Raw features/predictions remain unchanged. Exact binary half-even and near-tie/equal-budget fixtures exercise the rule. Any rounding-boundary disagreement still fails validation; it cannot be silently repaired. This was approved before any feature or outcome scoring.

These corrections were made before outcomes. They are not evidence of positive performance or external preregistration.
