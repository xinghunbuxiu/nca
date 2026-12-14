"""Run controlled contact-arc projection and material-history comparisons."""
import math

from nca.circle_contact_geometry import circle_surface_contact_patch
from nca.contact_arc_material_coverage import ContactArcInput, ContactArcMaterialField


def patch(angle=0.0, object_radius=0.2, distance=0.6):
    return circle_surface_contact_patch(
        body_center=(0.0, 0.0), body_radius=0.5,
        object_center=(distance * math.cos(angle), distance * math.sin(angle)),
        object_radius=object_radius,
    )


def summarize(name, frame, spacing):
    covered = sum(value > 0.0 for value in frame.union_coverage)
    print({
        "case": name,
        "tick": frame.tick,
        "covered_cells": covered,
        "integrated_geometric_coverage": round(sum(frame.union_coverage) * spacing, 6),
        "max_overlap_count": max(frame.overlap_count, default=0),
        "state_sum": round(sum(frame.internal_state), 6),
    })


def main():
    field = ContactArcMaterialField(radius=0.5, sample_count=64, response_rate=0.5)
    summarize("narrow_arc", field.update((ContactArcInput("narrow", patch(object_radius=0.08)),)),
              field.sample_spacing)
    summarize("wide_arc", field.update((ContactArcInput("wide", patch(object_radius=0.3)),)),
              field.sample_spacing)
    summarize("moved_arc", field.update((ContactArcInput("moving", patch(angle=math.pi)),)),
              field.sample_spacing)
    summarize("two_overlapping_sources", field.update((
        ContactArcInput("object_A", patch(angle=0.0)),
        ContactArcInput("object_B", patch(angle=0.05)),
    )), field.sample_spacing)
    summarize("no_contact_recovery", field.update(()), field.sample_spacing)


if __name__ == "__main__":
    main()
