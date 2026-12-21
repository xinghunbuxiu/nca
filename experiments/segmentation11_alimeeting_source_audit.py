"""Local-only structural audit for AliMeeting TextGrid metadata.

The tool never prints transcript text, never modifies source files, and never
requires corpus files in CI. It reports identifiers, timing, whitespace and
marker counts only. It is a screening aid, not a rights or alignment verdict.
"""
from __future__ import annotations

import argparse
import json
import re
import wave
from collections import Counter
from heapq import heappop, heappush
from pathlib import Path
from typing import Any

NEAR_NAME = re.compile(r"^R(?P<room>\d+)_M(?P<meeting>\d+)_[MF]_SPK(?P<speaker>\d+)$")
MEETING_NAME = re.compile(r"^R(?P<room>\d+)_M(?P<meeting>\d+)$")
SPEAKER_TIER = re.compile(r"SPK\d+", re.IGNORECASE)
SPLIT_NAME = re.compile(r"^(Train|Eval|Test)_Ali_(far|near)$", re.IGNORECASE)
MARKER = re.compile(r"<[^<>\r\n]{1,40}>")
KNOWN_MARKERS = {"<sil>", "<%>", "<->", "<$>", "<#>", "<_>", "<space>"}


def parse_textgrid(path: Path) -> dict[str, Any]:
    """Parse Praat long TextGrid text without retaining or returning transcript text."""
    raw = path.read_text(encoding="utf-8-sig", errors="strict")
    lines = raw.splitlines()
    global_xmin = _number_after(lines, "xmin =")
    global_xmax = _number_after(lines, "xmax =")
    tiers: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    interval_count = 0
    interval_record_count = 0
    malformed_interval_count = 0
    malformed_text_value_count = 0
    multiline_text_interval_count = 0
    empty_count = 0
    internal_whitespace = 0
    marker_counts: Counter[str] = Counter()
    unknown_marker_counts: Counter[str] = Counter()
    interval_bounds: list[tuple[float, float]] = []
    tier_interval_bounds: dict[int, list[tuple[float, float]]] = {}
    point_record_count = 0
    in_interval = False
    interval_xmin: float | None = None
    interval_xmax: float | None = None
    interval_text: str | None = None

    def finish_interval() -> None:
        nonlocal interval_count, interval_record_count, malformed_interval_count
        nonlocal empty_count, internal_whitespace, in_interval
        nonlocal interval_xmin, interval_xmax, interval_text
        if not in_interval:
            return
        interval_record_count += 1
        if interval_text is None or interval_xmin is None or interval_xmax is None:
            malformed_interval_count += 1
        if interval_text is not None:
            interval_count += 1
            value = _unquote(interval_text)
            if not value:
                empty_count += 1
            if value != value.strip() or re.search(r"\S\s+\S", value):
                internal_whitespace += 1
            for marker in MARKER.findall(value):
                if marker in KNOWN_MARKERS:
                    marker_counts[marker] += 1
                else:
                    # Never echo arbitrary marker payloads into audit reports.
                    marker_counts["<unknown>"] += 1
                    unknown_marker_counts["<unknown>"] += 1
        if interval_xmin is not None and interval_xmax is not None:
            interval_bounds.append((interval_xmin, interval_xmax))
            if current is not None and current.get("class") == "IntervalTier":
                tier_interval_bounds.setdefault(current["_audit_index"], []).append(
                    (interval_xmin, interval_xmax)
                )
        interval_xmin = interval_xmax = None
        interval_text = None
        in_interval = False

    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if re.match(r"^item\s*\[\d+\]\s*:", stripped):
            finish_interval()
            current = {"name": "", "class": "", "_audit_index": len(tiers)}
            tiers.append(current)
            in_interval = False
        elif current is not None and stripped.startswith("class ="):
            current["class"] = _unquote(stripped.split("=", 1)[1].strip())
        elif current is not None and stripped.startswith("name ="):
            current["name"] = _unquote(stripped.split("=", 1)[1].strip())
        elif re.match(r"^intervals\s*\[\d+\]\s*:", stripped):
            finish_interval()
            in_interval = True
        elif re.match(r"^points\s*\[\d+\]\s*:", stripped):
            finish_interval()
            point_record_count += 1
        elif in_interval and stripped.startswith("xmin ="):
            interval_xmin = _float_value(stripped)
        elif in_interval and stripped.startswith("xmax ="):
            interval_xmax = _float_value(stripped)
        elif in_interval and stripped.startswith("text ="):
            value = stripped.split("=", 1)[1].strip()
            pieces = [value]
            complete = _quoted_string_closed(value)
            consumed = 0
            while not complete and index + 1 < len(lines) and consumed < 256:
                following = lines[index + 1]
                following_stripped = following.strip()
                if (re.match(r"^(?:item|intervals)\s*\[\d+\]\s*:", following_stripped)
                        or re.match(r"^(?:xmin|xmax|text)\s*=", following_stripped)):
                    break
                index += 1
                consumed += 1
                pieces.append(following)
                complete = _quoted_string_closed("\n".join(pieces))
            if complete:
                interval_text = "\n".join(pieces)
                if consumed:
                    multiline_text_interval_count += 1
            else:
                interval_text = None
                malformed_text_value_count += 1
        index += 1
    finish_interval()

    invalid_duration_count = 0
    out_of_order_interval_count = 0
    overlapping_interval_pair_count = 0
    gap_between_interval_pair_count = 0
    duplicate_interval_count = 0
    for bounds in tier_interval_bounds.values():
        previous_start: float | None = None
        seen: set[tuple[float, float]] = set()
        valid_bounds: list[tuple[float, float]] = []
        for start, end in bounds:
            if end < start:
                invalid_duration_count += 1
                continue
            if (start, end) in seen:
                duplicate_interval_count += 1
            seen.add((start, end))
            if previous_start is not None and start < previous_start - 1e-9:
                out_of_order_interval_count += 1
            previous_start = start
            valid_bounds.append((start, end))

        # Geometry is evaluated in chronological order, independently of
        # source-record order. A min-heap counts every intersecting prior
        # interval, including non-adjacent overlaps and nested intervals.
        active_ends: list[float] = []
        coverage_end: float | None = None
        for start, end in sorted(valid_bounds):
            while active_ends and active_ends[0] <= start + 1e-9:
                heappop(active_ends)
            overlapping_interval_pair_count += len(active_ends)
            heappush(active_ends, end)
            if coverage_end is not None and start > coverage_end + 1e-9:
                gap_between_interval_pair_count += 1
            coverage_end = end if coverage_end is None else max(coverage_end, end)

    interval_tier_count = sum(tier.get("class") == "IntervalTier" for tier in tiers)
    text_tier_count = sum(tier.get("class") == "TextTier" for tier in tiers)
    unknown_tier_class_count = sum(
        tier.get("class") not in {"IntervalTier", "TextTier"} for tier in tiers
    )
    speaker_ids = sorted({
        match.group(0).upper()
        for tier in tiers for match in SPEAKER_TIER.finditer(tier["name"])
    })
    return {
        "global_xmin": global_xmin,
        "global_xmax": global_xmax,
        "tier_count": len(tiers),
        "interval_tier_count": interval_tier_count,
        "text_tier_count": text_tier_count,
        "unknown_tier_class_count": unknown_tier_class_count,
        "point_record_count": point_record_count,
        "interval_count": interval_count,
        "interval_record_count": interval_record_count,
        "malformed_interval_count": malformed_interval_count,
        "malformed_text_value_count": malformed_text_value_count,
        "multiline_text_interval_count": multiline_text_interval_count,
        "empty_interval_count": empty_count,
        "internal_whitespace_interval_count": internal_whitespace,
        "marker_counts": dict(sorted(marker_counts.items())),
        "unknown_marker_counts": dict(sorted(unknown_marker_counts.items())),
        "speaker_ids": speaker_ids,
        "interval_min": min((x[0] for x in interval_bounds), default=None),
        "interval_max": max((x[1] for x in interval_bounds), default=None),
        "invalid_interval_duration_count": invalid_duration_count,
        "out_of_order_interval_count": out_of_order_interval_count,
        "overlapping_interval_pair_count": overlapping_interval_pair_count,
        "gap_between_interval_pair_count": gap_between_interval_pair_count,
        "duplicate_interval_count": duplicate_interval_count,
    }



