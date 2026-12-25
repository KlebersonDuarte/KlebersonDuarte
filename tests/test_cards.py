import pathlib
import sys
import unittest
import xml.etree.ElementTree as xml

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "tools"))
import cards


def days(*counts):
    return [(f"2026-12-{number:02d}", count) for number, count in enumerate(counts, 1)]


class Streaks(unittest.TestCase):
    def test_today_without_contributions_keeps_yesterdays_streak(self):
        self.assertEqual(cards.streaks(days(1, 0, 2, 3, 0))[0], (2, "2026-12-03", "2026-12-04"))

    def test_two_empty_days_end_the_streak(self):
        current, longest = cards.streaks(days(1, 2, 3, 0, 0))
        self.assertEqual((current[0], longest[0]), (0, 3))

    def test_streak_reaches_the_last_day(self):
        self.assertEqual(cards.streaks(days(0, 1, 1))[0][0], 2)

    def test_no_contributions(self):
        self.assertEqual(cards.streaks(days(0, 0)), ((0, "", ""), (0, "", "")))


class Content(unittest.TestCase):
    def test_grade_limits(self):
        self.assertEqual(cards.grade(0, 0, 0, 0, 0, 0)[0], "C")
        self.assertEqual(cards.grade(10**5, 10**5, 10**5, 10**5, 10**7, 10**7)[0], "S")

    def test_markup_is_not_a_language(self):
        repository = {"languages": {"edges": [
            {"size": 900, "node": {"name": "HTML", "color": "#fff"}},
            {"size": 100, "node": {"name": "Go", "color": None}},
        ]}}
        self.assertEqual(cards.languages([repository]), [("Go", 100.0, "#a5bbca")])

    def test_cards_are_valid_svg(self):
        run = (7, "2026-12-19", "2026-12-25")
        for content in (
            cards.streak_card(run, run, 2321),
            cards.streak_card((0, "", ""), (1, "2026-12-01", "2026-12-01"), 1),
            cards.stats_card("B+", 0.5, [("Commits", 10)]),
            cards.languages_card([("C#", 60.0, "#178600"), ("Go", 40.0, "#00ADD8")]),
        ):
            xml.fromstring(content)


if __name__ == "__main__":
    unittest.main()
