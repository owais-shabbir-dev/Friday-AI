# Friday AI Assistant

A permission-gated desktop assistant that automates tasks on my Windows laptop. It understands simple commands in **English and Roman Urdu**, and it never performs an action without asking for approval first.

## Features

- Open and close apps (Notepad, Calculator, Chrome, VS Code, Paint)
- Google search from a command
- Open websites
- Permission prompt (y/n) before every action
- Every decision is logged to `logs.txt`
- Works offline for parsing: no API keys, no third-party LLM runners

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

## Roadmap

- [x] Rule-based parser (English + Roman Urdu)
- [x] Permission system and logging
- [ ] ML intent classifier (TF-IDF + Logistic Regression)
- [ ] Voice input
- [ ] Small GUI
- [ ] More skills (volume, screenshots, file search)

## License

MIT