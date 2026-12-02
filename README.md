# Friday AI Assistant

A permission-gated desktop assistant that automates tasks on my Windows laptop. It understands simple commands in **English and Roman Urdu**, and it never performs an action without asking for approval first.

## Features

- Open and close apps (Notepad, Calculator, Chrome, VS Code, Paint)
- Google search from a command
- Open websites
- Permission prompt (y/n) before every action
- Every decision is logged to `logs.txt`
- Works offline for parsing: no API keys, no third-party LLM runners
- Time/date, screenshot, volume up/down/mute

## Project Structure

```
Friday-AI/
├── main.py            # main loop
├── friday/
│   ├── actions.py     # open/close apps, search, websites
│   ├── brain.py       # rule-based command parser
│   └── safety.py      # permission prompt + logging
├── intents.csv        # training data for the ML classifier (coming soon)
└── README.md
```

## Setup

```powershell
git clone https://github.com/owais-shabbir-dev/Friday-AI.git
cd Friday-AI
python -m venv venv
.\venv\Scripts\activate
python main.py
```

## Example Commands

| You type                    | Friday does                   |
|-----------------------------|-------------------------------|
| `open notepad`              | Opens Notepad                 |
| `chrome kholo`              | Opens Chrome                  |
| `notepad band karo`         | Closes Notepad                |
| `google search python`      | Searches Google for "python"  |
| `youtube.com kholo`         | Opens youtube.com             |
| `exit` / `khuda hafiz`      | Quits Friday                  |

Every action asks for confirmation first:

```
Friday: 'open_app notepad' karun? (y/n):
```

## Safety

- No action runs without explicit `y` approval
- All requests and decisions are written to `logs.txt`
- Secrets go in `.env` (excluded by `.gitignore`), never in code

## ML Intent Classifier

When the rule-based parser cannot understand a command, Friday falls back to a small machine-learning classifier. It predicts the intent (open_app, close_app, search, website, volume, time, screenshot, mute, exit) from English and Roman Urdu text.

**Model:** TF-IDF features (word + character n-grams) → Logistic Regression
**Data:** `intents.csv` (text, intent pairs)
**Evaluation:** 5-fold stratified cross-validation (`python evaluate.py`)

### How accuracy was improved

| Step | Change | Accuracy |
|------|--------|----------|
| 1 | Baseline: character n-grams (2-4) + Logistic Regression, ~50 examples | 70% |
| 2 | Added word-level TF-IDF features next to character n-grams, plus more examples | 74% |
| 3 | Merged `volume_up` and `volume_down` into one `volume` intent | 79% |
| 4 | Added `class_weight="balanced"` and more examples for small intents | **89%** |

### What was learned

1. **Per-class scores matter more than overall accuracy.** `evaluate.py` prints precision, recall and F1 for every intent. This showed that `volume_up` (F1 0.12) and `volume_down` (F1 0.35) were the real problem, not the model as a whole.
2. **Some distinctions are better handled by rules.** "Up" vs "down" differs by a single word in otherwise identical sentences, which is hard for an n-gram model. The ML model now only detects *that* the command is about volume, and the rule-based `DOWN_WORDS` list decides the direction.
3. **Combine word and character features.** Character n-grams handle spelling variations in Roman Urdu (`kholo`, `khol`, `kro`/`karo`); word n-grams capture key words like `awaz` or `screenshot`.
4. **Class imbalance hurts.** `volume` had 36 examples while other intents had 8-10, so the model over-predicted it. `class_weight="balanced"` and more examples for smaller intents fixed this.
5. **More (and more varied) data helps the most.** Every new example mixes English, Roman Urdu and spelling variants.

### How to improve it further

1. Run `python evaluate.py`
2. Find intents with F1 below 0.85
3. Add 5-10 varied examples for them in `intents.csv`
4. Re-run until the numbers improve

### Hybrid design

```
User text
   │
   ▼
Rule-based parser (fast, exact keywords)
   │ no match
   ▼
ML classifier (handles free-form phrasing)
   │ low confidence
   ▼
"Samajh nahi aya" + logged to logs.txt
```

Rules handle common commands exactly. ML only runs on the fallback path, so real-world accuracy is higher than the cross-validated ML score alone.

## Roadmap

- [x] Rule-based parser (English + Roman Urdu)
- [x] Permission system and logging
- [x] ML intent classifier (TF-IDF + Logistic Regression, ~89% cross-validated accuracy)
- [ ] Voice input
- [ ] Small GUI
- [ ] More skills (volume, screenshots, file search)

## License

MIT