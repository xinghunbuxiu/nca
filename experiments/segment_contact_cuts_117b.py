"""Demonstrate the local guarantee and limits of one segment contact cut."""
from nca.segment_contact_cuts import generate_segment_contact_cut


def main():
    for count in (8, 16, 32):
        result = generate_segment_contact_cut(
            [0.0] * count,
            segment_index=0,
            interpolation=0.5,
            body_center=(0.0, 0.0),
            body_radius=1.0,
            obstacle_center=(1.3, 0.0),
            obstacle_radius=0.5,
            safety_gap=1e-5,
        )
        if result is None:
            print({"samples": count, "status": "no_cut_needed"})
            continue
        print({
            "samples": count,
            "status": "cut_generated",
            "segment": result.segment_index,
            "interpolation": result.interpolation,
            "current_distance": round(result.current_distance, 12),
            "required_distance": result.required_distance,
            "current_cut_slack": round(result.current_distance - result.required_distance, 12),
            "nonzero_coefficients": sum(abs(value) > 1e-14 for value in result.coefficients),
            "scope": "one interpolation point only; exact whole-segment check still required",
        })


if __name__ == "__main__":
    main()
