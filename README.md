# Friday AI Assistant

A permission-gated desktop agent for Windows. You give it a goal in English or Roman Urdu, such as *"open notepad and write a leave application"*, and Friday turns it into a short list of steps, shows you the plan, waits for your approval, runs each step, and checks that the step actually worked.

It started as a y/n command-line tool and grew into an agent with its own intent classifier, screen reading (OCR), a step planner, a verifier, writing help, voice input and a Streamlit dashboard. Everything runs on a laptop with 8 GB RAM, no paid API is needed, and nothing is executed without your approval.

> Built by Owais Shabbir (BS Data Sciences, The University of Faisalabad) as a semester project in agent-based computer interaction.

---

## What Friday can do

| Area | Tools | Notes |
|---|---|---|
| Apps | `open_app`, `close_app` | App list comes from `apps.json`; protected apps cannot be closed |
| Web | `search`, `website` | Opens Google results or a site in your default browser |
| Keyboard and mouse | `type`, `press`, `hotkey`, `scroll`, `click_text` | `pyautogui`; `click_text` finds a word on screen with OCR and clicks it |
| Screen reading | `read_screen`, `read_window` | Tesseract OCR; for Notepad-like windows it reads text directly through `pywinauto` |
| System | `screenshot`, `volume_up`, `volume_down`, `mute`, `time` | Screenshots are saved in `screenshots/` |
| Writing | `write`, `reply`, `chat` | Drafts emails, applications and WhatsApp replies, then pastes them where you choose |
| Voice | hold-to-talk in the dashboard | Groq Whisper or offline faster-whisper (see Voice) |

Friday understands single commands (`notepad kholo`, `awaz kam karo`) and chained ones (`open notepad and write hello`, `search python phir screenshot lo`).

## How it works

```
 text / voice
      |
      v
 split on "and / then / phir / aur / uske baad / ,"
      |
      v
 rule parser (token match, English + Roman Urdu) ---> understood? ---> steps
      |  not understood
      v
 TF-IDF + Logistic Regression intent classifier (confidence gates per intent)
      |  still unclear
      v
 LLM planner (JSON steps, max 6) : Gemini -> Groq -> OpenRouter free -> local Ollama
      |
      v
 plan shown to you ---> Approve / Reject
      |
      v
 for each step:  snapshot screen -> run tool -> wait -> verify -> retry once -> log to SQLite
```

Design choices worth knowing:

- **Rules first, models second.** Common commands never touch an LLM, so they are instant, free and private. `time` and `close_app` are rules-only, because the classifier once mapped chit-chat to them.
- **Per-intent confidence gates.** The classifier answer is only trusted above a threshold (`open_app` 0.6, `website` 0.7, `search` 0.5, `volume` 0.6, `screenshot` and `mute` 0.8, `exit` 0.9).
- **Verification, not hope.** After each step Friday checks the result: a window with the right title appeared or disappeared, the typed text is really inside Notepad, a new screenshot file exists, or the screen changed. A failed check triggers one retry, then the plan stops.
- **Provider fallback with cooldowns.** If a cloud provider returns 429, 401/403, 5xx or times out, it is skipped for a while and the next one is used. The local model is always the last resort.
- **Private mode.** One switch in the dashboard sends everything to the local model only.

## Project structure

```
Friday-AI/
├── main.py              # command-line loop (agent mode: "agent <goal>")
├── dashboard.py         # Streamlit UI: Agent, Writer and History tabs
├── start_friday.bat     # starts Ollama (if needed), the dashboard and the CLI
├── evaluate.py          # cross-validated report for the intent classifier
├── intents.csv          # 140 labelled English / Roman Urdu commands
├── make_icon.py         # builds friday.ico for the desktop shortcut
├── requirements.txt
└── friday/
    ├── core.py          # clause splitter, tool table, run_step()
    ├── brain.py         # rule-based parser + classifier fallback
    ├── classifier.py    # TF-IDF (word + char n-grams) + Logistic Regression
    ├── planner.py       # LLM planner prompt, JSON validation, tool whitelist
    ├── llm.py           # provider chain, cooldowns, streaming, private mode
    ├── actions.py       # apps, search, websites, keyboard, clipboard, volume
    ├── vision.py        # screen capture, OCR, click-by-text
    ├── verify.py        # per-tool success checks
    ├── safety.py        # y/n permission prompt and logs.txt
    ├── db.py            # SQLite run and step history
    ├── extra.py         # write / reply / chat commands
    ├── voice.py         # speech to text (Groq Whisper or local faster-whisper)
    ├── writing.py       # writing templates and refine actions
    ├── apps.py          # app registry loaded from apps.json
    └── config.py        # .env loader (keys, paths, model names)
```

## Setup

Tested on Windows with Python 3.15 and 8 GB RAM.

```powershell
git clone https://github.com/owais-shabbir-dev/Friday-AI.git
cd Friday-AI
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

1. **Tesseract OCR** (needed for `click_text` and `read_screen`): install the Windows build and put its path in `.env`.
2. **Ollama** (optional, local fallback): install it, then `ollama pull qwen2.5:1.5b`. This model runs on CPU with 8 GB RAM.
3. **API keys** (optional, all have free tiers): create a `.env` file in the project root.

```env
GEMINI_API_KEY=
GROQ_API_KEY=
OPENROUTER_API_KEY=

