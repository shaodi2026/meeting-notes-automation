import unittest
from datetime import date

from meeting_notes_automation.actions import (
    UNASSIGNED,
    extract_actions,
    extract_owner,
    parse_deadline,
)
from meeting_notes_automation.parser import parse_transcript

REF = date(2026, 12, 14)  # Monday


class TestOwnerExtraction(unittest.TestCase):
    def test_at_mention(self):
        self.assertEqual(extract_owner("@Dave please prepare notes"), "Dave")

    def test_chinese_by_pattern(self):
        self.assertEqual(extract_owner("由王小明负责跟进客户反馈"), "王小明")

    def test_chinese_owner_verb(self):
        self.assertEqual(extract_owner("李华负责整理文档"), "李华")

    def test_assigned_to(self):
        self.assertEqual(extract_owner("This is assigned to Emma"), "Emma")

    def test_will_pattern(self):
        self.assertEqual(extract_owner("Frank will prepare the slides"), "Frank")

    def test_self_commitment_uses_speaker(self):
        self.assertEqual(extract_owner("I will submit it", speaker="Grace"), "Grace")

    def test_chinese_self_commitment(self):
        self.assertEqual(extract_owner("我来处理这个问题", speaker="小李"), "小李")

    def test_unassigned_fallback(self):
        self.assertEqual(extract_owner("someone should look into this"), UNASSIGNED)


class TestDeadlineParsing(unittest.TestCase):
    def test_full_date(self):
        self.assertEqual(parse_deadline("due 2026-12-18", REF), date(2026, 12, 18))

    def test_short_date(self):
        self.assertEqual(parse_deadline("by 12-20", REF), date(2026, 12, 20))

    def test_chinese_full_date(self):
        self.assertEqual(parse_deadline("截止2026年12月25日", REF), date(2026, 12, 25))

    def test_chinese_short_date(self):
        self.assertEqual(parse_deadline("12月25日前完成", REF), date(2026, 12, 25))

    def test_tomorrow_chinese(self):
        self.assertEqual(parse_deadline("明天提交", REF), date(2026, 12, 15))

    def test_day_after_tomorrow(self):
        self.assertEqual(parse_deadline("后天完成", REF), date(2026, 12, 16))

    def test_this_friday(self):
        # REF is Monday 2026-12-14, so 本周五 is 2026-12-18.
        self.assertEqual(parse_deadline("本周五前完成", REF), date(2026, 12, 18))

    def test_next_friday_chinese(self):
        self.assertEqual(parse_deadline("下周五交付", REF), date(2026, 12, 25))

    def test_english_friday(self):
        self.assertEqual(parse_deadline("finish by Friday", REF), date(2026, 12, 18))

    def test_next_week(self):
        self.assertEqual(parse_deadline("sometime next week", REF), date(2026, 12, 21))

    def test_no_deadline(self):
        self.assertIsNone(parse_deadline("no date mentioned here", REF))

    def test_full_date_beats_short(self):
        self.assertEqual(parse_deadline("2027-01-05", REF), date(2027, 1, 5))


class TestExtractActions(unittest.TestCase):
    def test_action_utterances_become_items(self):
        utterances = parse_transcript(
            "Alice: @Bob please prepare the deck by 2026-12-18\n"
            "Bob: The design looks nice"
        )
        actions = extract_actions(utterances, reference_date=REF)
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].owner, "Bob")
        self.assertEqual(actions[0].deadline, date(2026, 12, 18))
        self.assertEqual(actions[0].id, 1)

    def test_ids_increment(self):
        utterances = parse_transcript(
            "Alice: I will submit the report\nBob: I will prepare the slides"
        )
        actions = extract_actions(utterances, reference_date=REF)
        self.assertEqual([a.id for a in actions], [1, 2])
        self.assertEqual([a.owner for a in actions], ["Alice", "Bob"])

    def test_decision_not_action(self):
        utterances = parse_transcript("Alice: We decided to launch")
        self.assertEqual(extract_actions(utterances, reference_date=REF), [])


if __name__ == "__main__":
    unittest.main()
