# SEGMENTATION-11 Candidate Relationship Network — Results 01

## Evidence boundary

This is a project-authored controlled fixture, not a natural-language corpus. It validates graph construction, relation preservation, and provenance retention only. It does not establish wordhood, morphology, semantic identity, segmentation accuracy, or P2 qualification. No external corpus was downloaded; real-corpus P2 remains blocked.

## Implementation boundary

The graph's node unit is a candidate occurrence, not a normalized candidate string. Each occurrence preserves:

- `occurrence_id` and `candidate_id`
- half-open `start` / `end` span and exact surface
- `observation_id`
- `event_id`
- `source_node_id`
- `timestamp`
- `context`

Every edge carries both endpoint observation, event, and source-node identifiers. Repeated surface forms from different observations remain distinct nodes. The graph does not count repetition as independent evidence and does not collapse copied records.

The graph reports all qualifying relations without a winner, composite score, or segmentation path. Containment is directed; overlap, competition, adjacency, co-occurrence, and cross-observation similarity links are represented as pairwise relations. Connected components are computed over the undirected projection of all relations and therefore describe graph connectivity only.

## Controlled fixture result

The fixture contains 12 occurrence nodes and 17 edges across 3 connected components.

| Relation | Edges |
|---|---:|
| `adjacency_composition` | 1 |
| `containment` | 1 |
| `cross_observation_shared_subsequence` | 5 |
| `partial_overlap` | 1 |
| `same_observation_cooccurrence` | 1 |
| `same_span_competition` | 1 |
| `same_span_same_surface` | 1 |
| `same_surface_distinct_observation` | 6 |

The authored examples preserve:
- crossing spans `云舟` [0,2) and `舟港` [1,3) as a partial-overlap relation;
- containment of `青石` [0,2) inside `青石桥` [0,3);
- two distinct candidates competing on one exact span;
- adjacent candidates as a composition relation;
- separated candidates in one observation as co-occurrence;
- identical `云舟` surfaces from separate observations as separate nodes with separate event/source/time/context provenance.

The five cross-observation shared-subsequence links arise from the explicit minimum LCS threshold of two codepoints. These links intentionally expose potential over-connection: they can join structurally similar surfaces without proving that they are the same reusable unit. The connected components must not be interpreted as lexical classes.

## Verification

The SEG-11 Sequence Dependence workflow passed on the corrected branch head and uploaded the machine-readable graph and Markdown report. Its relationship-network test suite covers overlap, containment, same-span competition, adjacency versus co-occurrence, repeated surface provenance, cross-observation shared subsequences, isolated components, and invalid spans.

The first workflow run at the intermediate workflow commit exposed a fixture-design error: the purported crossing span was actually contained by the outer span. The test fixture was corrected to use a genuinely crossing interval, then the specialized workflow passed on the corrected commit. The implementation was not changed to hide or reinterpret that failure.

## Next research question

The next useful diagnostic is not a larger similarity score. It is relation stability under provenance-preserving observation perturbations: determine which graph edges persist when context changes, duplicate/copy records are introduced, observation order changes, and candidate inventory changes. Keep source/event identity separate from repeated surface frequency, and continue to avoid a unique segmentation path.
