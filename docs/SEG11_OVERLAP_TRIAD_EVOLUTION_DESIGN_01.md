# SEG-11 Overlap Triad Evolution — Design 01

## Question

How do exact three-candidate overlap motifs appear, change topology, and recur across timestamped observation snapshots?

## Method

- Partition occurrence rows by exact timestamp; each timestamp is one snapshot.
- Run the frozen triad enumerator independently on each snapshot.
- Identify motif signatures by ordered candidate identities, normalized span geometry, edge relations/direction, and topology class.
- Record first observation, consecutive re-observation, and re-observation after a gap.
- Preserve every triad instance and its occurrence-level provenance.

## Boundaries

A motif not observed in a snapshot is not assumed deleted or structurally impossible. A recurrence after a gap is not called continuous persistence. Snapshot recurrence is not independent-evidence accounting; event lineage and source independence remain separate audits. No winner, path, or linguistic interpretation is produced. Authored fixture only; P2 remains blocked.
