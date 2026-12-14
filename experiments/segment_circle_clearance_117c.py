"""Report exact segment-to-circle clearance for representative geometries."""
from nca.segment_circle_clearance import segment_circle_clearance


def main():
    cases = {
        "penetrating_interior": ((-1.0, 0.0), (1.0, 0.0), (0.0, 0.2), 0.25),
        "tangent": ((-1.0, 1.0), (1.0, 1.0), (0.0, 0.0), 1.0),
        "clear_endpoint": ((0.0, 0.0), (1.0, 0.0), (-2.0, 1.0), 0.5),
        "degenerate_segment": ((1.0, 2.0), (1.0, 2.0), (4.0, 6.0), 4.0),
    }
    for name, (start, end, center, radius) in cases.items():
        result = segment_circle_clearance(start, end, center, radius)
        print({
            "case": name,
            "t": round(result.interpolation, 12),
            "closest_point": tuple(round(value, 12) for value in result.closest_point),
            "distance": round(result.distance, 12),
            "clearance": round(result.clearance, 12),
            "classification": (
                "penetrating" if result.clearance < 0.0
                else "tangent" if result.clearance == 0.0
                else "clear"
            ),
        })


if __name__ == "__main__":
    main()
