# Voice Reminder

A voice-controlled reminder app for the command line. Speak (or type) a reminder in plain English, and it uses a local LLM to figure out the date, time, and subject, saves it to a local database, fires a desktop notification when it's due, and optionally adds it to your Google Calendar.

```
> add
Listening... (speak your reminder)
Recorded: remind me to call mom tomorrow at 5pm
Reminder set: "call mom" on 02-Sep-2026 at 17:00
```

## How it works

1. **`voice2.py`** — captures audio from the microphone and transcribes it offline using [Vosk](https://alphacephei.com/vosk/).
2. **`ollai.py`** — sends the transcribed text to a local [Ollama](https://ollama.com/) model, which extracts a structured `{date, time, subject}` reminder.
3. **`database.py`** — stores the reminder in a local SQLite database (`reminders.db`).
4. **`reminder_scheduler.py`** — a background thread that checks the database every minute and fires a desktop notification when a reminder is due.
5. **`Calender_integration.py`** — (optional) creates a matching event on your Google Calendar via OAuth.

There's also a rule-based alternative parser (`rule_based_parser.py` + `Time_taker.py`) that extracts dates/times with regex and [`dateparser`](https://github.com/scrapinghub/dateparser) instead of an LLM, and `check_db.py`, a standalone CLI for inspecting/deleting rows in the database.

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) installed and running locally, with a model pulled (default: `llama3.2:3b`)
  ```
  ollama pull llama3.2:3b
  ```
- A working microphone (for voice input) and the [Vosk English model](https://alphacephei.com/vosk/models) — `vosk` downloads it automatically on first use, or you can point it at a local model directory.
- (Optional) A Google Cloud project with the Calendar API enabled, if you want reminders synced to Google Calendar.

## Setup

1. Clone the repo and create a virtual environment:
   ```
   git clone <your-repo-url>
   cd VoiceReminder
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. (Optional) Enable Google Calendar sync:
   - Create OAuth credentials in the [Google Cloud Console](https://console.cloud.google.com/) (Desktop app type) with the Calendar API enabled.
   - Download the client secret JSON, copy `credentials.json.example` to `credentials.json`, and fill in your own `client_id` / `client_secret`.
   - `token.json` is created automatically the first time you authenticate — do not commit it.
   - If you skip this step, the app still works; it just prints "Google Calendar not configured - skipping."

## Usage

Run with voice input (default):
```
python main.py
```

Run in text-only mode (no microphone):
```
python main.py --no-audio
```

Commands inside the app:

| Command         | Description                          |
|-----------------|---------------------------------------|
| `add` / `voice`   | Add a reminder via voice              |
| `type <text>`     | Add a reminder directly as text       |
| `list`            | Show pending reminders                |
| `edit <id>`       | Edit a reminder by ID                 |
| `delete <id>`     | Delete a reminder by ID               |
| `help`            | Show the command menu                 |
| `quit`            | Exit                                   |

## Privacy & secrets

This project stores everything locally:

- `credentials.json`, `token.json` — your personal Google OAuth credentials/tokens. **Never commit these** (already covered by `.gitignore`).
- `reminders.db` — your local SQLite database of reminders.
- `response.json` — a debug dump of the last parsed reminder.

None of the above are tracked in git. If you're setting this up fresh, `credentials.json` and `reminders.db` will be created/populated as you use the app.

## Project structure

```
main.py                  CLI entry point
voice2.py                Microphone capture + speech-to-text (Vosk)
ollai.py                 LLM-based reminder parsing (Ollama)
rule_based_parser.py     Regex/dateparser-based alternative parser
Time_taker.py            Simple regex time parser
database.py              SQLite CRUD for reminders
reminder_scheduler.py    Background thread that fires due reminders
Calender_integration.py  Google Calendar OAuth + event creation
check_db.py              Standalone CLI to inspect/delete DB rows
```
