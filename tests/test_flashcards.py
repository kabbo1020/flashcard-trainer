import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flashcards import (  # noqa: E402
    Card, add_card, deck_stats, due_cards, export_csv, import_csv,
    load_deck, save_deck, schedule_review, search_cards, study,
)

TODAY = date(2026, 12, 14)


class ScheduleTests(unittest.TestCase):
    def test_first_good_review_due_tomorrow(self):
        card = schedule_review(Card("a", "b"), 5, TODAY)
        self.assertEqual(card.interval_days, 1)
        self.assertEqual(card.due, "2026-12-15")
        self.assertEqual(card.repetitions, 1)

    def test_intervals_grow_with_good_grades(self):
        card = Card("a", "b")
        schedule_review(card, 4, TODAY)
        schedule_review(card, 4, TODAY)
        self.assertEqual(card.interval_days, 6)
        schedule_review(card, 4, TODAY)
        self.assertGreater(card.interval_days, 6)

    def test_forgetting_resets_and_counts_lapse(self):
        card = Card("a", "b")
        schedule_review(card, 5, TODAY)
        schedule_review(card, 5, TODAY)
        schedule_review(card, 1, TODAY)
        self.assertEqual(card.repetitions, 0)
        self.assertEqual(card.interval_days, 1)
        self.assertEqual(card.lapses, 1)

    def test_ease_never_below_floor(self):
        card = Card("a", "b")
        for _ in range(20):
            schedule_review(card, 0, TODAY)
        self.assertGreaterEqual(card.ease, 1.3)

    def test_invalid_quality_rejected(self):
        with self.assertRaises(ValueError):
            schedule_review(Card("a", "b"), 6, TODAY)


class DeckTests(unittest.TestCase):
    def test_add_rejects_duplicates_and_empty(self):
        cards = []
        add_card(cards, "Capital of Bangladesh?", "Dhaka", ["geography"])
        with self.assertRaises(ValueError):
            add_card(cards, "capital of bangladesh?", "Dhaka")
        with self.assertRaises(ValueError):
            add_card(cards, "  ", "x")

    def test_due_and_search_and_stats(self):
        cards = [Card("q1", "a1", tags=["math"]), Card("q2", "a2")]
        cards[1].due = "2999-01-01"
        self.assertEqual([c.front for c in due_cards(cards, TODAY)], ["q1"])
        self.assertEqual([c.front for c in due_cards(cards, TODAY, tag="math")], ["q1"])
        self.assertEqual(len(search_cards(cards, "MATH")), 1)
        stats = deck_stats(cards, TODAY)
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["due_today"], 1)
        self.assertEqual(stats["new"], 2)

    def test_save_load_roundtrip_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.json"
            cards = [Card("front, with comma", "back", tags=["x", "y"])]
            save_deck(deck, cards)
            loaded = load_deck(deck)
            self.assertEqual(loaded[0].front, "front, with comma")
            self.assertEqual(loaded[0].tags, ["x", "y"])

            csv_path = Path(tmp) / "cards.csv"
            export_csv(cards, csv_path)
            imported = []
            added, skipped = import_csv(imported, csv_path)
            self.assertEqual((added, skipped), (1, 0))
            self.assertEqual(imported[0].tags, ["x", "y"])
            # Re-importing the same file adds nothing (duplicate fronts).
            added, skipped = import_csv(imported, csv_path)
            self.assertEqual(added, 0)
            self.assertEqual(skipped, 1)

    def test_study_session_grades_and_schedules(self):
        cards = [Card("2+2?", "4")]
        answers = iter(["", "5"])  # reveal, then grade
        reviewed = study(cards, input_fn=lambda _p: next(answers),
                         print_fn=lambda *_a: None)
        self.assertEqual(reviewed, 1)
        self.assertEqual(cards[0].reviews, 1)
        self.assertEqual(cards[0].interval_days, 1)


if __name__ == "__main__":
    unittest.main()
