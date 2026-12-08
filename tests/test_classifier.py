import unittest

from meeting_notes_automation.classifier import (
    ACTION,
    DECISION,
    DISCUSSION,
    RISK,
    classify_text,
    extract_points,
    group_points,
)
from meeting_notes_automation.parser import parse_transcript


class TestClassifier(unittest.TestCase):
    def test_english_decision(self):
        self.assertEqual(classify_text("We decided to ship it"), DECISION)

    def test_chinese_decision(self):
        self.assertEqual(classify_text("大家同意这个方案"), DECISION)

    def test_english_risk(self):
        self.assertEqual(classify_text("There is a blocker in payments"), RISK)

    def test_chinese_risk(self):
        self.assertEqual(classify_text("这个风险需要关注"), RISK)

    def test_english_action(self):
        self.assertEqual(classify_text("Please follow up with the client"), ACTION)

    def test_chinese_action(self):
        self.assertEqual(classify_text("需要提交报告"), ACTION)

    def test_discussion_fallback(self):
        self.assertEqual(classify_text("The weather is nice today"), DISCUSSION)

    def test_decision_beats_action(self):
        # Contains both a decision and an action keyword; decision wins.
        self.assertEqual(classify_text("We decided that Bob will submit it"), DECISION)

    def test_risk_beats_action(self):
        self.assertEqual(classify_text("The delay means we need to reschedule"), RISK)

    def test_case_insensitive(self):
        self.assertEqual(classify_text("APPROVED by the board"), DECISION)

    def test_group_points_has_all_keys(self):
        points = extract_points(parse_transcript("Alice: We agreed on the plan"))
        grouped = group_points(points)
        self.assertEqual(set(grouped), {DECISION, ACTION, RISK, DISCUSSION})
        self.assertEqual(len(grouped[DECISION]), 1)
        self.assertEqual(grouped[ACTION], [])


if __name__ == "__main__":
    unittest.main()
