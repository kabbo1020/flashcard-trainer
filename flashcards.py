#!/usr/bin/env python3
"""Flashcard Trainer - study smarter with spaced repetition.

A small, dependency-free command-line flashcard app. Cards are stored in a
local JSON deck file. Reviews are scheduled with a simplified SM-2 algorithm
(the same family of algorithms behind Anki), so cards you know well come
back less often and cards you struggle with come back sooner.

No account, no internet, no tracking: your deck stays on your computer.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

DEFAULT_DECK = "deck.json"
MIN_EASE = 1.3
START_EASE = 2.5


@dataclass
class Card:
    front: str
    back: str
    tags: list = field(default_factory=list)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    repetitions: int = 0          # successful reviews in a row
    ease: float = START_EASE      # SM-2 ease factor
    interval_days: int = 0        # days until next review
    due: str = ""                 # ISO date the card is next due
    reviews: int = 0              # total reviews ever
    lapses: int = 0               # times forgotten after learning

    def __post_init__(self):
        if not self.due:
            self.due = date.today().isoformat()


def schedule_review(card: Card, quality: int, today: date | None = None) -> Card:
    """Apply one SM-2 review. quality is 0 (total blank) .. 5 (perfect)."""
    if not 0 <= quality <= 5:
        raise ValueError("quality must be between 0 and 5")
    today = today or date.today()
    card.reviews += 1

    if quality < 3:  # forgotten: relearn from the start
        if card.repetitions > 0:
            card.lapses += 1
        card.repetitions = 0
        card.interval_days = 1
    else:
        if card.repetitions == 0:
            card.interval_days = 1
        elif card.repetitions == 1:
            card.interval_days = 6
        else:
            card.interval_days = max(1, round(card.interval_days * card.ease))
        card.repetitions += 1

    # SM-2 ease update, floored so intervals never collapse completely.
    card.ease = max(
        MIN_EASE,
        card.ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
    )
    card.due = (today + timedelta(days=card.interval_days)).isoformat()
    return card


def load_deck(path: str | Path) -> list[Card]:
    p = Path(path)
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    return [Card(**item) for item in data]


def save_deck(path: str | Path, cards: list[Card]) -> None:
    Path(path).write_text(
        json.dumps([asdict(c) for c in cards], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def add_card(cards: list[Card], front: str, back: str, tags=None) -> Card:
    front, back = front.strip(), back.strip()
    if not front or not back:
        raise ValueError("front and back must not be empty")
    if any(c.front.lower() == front.lower() for c in cards):
        raise ValueError(f"a card with front {front!r} already exists")
    card = Card(front=front, back=back, tags=list(tags or []))
    cards.append(card)
    return card


def due_cards(cards: list[Card], today: date | None = None, tag: str | None = None):
    today = today or date.today()
    due = [c for c in cards if c.due <= today.isoformat()]
    if tag:
        due = [c for c in due if tag in c.tags]
    return sorted(due, key=lambda c: (c.due, c.front.lower()))


def search_cards(cards: list[Card], query: str) -> list[Card]:
    q = query.lower()
    return [
        c for c in cards
        if q in c.front.lower() or q in c.back.lower()
        or any(q in t.lower() for t in c.tags)
    ]


def import_csv(cards: list[Card], path: str | Path) -> tuple[int, int]:
    """Import front,back[,tags] rows. Returns (added, skipped)."""
    added = skipped = 0
    with open(path, newline="", encoding="utf-8-sig") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        delimiter = "\t" if "\t" in sample.splitlines()[0] else ","
        for row in csv.reader(fh, delimiter=delimiter):
            if len(row) < 2 or not row[0].strip() or not row[1].strip():
                skipped += 1
                continue
            if row[0].strip().lower() == "front" and row[1].strip().lower() == "back":
                continue  # header
            tags = [t.strip() for t in row[2].split(";") if t.strip()] if len(row) > 2 else []
            try:
                add_card(cards, row[0], row[1], tags)
                added += 1
            except ValueError:
                skipped += 1
    return added, skipped


def export_csv(cards: list[Card], path: str | Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["front", "back", "tags"])
        for c in cards:
            writer.writerow([c.front, c.back, ";".join(c.tags)])


def deck_stats(cards: list[Card], today: date | None = None) -> dict:
    today = today or date.today()
    return {
        "total": len(cards),
        "due_today": len(due_cards(cards, today)),
        "new": sum(1 for c in cards if c.reviews == 0),
        "learning": sum(1 for c in cards if 0 < c.interval_days < 21),
        "mature": sum(1 for c in cards if c.interval_days >= 21),
        "total_reviews": sum(c.reviews for c in cards),
        "tags": sorted({t for c in cards for t in c.tags}),
    }


def study(cards: list[Card], tag=None, limit=None, input_fn=input, print_fn=print):
    """Interactive review session. Returns number of cards reviewed."""
    queue = due_cards(cards, tag=tag)
    if limit:
        queue = queue[:limit]
    if not queue:
        print_fn("Nothing due. Come back tomorrow, or add new cards.")
        return 0
    print_fn(f"{len(queue)} card(s) due. Grade yourself 0-5 after each answer "
             "(0 = blank, 3 = remembered with effort, 5 = perfect). q = quit.")
    reviewed = 0
    for card in queue:
        print_fn(f"\nQ: {card.front}")
        input_fn("Press Enter to reveal the answer...")
        print_fn(f"A: {card.back}")
        while True:
            answer = input_fn("Grade 0-5 (or q to quit): ").strip().lower()
            if answer == "q":
                return reviewed
            if answer in {"0", "1", "2", "3", "4", "5"}:
                break
            print_fn("Please type a number from 0 to 5, or q.")
        schedule_review(card, int(answer))
        reviewed += 1
        print_fn(f"Next review in {card.interval_days} day(s) ({card.due}).")
    print_fn(f"\nDone: reviewed {reviewed} card(s).")
    return reviewed


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="flashcards",
        description="Flashcard Trainer: spaced-repetition studying in your terminal.",
    )
    parser.add_argument("--deck", default=DEFAULT_DECK, help="deck JSON file (default: deck.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="add a card")
    p.add_argument("front")
    p.add_argument("back")
    p.add_argument("--tag", action="append", default=[], help="tag (repeatable)")

    p = sub.add_parser("list", help="list cards")
    p.add_argument("--tag")

    p = sub.add_parser("search", help="search front, back and tags")
    p.add_argument("query")

    p = sub.add_parser("delete", help="delete a card by id (see list)")
    p.add_argument("id")

    p = sub.add_parser("import", help="import front,back,tags CSV/TSV")
    p.add_argument("file")

    p = sub.add_parser("export", help="export cards to CSV")
    p.add_argument("file")

    p = sub.add_parser("study", help="review cards that are due")
    p.add_argument("--tag")
    p.add_argument("--limit", type=int)

    sub.add_parser("stats", help="show deck statistics")

    args = parser.parse_args(argv)
    cards = load_deck(args.deck)

    try:
        if args.command == "add":
            card = add_card(cards, args.front, args.back, args.tag)
            save_deck(args.deck, cards)
            print(f"Added [{card.id}] {card.front}")
        elif args.command == "list":
            shown = [c for c in cards if not args.tag or args.tag in c.tags]
            for c in sorted(shown, key=lambda c: c.front.lower()):
                tags = f"  ({', '.join(c.tags)})" if c.tags else ""
                print(f"[{c.id}] {c.front} -> {c.back}{tags}  due {c.due}")
            print(f"{len(shown)} card(s)")
        elif args.command == "search":
            for c in search_cards(cards, args.query):
                print(f"[{c.id}] {c.front} -> {c.back}")
        elif args.command == "delete":
            kept = [c for c in cards if c.id != args.id]
            if len(kept) == len(cards):
                print(f"No card with id {args.id}", file=sys.stderr)
                return 1
            save_deck(args.deck, kept)
            print(f"Deleted {args.id}")
        elif args.command == "import":
            added, skipped = import_csv(cards, args.file)
            save_deck(args.deck, cards)
            print(f"Imported {added} card(s), skipped {skipped} row(s)")
        elif args.command == "export":
            export_csv(cards, args.file)
            print(f"Exported {len(cards)} card(s) to {args.file}")
        elif args.command == "study":
            study(cards, tag=args.tag, limit=args.limit)
            save_deck(args.deck, cards)
        elif args.command == "stats":
            s = deck_stats(cards)
            print(f"Total cards : {s['total']}")
            print(f"Due today   : {s['due_today']}")
            print(f"New         : {s['new']}")
            print(f"Learning    : {s['learning']}  (interval under 21 days)")
            print(f"Mature      : {s['mature']}  (interval 21+ days)")
            print(f"Reviews     : {s['total_reviews']}")
            print(f"Tags        : {', '.join(s['tags']) or '-'}")
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
