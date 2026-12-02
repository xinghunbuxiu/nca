## 2026-12-02 — NCA-2.0j multi-signal merge diagnostics and explicit abstention

### Question and decomposition
NCA-2.0i showed that a single mutual-nearest geometric signal partly repairs elongated fragmentation but worsens pairwise F1 in overlapping distinct groups. Test whether local bridge support, repeated-resampling stability, and feature-space stress robustness add useful evidence. Compare each signal alone, two-of-three consensus, and all-three conservative abstention.

### Hypotheses
- H1: auxiliary signals may reduce false merges in ambiguous overlap cases.
- H2: consensus may also suppress legitimate repairs and preserve fragmentation.
- H3: signals may be correlated and confidently agree on a wrong proposal; do not call them independent evidence without measurement.

### Predeclared protocol
- Four synthetic scenarios × eight deterministic seeds (21–28).
- Geometry candidate: NCA-2.0i mutual-nearest pair, normalized gap threshold 1.5.
- Bridge: directed kNN cross-edge fraction, k=3, threshold 0.08.
- Resampling: eight 80% subsamples; member-Jaccard matching; proposal must persist in >=75%.
- Feature-space stress: anisotropic scales (0.5,2.0) and (2.0,0.5); candidate must survive both.
- Policies: geometry only; each auxiliary signal alone; two-of-three consensus; all-three conservative.
- Labels are used only for post-decision scoring. Production ConceptLearner is unchanged.

### Implementation
- Added `experiments/evaluate_multi_signal_merge.py`.
- Added `tests/test_multi_signal_merge.py`.
- Added bilingual protocol docs.
- CI runs the dedicated tests/evaluator and uploads a JSON artifact.
- This entry is a protocol/implementation record; numerical results and exact commit/CI evidence will be appended only after the matching HEAD passes.

### Failure/correction record
- NCA-2.0i's overlap false-merge counterexample remains the motivating failure; it is not removed or reframed as success.
- NCA-2.0j deliberately does not interpret agreement among signals as proof of truth or statistical independence.

### Limitations
- Synthetic 2D data only; eight seeds and fixed thresholds are exploratory.
- Resampling stability is protocol-specific.
- Anisotropic scaling does not learn feature relevance.
- No production auto-merge and no semantic/causal/general-intelligence claim.

### Child-facing learning seed
Three clues help a child decide whether two map pieces belong together: a road bridge across the border, stability when some houses are hidden, and robustness when the map is stretched. When clues conflict, leave the pieces separate and mark “not sure.” The analogy is not the NCA mechanism itself.

### Next
Run dedicated tests and full CI. Inspect signal agreement and trade-offs per scenario. If consensus fails to reduce false merges without unacceptable loss of legitimate repairs, retain abstention and investigate better independent evidence rather than tune thresholds against hidden labels.
