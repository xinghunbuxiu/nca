"""Controlled split/merge/re-split/re-merge topology fixture."""
from tests.test_segmentation11_structural_lineage_generations import triad


def build_branch_merge_factorial_fixture():
    """Six snapshots; every intended edge is induced by candidate intersection."""
    rows = []
    snapshots = [
        ("A0", "2026-12-01T00:00:00Z", [("A0", ("A", "B", "C"), [])]),
        ("A1", "2026-12-02T00:00:00Z", [
            ("A1", ("A", "B", "D"), ["event-A0"]),
            ("A2", ("B", "C", "E"), ["event-A0"]),
        ]),
        ("A2", "2026-12-03T00:00:00Z", [
            ("B1", ("A", "D", "F"), ["event-A1"]),
            ("B2", ("B", "E", "G"), ["event-A1", "event-A2"]),
            ("B3", ("C", "E", "H"), ["event-A2"]),
        ]),
        ("A3", "2026-12-04T00:00:00Z", [
            ("C0", ("A", "B", "E"), ["event-B1", "event-B2", "event-B3"]),
        ]),
        ("A4", "2026-12-05T00:00:00Z", [
            ("D1", ("A", "D", "F"), ["event-C0"]),
            ("D2", ("B", "E", "G"), ["event-C0"]),
        ]),
        ("A5", "2026-12-06T00:00:00Z", [
            ("E0", ("A", "B", "F"), ["event-D1", "event-D2"]),
        ]),
    ]
    for _, timestamp, motifs in snapshots:
        for observation, candidates, parents in motifs:
            rows.extend(triad(observation, timestamp, candidates, parents))
    return rows
