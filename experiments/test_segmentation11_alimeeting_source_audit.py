import json
import tempfile
import unittest
from pathlib import Path

from experiments.segmentation11_alimeeting_source_audit import (
    audit_file, audit_tree, parse_textgrid,
)


TEXTGRID = '''File type = "ooTextFile"
Object class = "TextGrid"

xmin = 0
xmax = 2.0
tiers? <exists>
size = 1
item []:
    item [1]:
        class = "IntervalTier"
        name = "SPK0093"
        xmin = 0
        xmax = 2.0
        intervals: size = 2
        intervals [1]:
            xmin = 0
            xmax = 1.0
            text = "你好<$>世界"
        intervals [2]:
            xmin = 1.0
            xmax = 2.0
            text = "啊 是"
'''


class AliMeetingSourceAuditTests(unittest.TestCase):
    def test_parser_counts_without_returning_transcript(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.TextGrid"
            path.write_text(TEXTGRID, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["interval_count"], 2)
        self.assertEqual(parsed["speaker_ids"], ["SPK0093"])
        self.assertEqual(parsed["internal_whitespace_interval_count"], 1)
        self.assertEqual(parsed["marker_counts"], {"<$>": 1})
        self.assertNotIn("你好", json.dumps(parsed, ensure_ascii=False))
        self.assertNotIn("啊 是", json.dumps(parsed, ensure_ascii=False))

    def test_near_field_filename_and_tier_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "Train_Ali_near"
            folder.mkdir()
            path = folder / "R0003_M0046_F_SPK0093.TextGrid"
            path.write_text(TEXTGRID, encoding="utf-8")
            row = audit_file(path)
        self.assertEqual(row["split"], "Train")
        self.assertEqual(row["view"], "near")
        self.assertEqual(row["meeting_id"], "0046")
        self.assertEqual(row["tier_speaker_ids"], ["SPK0093"])
        self.assertNotIn("FILENAME_TIER_SPEAKER_MISMATCH", row["findings"])

    def test_mismatched_speaker_is_flagged(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "Train_Ali_near"
            folder.mkdir()
            path = folder / "R0003_M0046_F_SPK0001.TextGrid"
            path.write_text(TEXTGRID, encoding="utf-8")
            row = audit_file(path)
        self.assertIn("FILENAME_TIER_SPEAKER_MISMATCH", row["findings"])

    def test_speaker_reuse_across_splits_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for split in ("Train", "Eval"):
                folder = root / f"{split}_Ali_near"
                folder.mkdir()
                path = folder / f"R0003_M0046_F_SPK0093.TextGrid"
                path.write_text(TEXTGRID, encoding="utf-8")
            report = audit_tree(root)
        self.assertEqual(report["cross_split_speaker_count"], 1)
        self.assertEqual(report["cross_split_speaker_ids"], {"SPK0093": ["Eval", "Train"]})

    def test_transitive_meeting_speaker_component_crosses_splits(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixtures = [
                ("Train_Ali_near", "R0003_M0001_F_SPK0001.TextGrid", TEXTGRID.replace("SPK0093", "SPK0001")),
                ("Train_Ali_near", "R0003_M0002_F_SPK0001.TextGrid", TEXTGRID.replace("SPK0093", "SPK0001") + '''
    item [2]:
        class = "IntervalTier"
        name = "SPK0002"
        xmin = 0
        xmax = 2.0
        intervals: size = 0
'''),
                ("Eval_Ali_near", "R0003_M0003_F_SPK0002.TextGrid", TEXTGRID.replace("SPK0093", "SPK0002")),
            ]
            for folder_name, filename, content in fixtures:
                folder = root / folder_name
                folder.mkdir(exist_ok=True)
                (folder / filename).write_text(content, encoding="utf-8")
            report = audit_tree(root)
        self.assertEqual(report["meeting_speaker_component_count"], 1)
        self.assertEqual(report["cross_split_component_count"], 1)
        self.assertTrue(report["cross_split_components"][0]["cross_split"])

    def test_same_filename_meeting_numbers_in_different_splits_do_not_merge(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for split, speaker in (("Train", "SPK0001"), ("Eval", "SPK0002")):
                folder = root / f"{split}_Ali_near"
                folder.mkdir()
                content = TEXTGRID.replace("SPK0093", speaker)
                path = folder / f"R0003_M0046_F_{speaker}.TextGrid"
                path.write_text(content, encoding="utf-8")
            report = audit_tree(root)
        self.assertEqual(report["meeting_speaker_component_count"], 2)
        self.assertEqual(report["cross_split_component_count"], 0)
        self.assertEqual(
            report["meeting_key_scope"],
            "split+filename_room_id+filename_meeting_id",
        )

    def test_unknown_marker_payload_is_not_emitted(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "unknown.TextGrid"
            path.write_text(TEXTGRID.replace("<$>", "<PRIVATE_FRAGMENT_123>"), encoding="utf-8")
            parsed = parse_textgrid(path)
        rendered = json.dumps(parsed, ensure_ascii=False)
        self.assertNotIn("PRIVATE_FRAGMENT", rendered)
        self.assertEqual(parsed["unknown_marker_counts"], {"<unknown>": 1})
        self.assertEqual(parsed["marker_counts"]["<unknown>"], 1)

    def test_multiline_text_and_escaped_quotes_are_counted_without_emission(self):
        content = TEXTGRID.replace(
            '            text = "你好<$>世界"',
            '            text = "你好<$>\n世界"',
        ).replace('            text = "啊 是"', '            text = "啊 ""是"""')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "multiline.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        rendered = json.dumps(parsed, ensure_ascii=False)
        self.assertEqual(parsed["interval_count"], 2)
        self.assertEqual(parsed["multiline_text_interval_count"], 1)
        self.assertEqual(parsed["malformed_text_value_count"], 0)
        self.assertEqual(parsed["marker_counts"], {"<$>": 1})
        self.assertNotIn("你好", rendered)
        self.assertNotIn("啊", rendered)

    def test_unterminated_multiline_text_is_flagged_without_swallowing_next_interval(self):
        content = TEXTGRID.replace(
            '            text = "你好<$>世界"',
            '            text = "unterminated value',
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "unterminated.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["interval_record_count"], 2)
        self.assertEqual(parsed["interval_count"], 1)
        self.assertEqual(parsed["malformed_text_value_count"], 1)
        self.assertEqual(parsed["malformed_interval_count"], 1)

    def test_unquoted_interval_text_is_malformed(self):
        content = TEXTGRID.replace('text = "你好<$>世界"', 'text = 你好')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "unquoted.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["malformed_text_value_count"], 1)
        self.assertEqual(parsed["malformed_interval_count"], 1)
        self.assertEqual(parsed["interval_count"], 1)

    def test_interval_without_text_is_counted_as_malformed(self):
        malformed = TEXTGRID.replace('            text = "啊 是"\n', "")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "malformed.TextGrid"
            path.write_text(malformed, encoding="utf-8")
            parsed = parse_textgrid(path)
            folder = Path(temp) / "Train_Ali_near"
            folder.mkdir()
            audited = folder / "R0003_M0046_F_SPK0093.TextGrid"
            audited.write_text(malformed, encoding="utf-8")
            row = audit_file(audited)
        self.assertEqual(parsed["interval_record_count"], 2)
        self.assertEqual(parsed["interval_count"], 1)
        self.assertEqual(parsed["malformed_interval_count"], 1)
        self.assertIn("MALFORMED_INTERVAL_RECORDS", row["findings"])

    def test_far_near_views_are_reported_as_same_session_views(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for view, filename in (
                ("Train_Ali_far", "R0003_M0046.TextGrid"),
                ("Train_Ali_near", "R0003_M0046_F_SPK0093.TextGrid"),
            ):
                folder = root / view
                folder.mkdir()
                (folder / filename).write_text(TEXTGRID, encoding="utf-8")
            report = audit_tree(root)
        self.assertEqual(report["file_count"], 2)
        self.assertEqual(report["far_near_same_session_view_count"], 1)
        self.assertFalse(report["privacy"]["transcript_text_emitted"])
        self.assertFalse(report["privacy"]["source_files_modified"])


    def test_interval_tier_temporal_anomalies_are_counted(self):
        content = TEXTGRID.replace(
            '            xmin = 1.0\n            xmax = 2.0\n            text = "啊 是"',
            '            xmin = 0.5\n            xmax = 1.5\n            text = "啊 是"',
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "overlap.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
            folder = Path(temp) / "Train_Ali_near"
            folder.mkdir()
            audited = folder / "R0003_M0046_F_SPK0093.TextGrid"
            audited.write_text(content, encoding="utf-8")
            row = audit_file(audited)
        self.assertEqual(parsed["interval_tier_count"], 1)
        self.assertEqual(parsed["text_tier_count"], 0)
        self.assertEqual(parsed["overlapping_interval_pair_count"], 1)
        self.assertIn("OVERLAPPING_INTERVALS", row["findings"])

    def test_text_tier_points_are_not_counted_as_intervals(self):
        content = TEXTGRID.replace(
            '"IntervalTier"', '"TextTier"'
        ).replace(
            '        intervals: size = 2\n        intervals [1]:\n            xmin = 0\n            xmax = 1.0\n            text = "你好<$>世界"\n        intervals [2]:\n            xmin = 1.0\n            xmax = 2.0\n            text = "啊 是"',
            '        points: size = 1\n        points [1]:\n            number = 1.0\n            mark = "speaker event"',
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "text-tier.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["interval_tier_count"], 0)
        self.assertEqual(parsed["text_tier_count"], 1)
        self.assertEqual(parsed["point_record_count"], 1)
        self.assertEqual(parsed["interval_count"], 0)
        self.assertEqual(parsed["interval_record_count"], 0)

    def test_interval_gaps_and_invalid_duration_are_distinguished(self):
        content = TEXTGRID.replace(
            '            xmin = 1.0\n            xmax = 2.0\n            text = "啊 是"',
            '            xmin = 1.25\n            xmax = 1.0\n            text = "啊 是"',
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "gap-invalid.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["invalid_interval_duration_count"], 1)
        self.assertEqual(parsed["gap_between_interval_pair_count"], 0)

    def test_gap_between_valid_intervals_is_counted(self):
        content = TEXTGRID.replace(
            '            xmin = 1.0\n            xmax = 2.0\n            text = "啊 是"',
            '            xmin = 1.25\n            xmax = 2.0\n            text = "啊 是"',
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "gap.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["invalid_interval_duration_count"], 0)
        self.assertEqual(parsed["gap_between_interval_pair_count"], 1)


    def test_temporal_checks_do_not_merge_distinct_tiers_with_same_name(self):
        second_tier = '''
    item [2]:
        class = "IntervalTier"
        name = "SPK0093"
        xmin = 0
        xmax = 2.0
        intervals: size = 1
        intervals [1]:
            xmin = 1.5
            xmax = 2.0
            text = "second tier"
'''
        content = TEXTGRID + second_tier
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "duplicate-tier-name.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["interval_tier_count"], 2)
        self.assertEqual(parsed["overlapping_interval_pair_count"], 0)
        self.assertEqual(parsed["gap_between_interval_pair_count"], 0)


    def test_non_adjacent_overlap_is_detected_independent_of_source_order(self):
        content = TEXTGRID.replace(
            '        intervals: size = 2\n'
            '        intervals [1]:\n'
            '            xmin = 0\n'
            '            xmax = 1.0\n'
            '            text = "你好<$>世界"\n'
            '        intervals [2]:\n'
            '            xmin = 1.0\n'
            '            xmax = 2.0\n'
            '            text = "啊 是"',
            '        intervals: size = 3\n'
            '        intervals [1]:\n'
            '            xmin = 0\n'
            '            xmax = 10.0\n'
            '            text = "first"\n'
            '        intervals [2]:\n'
            '            xmin = 11.0\n'
            '            xmax = 12.0\n'
            '            text = "second"\n'
            '        intervals [3]:\n'
            '            xmin = 1.0\n'
            '            xmax = 2.0\n'
            '            text = "third"',
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "non-adjacent-overlap.TextGrid"
            path.write_text(content, encoding="utf-8")
            parsed = parse_textgrid(path)
        self.assertEqual(parsed["overlapping_interval_pair_count"], 1)
        self.assertEqual(parsed["out_of_order_interval_count"], 1)
        self.assertEqual(parsed["gap_between_interval_pair_count"], 1)


if __name__ == "__main__":
    unittest.main()
