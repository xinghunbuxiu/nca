import unittest

from nca.embodied_world import PerceivedObject
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


def contact(observation_id, angle_degrees, strain):
    import math
    angle = math.radians(angle_degrees)
    return PerceivedObject(
        observation_id=observation_id,
        sequence=1,
        features=(),
        position=(0.0, 0.0),
        contact=True,
        mechanical_strain=strain,
        body_surface_location=(math.cos(angle), math.sin(angle)),
    )


class LocalTissueState109Tests(unittest.TestCase):
    def make_tissue(self):
        return SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=8, response_rate=0.5)
        )

    def test_contacts_in_same_sector_share_one_merged_tissue_state(self):
        tissue = self.make_tissue()
        contacts = (
            contact("contact-a", 2.0, 0.3),
            contact("contact-b", 12.0, 0.9),
        )
        filtered, frame = tissue.filter_perceptions(contacts)

        self.assertEqual(frame.external_sector_strains[0], 0.9)
        self.assertEqual(frame.internal_sector_strains[0], 0.45)
        self.assertEqual(
            [item.mechanical_strain for item in filtered],
            [0.45, 0.45],
        )

    def test_different_sectors_have_independent_state_histories(self):
        tissue = self.make_tissue()
        for _ in range(4):
            tissue.filter_perceptions((contact("a", 2.0, 0.8),))

        frame = tissue.update((0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))
        self.assertGreater(frame.internal_sector_strains[0], 0.0)
        self.assertEqual(frame.internal_sector_strains[1], 0.0)

    def test_moving_contact_leaves_history_in_old_sector(self):
        tissue = self.make_tissue()
        for _ in range(4):
            tissue.filter_perceptions((contact("moving", 2.0, 0.8),))

        filtered, frame = tissue.filter_perceptions(
            (contact("moving", 50.0, 0.6),)
        )

        self.assertGreater(frame.internal_sector_strains[0], 0.0)
        self.assertGreater(frame.internal_sector_strains[1], 0.0)
        self.assertNotEqual(
            frame.internal_sector_strains[0],
            frame.internal_sector_strains[1],
        )
        self.assertEqual(filtered[0].mechanical_strain, frame.internal_sector_strains[1])

    def test_same_sector_contact_count_cannot_be_recovered_from_filtered_state(self):
        one = self.make_tissue()
        two = self.make_tissue()
        one_filtered, one_frame = one.filter_perceptions(
            (contact("single", 5.0, 0.8),)
        )
        two_filtered, two_frame = two.filter_perceptions((
            contact("first", 2.0, 0.4),
            contact("second", 12.0, 0.8),
        ))

        self.assertEqual(one_frame.internal_sector_strains, two_frame.internal_sector_strains)
        self.assertEqual(one_filtered[0].mechanical_strain, two_filtered[0].mechanical_strain)
        self.assertEqual(
            one_filtered[0].mechanical_strain,
            two_filtered[0].mechanical_strain,
        )


if __name__ == "__main__":
    unittest.main()
