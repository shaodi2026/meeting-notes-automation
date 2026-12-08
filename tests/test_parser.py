import unittest

from meeting_notes_automation.parser import parse_transcript, speakers


class TestParser(unittest.TestCase):
    def test_plain_speaker_format(self):
        result = parse_transcript("Alice: hello team\nBob: hi Alice")
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].speaker, "Alice")
        self.assertEqual(result[0].content, "hello team")
        self.assertIsNone(result[0].timestamp)

    def test_timestamp_format(self):
        result = parse_transcript("[00:12:30] Carol: status update")
        self.assertEqual(result[0].timestamp, "00:12:30")
        self.assertEqual(result[0].seconds, 750)
        self.assertEqual(result[0].speaker, "Carol")

    def test_short_timestamp(self):
        result = parse_transcript("[02:05] Dave: quick note")
        self.assertEqual(result[0].seconds, 125)

    def test_fullwidth_colon(self):
        result = parse_transcript("王小明：大家好")
        self.assertEqual(result[0].speaker, "王小明")
        self.assertEqual(result[0].content, "大家好")

    def test_continuation_line(self):
        result = parse_transcript("Alice: first part\ncontinued here\nBob: next")
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].content, "first part continued here")

    def test_blank_lines_skipped(self):
        result = parse_transcript("\n\nAlice: hi\n\n")
        self.assertEqual(len(result), 1)

    def test_leading_orphan_line_skipped(self):
        result = parse_transcript("random preamble without speaker\nAlice: hi")
        # The preamble has no colon, so it cannot start an utterance.
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].speaker, "Alice")

    def test_empty_input(self):
        self.assertEqual(parse_transcript(""), [])

    def test_speakers_order(self):
        result = parse_transcript("Bob: a\nAlice: b\nBob: c")
        self.assertEqual(speakers(result), ["Bob", "Alice"])

    def test_line_numbers(self):
        result = parse_transcript("Alice: a\n\nBob: b")
        self.assertEqual(result[1].line_no, 3)

    def test_content_with_colon_preserved(self):
        result = parse_transcript("Alice: note: check the ratio 3:1")
        self.assertEqual(result[0].content, "note: check the ratio 3:1")


if __name__ == "__main__":
    unittest.main()
