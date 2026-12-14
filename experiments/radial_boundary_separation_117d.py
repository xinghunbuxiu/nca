"""Inspect every edge of a radial polygon and its worst-penetration cut."""
from nca.radial_boundary_separation import analyze_radial_boundary


def main():
    report = analyze_radial_boundary(
        [0.0] * 16, body_center=(0.0, 0.0), body_radius=1.0,
        obstacle_center=(1.25, 0.0), obstacle_radius=0.45,
    )
    print({
        "status": report.status,
        "segment_count": len(report.segments),
        "penetrating_segments": report.penetrating_segment_indices,
        "minimum_clearance": round(report.minimum_clearance, 12),
        "worst_segment": report.worst_segment_index,
        "cut_interpolation": None if report.suggested_cut is None
            else round(report.suggested_cut.interpolation, 12),
        "cut_normal": None if report.suggested_cut is None else report.suggested_cut.normal,
        "qp_solved": False,
        "whole_boundary_certified": report.status == "no_penetration",
    })


if __name__ == "__main__":
    main()
