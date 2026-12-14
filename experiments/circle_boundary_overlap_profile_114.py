"""Compare sampled boundary overlap profiles for simple geometric contacts."""
from nca.circle_boundary_overlap_profile import sample_circle_boundary_overlap


def main():
    scenarios = (
        ("no_contact", (3.0, 0.0), 0.75),
        ("shallow_partial_overlap", (1.7, 0.0), 0.75),
        ("deeper_partial_overlap", (1.35, 0.0), 0.75),
        ("off_axis_partial_overlap", (1.5, 0.5), 0.8),
        ("full_boundary_coverage", (0.0, 0.0), 1.5),
    )
    for name, object_center, object_radius in scenarios:
        profile = sample_circle_boundary_overlap(
            body_center=(0.0, 0.0), body_radius=1.0,
            object_center=object_center, object_radius=object_radius,
            sample_count=128,
        )
        print({
            "scenario": name,
            "contact_samples": profile.contact_sample_count,
            "maximum_geometric_overlap": round(profile.maximum_overlap_depth, 6),
            "sampled_depth_sum": round(sum(profile.overlap_depths), 6),
            "depth_profile": tuple(round(v, 4) for v in profile.overlap_depths),
        })


if __name__ == "__main__":
    main()
