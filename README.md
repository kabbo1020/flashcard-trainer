# Flashcard Trainer — spaced repetition flashcards in your terminal

Flashcard Trainer is a free, offline **spaced repetition flashcard app** for
students and self-learners. You add question/answer cards, and the app
schedules each review with the SM-2 algorithm (the same idea behind Anki):
cards you know well come back after days or weeks, cards you forget come
back tomorrow. No account, no internet, no subscription — your deck is one
JSON file on your own computer.

## Features

- **Smart scheduling** — simplified SM-2: grade each answer 0–5 and the next
  review date is calculated for you (1 day → 6 days → growing intervals)
- **Tags** — group cards by subject (`math`, `english`, `geography`) and
  study one tag at a time
- **CSV / TSV import & export** — bring cards from a spreadsheet, share a
  deck as a simple `front,back,tags` file
- **Search, list, delete** — find any card by question, answer or tag
- **Stats** — due today, new / learning / mature cards, total reviews
- **Zero dependencies** — pure Python 3.10+ standard library

## Setup

```bash
git clone https://github.com/kabbo1020/flashcard-trainer.git
cd flashcard-trainer
python3 flashcards.py --help
```

Nothing to install. Python 3.10 or newer is enough.

## Usage

```bash
# Add cards (tags are optional and repeatable)
python3 flashcards.py add "What is the capital of Bangladesh?" "Dhaka" --tag geography
python3 flashcards.py add "What is 15% of 200?" "30" --tag math

# Or import a whole deck from CSV
python3 flashcards.py import examples/sample-cards.csv

# Study everything due today (grade yourself 0-5 after each answer)
python3 flashcards.py study
python3 flashcards.py study --tag math --limit 20

# See where you stand
python3 flashcards.py stats
python3 flashcards.py list
python3 flashcards.py search dhaka

# Share / back up your deck
python3 flashcards.py export my-deck.csv
```

By default cards live in `deck.json` in the current folder. Use
`--deck path/to/file.json` to keep several decks (one per subject, say):

```bash
python3 flashcards.py --deck english.json study
```

## How the grading works

After revealing each answer, grade your recall honestly:

| Grade | Meaning |
|-------|---------|
| 0 | Total blank |
| 1 | Wrong, but the answer looked familiar |
| 2 | Wrong, but close |
| 3 | Correct with real effort |
| 4 | Correct with a little hesitation |
| 5 | Perfect, instant recall |

Grades below 3 send the card back to tomorrow. Good grades stretch the
interval: 1 day, then 6 days, then multiplied by your personal ease factor.
Review a little every day and the hard cards surface exactly when you are
about to forget them.

## Who it helps

Students preparing for exams, language learners building vocabulary,
anyone memorizing facts for work — especially if you want Anki-style
spaced repetition without an account, ads or a heavy app.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Keywords

flashcards, spaced repetition, SM-2, Anki alternative, study app, memorization,
vocabulary trainer, exam preparation, learning, education, Python CLI,
offline study tool, flashcard app, revision

## License

MIT — see [LICENSE](LICENSE).
