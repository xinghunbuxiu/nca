"""Probe fixed material-coordinate state under load movement."""
from nca.material_coordinate_state import CircularMaterialCoordinate, MaterialCoordinateStateField

def main():
    mapper = CircularMaterialCoordinate(radius=0.25)
    field = MaterialCoordinateStateField(radius=0.25, sample_count=32, response_rate=0.5)
    first = mapper.from_direction((1.0, 0.0))
    opposite = mapper.from_direction((-1.0, 0.0))
    for _ in range(4):
        field.update(((first, 0.8),))
    moved = field.update(((opposite, 0.6),))
    print({
        "circumference": round(mapper.circumference, 6),
        "sample_spacing": round(field.sample_spacing, 6),
        "old_location_state": round(moved.internal_states[0], 6),
        "new_location_state": round(moved.internal_states[field.sample_count // 2], 6),
        "old_location_load": moved.external_loads[0],
        "new_location_load": moved.external_loads[field.sample_count // 2],
    })

if __name__ == "__main__":
    main()