# optional overrides
OLLAMA_MODEL=qwen2.5:1.5b
FRIDAY_PRIVATE_MODE=0
FRIDAY_VOICE_ENGINE=auto
```

`.env` is listed in `.gitignore`. Never commit it.

Run it:

```powershell
streamlit run dashboard.py     # dashboard
python main.py                 # command line
```

or double-click `start_friday.bat`.

## Example commands

| You type | What happens |
|---|---|
| `open notepad` / `notepad kholo` | Opens Notepad |
| `chrome band karo` | Closes Chrome (asks first) |
| `google search python tutorial` | Opens Google results |
| `open notepad and write hello` | Two steps: open Notepad, type `hello` |
| `write a leave application for two days` | Drafts the text with AI, shows it, pastes into Notepad on approval |
| `agent search python then take a screenshot` | LLM planner builds the steps |
| `ask machine learning kya hai` | Answers in the chat, no computer action |
| `volume up` / `awaz kam karo` / `mute` | Changes system volume |

## Voice

`voice.py` supports two engines, chosen with `FRIDAY_VOICE_ENGINE`:

- `groq`: Whisper large-v3 through Groq. Most accurate, handles Urdu and Roman Urdu, but audio leaves the laptop.
- `local`: faster-whisper on CPU. Install it separately (`pip install faster-whisper`). Audio stays on the laptop.
- `auto` (default): Groq when a key exists and Private mode is off, otherwise local.

By default speech is translated to English (`FRIDAY_VOICE_TASK=translate`), because the command rules work on English and Roman Urdu words and Whisper writes Urdu speech in Urdu script. The older small Vosk models were replaced: during testing they misheard commands (for example "open notepad" came out as "open not bad" in `logs.txt`).

## Intent classifier

When the rules cannot decide, a small scikit-learn pipeline predicts the intent: word and character n-gram TF-IDF features into Logistic Regression with balanced class weights, trained from `intents.csv`.

`python evaluate.py` runs 5-fold stratified cross-validation on 140 examples across 9 intents.

| Step | Change | Accuracy |
|---|---|---|
| 1 | Character n-grams + Logistic Regression, about 50 examples | 70% |
| 2 | Added word-level TF-IDF and more examples | 74% |
| 3 | Merged `volume_up` and `volume_down` into one intent | 79% |
| 4 | Balanced class weights, more examples for small intents | 89% |

Latest run: **88.6% (+/- 8.0%)**. Weakest classes are `mute` (F1 0.62) and `close_app` (precision 0.65). Direction words such as up or down are decided by rules, not by the model.

## Safety

- Every plan is shown first. In the dashboard you press **Approve** or **Reject**; in the CLI you answer y/n.
- Only whitelisted tools can appear in a plan, and the planner is limited to 6 steps.
- Protected apps cannot be closed.
- Decisions, plans and failures are appended to `logs.txt`; every run and step goes to SQLite (`friday.db`).
- **Emergency stop:** move the mouse to the top-left corner of the screen (`pyautogui` fail-safe).
- `read_screen` and the Writer only read or draft text. Writing into another window happens only after you approve the paste.
- Secrets live in `.env`, never in code.

## Known limitations

These are real and documented on purpose.

- **The plan is made before anything runs.** Friday does not look at the screen between steps and re-plan. A goal like *"open a Wikipedia article about AI text detection, copy it and paste it into Notepad"* needs it to choose a search result, which a fixed plan cannot do.
- **No page-content tool.** Friday can search, open a site, click a word it can see, and press Ctrl+A / Ctrl+C. Ctrl+A copies the whole page, including menus, not just the article.
- **Verification is weak for some keys.** Pressing Ctrl+C does not change the screen, so a "did the screen change" check can report a false failure.
- **`click_text` clicks the first OCR match** in reading order, which may be a tab title or the address bar instead of the result you meant.
- **6-step limit.** Long workflows are cut off.
- **A 1.5B local model plans poorly.** Early logs show plans that skipped `open_app`. Cloud providers plan better; rules cover the common commands.
- **Windows only.** Window titles, `taskkill`, volume keys and UI Automation are Windows-specific.
- **OCR depends on screen quality**, theme and font size.

## Roadmap

- [x] Rule parser, permission system, logging
- [x] Intent classifier (TF-IDF + Logistic Regression)
- [x] Screen reading and click-by-text (OCR)
- [x] LLM planner with step verification and SQLite history
- [x] Provider fallback chain and Private mode
- [x] Writing assistant and Streamlit dashboard
- [x] Voice input (Groq Whisper or local faster-whisper)
- [ ] Observe-then-act loop (look at the screen after each step and re-plan)
- [ ] `web_extract` tool: fetch clean article text (for example from Wikipedia) instead of copying a whole page
- [ ] Proper clipboard verification for copy steps
- [ ] FastAPI backend and a desktop window shell

## License

MIT