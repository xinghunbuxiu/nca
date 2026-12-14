"""Inspect exact boundary-arc geometry for representative circle overlaps."""
import math
from nca.circle_contact_geometry import circle_surface_contact_patch


def main():
    cases = {
        "external_tangent": ((0.7, 0.0), 0.5, 0.2),
        "partial_overlap": ((0.6, 0.0), 0.5, 0.2),
        "full_surface_coverage": ((0.1, 0.0), 0.5, 0.7),
        "object_inside_body": ((0.1, 0.0), 0.5, 0.2),
        "concentric_full_coverage": ((0.0, 0.0), 0.5, 0.8),
    }
    for name, (center, body_radius, object_radius) in cases.items():
        result = circle_surface_contact_patch(
            body_center=(0.0, 0.0), body_radius=body_radius,
            object_center=center, object_radius=object_radius,
        )
        print({
            "case": name,
            "has_surface_patch": result is not None,
            "covers_entire_surface": result.covers_entire_surface if result else False,
            "center_angle_local": round(result.center_angle_local, 6)
                if result and result.center_angle_local is not None else None,
            "half_angle": round(result.half_angle, 6) if result else None,
            "arc_length": round(result.arc_length, 6) if result else 0.0,
            "circumference_fraction": round(result.arc_length / (2 * math.pi * body_radius), 6)
                if result else 0.0,
        })


if __name__ == "__main__":
    main()