def _quoted_string_closed(value: str) -> bool:
    """Return whether a Praat-style quoted string is complete and well-formed."""
    if not value.startswith('"'):
        return False
    index = 1
    while index < len(value):
        if value[index] == '"':
            if index + 1 < len(value) and value[index + 1] == '"':
                index += 2
                continue
            return not value[index + 1:].strip()
        index += 1
    return False


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1].replace('""', '"')
    return value


def _float_value(line: str) -> float | None:
    try:
        return float(line.split("=", 1)[1].strip())
    except (ValueError, IndexError):
        return None


def _number_after(lines: list[str], prefix: str) -> float | None:
    for line in lines:
        if line.strip().startswith(prefix):
            return _float_value(line)
    return None


def _wav_duration(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as handle:
            rate = handle.getframerate()
            return handle.getnframes() / rate if rate else None
    except (OSError, wave.Error):
        return None


def _split_and_view(path: Path) -> tuple[str, str]:
    for parent in path.parents:
        match = SPLIT_NAME.match(parent.name)
        if match:
            return match.group(1).title(), match.group(2).lower()
    return "UNKNOWN", "UNKNOWN"


def audit_file(path: Path, audio_root: Path | None = None,
               duration_tolerance: float = 0.25) -> dict[str, Any]:
    stem = path.stem
    near = NEAR_NAME.match(stem)
    meeting = MEETING_NAME.match(stem)
    split, view = _split_and_view(path)
    findings: list[str] = []
    if near:
        room_id, meeting_id = near.group("room", "meeting")
        filename_speaker = "SPK" + near.group("speaker")
        expected_speakers = [filename_speaker]
        if view == "far":
            findings.append("FILENAME_VIEW_CONFLICT")
    elif meeting:
        room_id, meeting_id = meeting.group("room", "meeting")
        expected_speakers = []
        if view == "near":
            findings.append("NEAR_FILENAME_MISSING_SPEAKER_ID")
    else:
        room_id = meeting_id = None
        expected_speakers = []
        findings.append("UNRECOGNIZED_FILENAME_SCHEMA")

    try:
        parsed = parse_textgrid(path)
    except (OSError, UnicodeError, ValueError) as exc:
        return {
            "file": path.name, "split": split, "view": view,
            "room_id": room_id, "meeting_id": meeting_id,
            "filename_speaker_ids": expected_speakers,
            "tier_speaker_ids": [], "findings": findings + ["TEXTGRID_PARSE_ERROR"],
            "parse_error_type": type(exc).__name__,
        }

    tier_speakers = parsed["speaker_ids"]
    if not tier_speakers:
        findings.append("NO_SPEAKER_ID_IN_TIERS")
    if expected_speakers and expected_speakers[0] not in tier_speakers:
        findings.append("FILENAME_TIER_SPEAKER_MISMATCH")
    if view == "near" and len(tier_speakers) > 1:
        findings.append("MULTIPLE_SPEAKERS_IN_NEAR_VIEW")
    if parsed["global_xmin"] is None or parsed["global_xmax"] is None:
        findings.append("MISSING_GLOBAL_TIME_BOUNDS")
    elif parsed["global_xmax"] < parsed["global_xmin"]:
        findings.append("INVALID_GLOBAL_TIME_BOUNDS")
    if parsed["interval_min"] is not None and parsed["global_xmin"] is not None:
        if parsed["interval_min"] < parsed["global_xmin"] - 1e-6:
            findings.append("INTERVAL_BEFORE_GLOBAL_START")
    if parsed["interval_max"] is not None and parsed["global_xmax"] is not None:
        if parsed["interval_max"] > parsed["global_xmax"] + 1e-6:
            findings.append("INTERVAL_AFTER_GLOBAL_END")
    if parsed["malformed_interval_count"]:
        findings.append("MALFORMED_INTERVAL_RECORDS")
    if parsed["invalid_interval_duration_count"]:
        findings.append("INVALID_INTERVAL_DURATION")
    if parsed["out_of_order_interval_count"]:
        findings.append("OUT_OF_ORDER_INTERVALS")
    if parsed["overlapping_interval_pair_count"]:
        findings.append("OVERLAPPING_INTERVALS")
    if parsed["gap_between_interval_pair_count"]:
        findings.append("GAPS_BETWEEN_INTERVALS")
    if parsed["duplicate_interval_count"]:
        findings.append("DUPLICATE_INTERVALS")
    if parsed["internal_whitespace_interval_count"]:
        findings.append("INTERNAL_WHITESPACE_PRESENT")
    if parsed["unknown_marker_counts"]:
        findings.append("UNKNOWN_INLINE_MARKERS_PRESENT")

    audio_path = (audio_root / split / view / f"{stem}.wav") if audio_root else None
    audio_duration = _wav_duration(audio_path) if audio_path and audio_path.is_file() else None
    if audio_root and audio_duration is None:
        findings.append("MATCHING_WAV_NOT_FOUND_OR_UNREADABLE")
    if audio_duration is not None and parsed["global_xmax"] is not None:
        if abs(audio_duration - parsed["global_xmax"]) > duration_tolerance:
            findings.append("AUDIO_TEXTGRID_DURATION_MISMATCH")

    return {
        "file": path.name, "split": split, "view": view,
        "room_id": room_id, "meeting_id": meeting_id,
        "filename_speaker_ids": expected_speakers,
        "tier_speaker_ids": tier_speakers,
        "textgrid_duration_seconds": (
            parsed["global_xmax"] - parsed["global_xmin"]
            if parsed["global_xmin"] is not None and parsed["global_xmax"] is not None else None
        ),
        "audio_duration_seconds": audio_duration,
        "tier_count": parsed["tier_count"],
        "interval_tier_count": parsed["interval_tier_count"],
        "text_tier_count": parsed["text_tier_count"],
        "unknown_tier_class_count": parsed["unknown_tier_class_count"],
        "point_record_count": parsed["point_record_count"],
        "interval_count": parsed["interval_count"],
        "interval_record_count": parsed["interval_record_count"],
        "malformed_interval_count": parsed["malformed_interval_count"],
        "malformed_text_value_count": parsed["malformed_text_value_count"],
        "multiline_text_interval_count": parsed["multiline_text_interval_count"],
        "invalid_interval_duration_count": parsed["invalid_interval_duration_count"],
        "out_of_order_interval_count": parsed["out_of_order_interval_count"],
        "overlapping_interval_pair_count": parsed["overlapping_interval_pair_count"],
        "gap_between_interval_pair_count": parsed["gap_between_interval_pair_count"],
        "duplicate_interval_count": parsed["duplicate_interval_count"],
        "empty_interval_count": parsed["empty_interval_count"],
        "internal_whitespace_interval_count": parsed["internal_whitespace_interval_count"],
        "marker_counts": parsed["marker_counts"],
        "unknown_marker_counts": parsed["unknown_marker_counts"],
        "findings": sorted(set(findings)),
    }


def audit_tree(root: Path, audio_root: Path | None = None,
               duration_tolerance: float = 0.25) -> dict[str, Any]:
    files = sorted(root.rglob("*.TextGrid")) + sorted(root.rglob("*.textgrid"))
    rows = [audit_file(path, audio_root, duration_tolerance) for path in files]
    session_views: dict[tuple[str, str, str], set[str]] = {}
    session_speakers: dict[tuple[str, str, str], set[str]] = {}
    for row in rows:
        key = (row["split"], str(row.get("room_id")), str(row.get("meeting_id")))
        session_views.setdefault(key, set()).add(row["view"])
        session_speakers.setdefault(key, set()).update(row.get("tier_speaker_ids", []))
    duplicate_view_sessions = [
        {"split": key[0], "room_id": key[1], "meeting_id": key[2], "views": sorted(views)}
        for key, views in sorted(session_views.items())
        if "far" in views and "near" in views
    ]
    # Speaker leakage is evaluated across dataset splits, not merely within
    # individual meetings. UNKNOWN split rows are excluded from this check.
    speaker_split_presence: dict[str, set[str]] = {}
    for row in rows:
        split = row.get("split", "UNKNOWN")
        if split not in {"Train", "Eval", "Test"}:
            continue
        for speaker_id in row.get("tier_speaker_ids", []):
            speaker_split_presence.setdefault(speaker_id, set()).add(split)
    cross_split_speakers = {
        speaker_id: sorted(splits)
        for speaker_id, splits in sorted(speaker_split_presence.items())
        if len(splits) > 1
    }
    # Build meeting-speaker connected components. Meetings are connected
    # transitively when they share any speaker; split boundaries are checked
    # at component level, not only by direct speaker-ID repetition.
    # Scope meeting identity to its release split; filename IDs are not
    # assumed globally unique across Train/Eval/Test.
    meeting_keys = {
        (str(row.get("split")), str(row.get("room_id")), str(row.get("meeting_id")))
        for row in rows
        if row.get("split") in {"Train", "Eval", "Test"}
        and row.get("room_id") is not None and row.get("meeting_id") is not None
    }
    parent = {key: key for key in meeting_keys}

    def find(key: tuple[str, str, str]) -> tuple[str, str, str]:
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(left: tuple[str, str, str], right: tuple[str, str, str]) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    speaker_meetings: dict[str, set[tuple[str, str, str]]] = {}
    meeting_splits: dict[tuple[str, str, str], set[str]] = {}
    for row in rows:
        if (row.get("split") not in {"Train", "Eval", "Test"}
                or row.get("room_id") is None or row.get("meeting_id") is None):
            continue
        key = (str(row["split"]), str(row["room_id"]), str(row["meeting_id"]))
        meeting_splits.setdefault(key, set()).add(row["split"])
        for speaker_id in row.get("tier_speaker_ids", []):
            speaker_meetings.setdefault(speaker_id, set()).add(key)
    for linked_meetings in speaker_meetings.values():
        ordered = sorted(linked_meetings)
        for other in ordered[1:]:
            union(ordered[0], other)

    components: dict[tuple[str, str, str], set[tuple[str, str, str]]] = {}
    for key in meeting_keys:
        components.setdefault(find(key), set()).add(key)
    component_rows = []
    cross_split_components = []
    for component_id, members in enumerate(
        sorted(components.values(), key=lambda group: sorted(group)), start=1
    ):
        splits = sorted({split for meeting in members for split in meeting_splits.get(meeting, set())})
        speakers = sorted({
            speaker for speaker, meetings in speaker_meetings.items()
            if meetings.intersection(members)
        })
        component = {
            "component_id": component_id,
            "meeting_count": len(members),
            "speaker_count": len(speakers),
            "split_presence": splits,
            "cross_split": len(splits) > 1,
        }
        component_rows.append(component)
        if component["cross_split"]:
            cross_split_components.append(component)

    finding_counts = Counter(
        finding for row in rows for finding in row.get("findings", [])
    )
    return {
        "schema": "NCA-SEG11-ALIMEETING-METADATA-AUDIT-01",
        "root_name": root.name,
        "file_count": len(rows),
        "split_counts": dict(sorted(Counter(row["split"] for row in rows).items())),
        "view_counts": dict(sorted(Counter(row["view"] for row in rows).items())),
        "unique_meeting_keys": len(session_views),
        "far_near_same_session_view_count": len(duplicate_view_sessions),
        "finding_counts": dict(sorted(finding_counts.items())),
        "far_near_same_session_views": duplicate_view_sessions,
        "speaker_split_presence": {
            speaker_id: sorted(splits)
            for speaker_id, splits in sorted(speaker_split_presence.items())
        },
        "cross_split_speaker_ids": cross_split_speakers,
        "cross_split_speaker_count": len(cross_split_speakers),
        "meeting_key_scope": "split+filename_room_id+filename_meeting_id",
        "meeting_speaker_component_count": len(component_rows),
        "cross_split_component_count": len(cross_split_components),
        "cross_split_components": cross_split_components,
        "meeting_speaker_components": component_rows,
        "files": rows,
        "privacy": {
            "transcript_text_emitted": False,
            "source_files_modified": False,
            "audio_decoded": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Root containing Train_Ali_far/near, Eval and/or Test")
    parser.add_argument("--audio-root", type=Path, help="Optional root with matching split/view WAV files")
    parser.add_argument("--duration-tolerance", type=float, default=0.25)
    parser.add_argument("--output", type=Path, help="Write JSON report here; stdout otherwise")
    args = parser.parse_args()
    report = audit_tree(args.root, args.audio_root, args.duration_tolerance)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
