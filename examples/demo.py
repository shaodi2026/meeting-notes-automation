"""End-to-end demo: parse a transcript, extract points and actions,
render brief notes and export the action tracker as CSV.

Run from the repository root:
    PYTHONPATH=src python examples/demo.py
"""
from datetime import date

from meeting_notes_automation import (
    ActionTracker,
    extract_actions,
    extract_points,
    generate_brief,
    parse_transcript,
)

TRANSCRIPT = """\
[00:01:05] Alice: We decided to launch the beta next week.
[00:02:10] Bob: There is a risk that the payment API delay blocks the release.
[00:03:20] Carol: @Dave please prepare the release notes by 2026-12-18.
[00:04:00] Dave: I will submit the test report by 12-20.
[00:05:30] Alice: 由王小明负责跟进客户反馈，本周五前完成。
[00:06:15] Bob: The onboarding flow looks good overall.
"""

REFERENCE_DATE = date(2026, 12, 14)  # a Monday


def main() -> None:
    utterances = parse_transcript(TRANSCRIPT)
    points = extract_points(utterances)
    actions = extract_actions(utterances, reference_date=REFERENCE_DATE)

    print("=== Brief meeting notes ===")
    print(generate_brief(points, actions, title="Beta Launch Meeting", meeting_date=REFERENCE_DATE))

    tracker = ActionTracker(actions)
    tracker.update_status(1, "in_progress")
    overdue = tracker.mark_overdue(date(2026, 12, 21))
    print(f"Overdue after 2026-12-21 check: {[a.id for a in overdue]}")
    print("=== Action tracker CSV ===")
    print(tracker.to_csv_string(), end="")


if __name__ == "__main__":
    main()
