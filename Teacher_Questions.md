# Possible Teacher Questions — Voice Reminder Project

---

## 1. General / Overview

**1. What is the overall purpose of this project? What problem does it solve?**
> It is a voice-controlled reminder application. The user speaks a reminder (e.g., "call mom tomorrow at 5 pm"), the app transcribes it, uses an AI model to extract the date/time/subject, saves it to a local database, and fires a desktop notification when the time arrives.

**2. How many Python files are in this project and what is the responsibility of each one?**
> There are 7 source files: `main.py` (CLI entry point), `voice2.py` (microphone & speech-to-text), `ollai.py` (LLM parsing via Ollama), `database.py` (SQLite CRUD), `reminder_scheduler.py` (background notification thread), `Calender_integration.py` (Google Calendar API), `rule_based_parser.py` (regex/dateparser alternative), `Time_taker.py` (simple regex time parser), and `check_db.py` (standalone DB viewer utility).

**3. Draw a flow diagram: what happens from the moment a user speaks a reminder to it being stored in the database?**
> User speaks → `voice2.py` transcribes audio → text passed to `ollai.py` → `build_prompt()` wraps text with rules → `run_ollama()` calls the LLM → `parse_llm_output()` extracts JSON → `add_reminder()` in `database.py` inserts the row → optional Google Calendar event created.

**4. Which file acts as the entry point of the application, and how do you know?**
> `main.py`. It contains `if __name__ == "__main__": main()` and is the only file that wires together all the other modules (imports from `database`, `reminder_scheduler`, `ollai`, and `voice2`).

**5. What external libraries does this project depend on? Why is each one needed?**
> `vosk` — offline speech recognition; `pyaudio` — microphone audio stream; `dateparser` — natural language date parsing; `plyer` — cross-platform desktop notifications; `google-auth`, `google-api-python-client` — Google Calendar OAuth and API; `ollama` CLI — runs the local LLM.

**6. How would you run this program? What command-line arguments does it accept?**
> `python main.py` to run with voice input. `python main.py --no-audio` to skip the microphone and type reminders instead.

**7. What happens if the user runs the program with the `--no-audio` flag?**
> `use_audio` is set to `False`. When the user types `add` or `voice`, the program prompts them to type the reminder text instead of capturing it from the microphone.

---

## 2. voice2.py — Speech Recognition

**1. What is the Vosk library and how does it differ from cloud-based speech recognition like Google Speech API?**
> Vosk is an offline, open-source speech recognition toolkit. It runs entirely on the local machine with no internet connection required, unlike Google Speech API which sends audio to Google's servers. This means it is faster for local use, free, and private, but may be less accurate than cloud models.

**2. What does `SetLogLevel(0)` do, and why is it called at the top of the file?**
> It tells the Vosk/Kaldi engine to suppress its internal log messages. Without it, Vosk prints verbose diagnostic output every time it processes audio, which would clutter the terminal.

**3. What is `KaldiRecognizer` and what two arguments does it require?**
> `KaldiRecognizer` is the main Vosk class that converts raw audio bytes into text. It requires a `Model` object (the language model) and the audio sample rate (e.g., `16000`).

**4. Why is the sample rate set to 16000 Hz? What would happen if you used a different value?**
> The Vosk English model is trained on 16 kHz audio. Using a different rate (e.g., 44100 Hz) would cause the recognizer to receive audio at the wrong speed, producing garbled or incorrect transcriptions.

**5. In `start_microphone()`, what does `pyaudio.paInt16` mean? Why is 16-bit audio used?**
> `paInt16` means each audio sample is stored as a 16-bit (2-byte) signed integer. It is a standard format that balances audio quality and file size, and it is what the Vosk model expects.

**6. What does `frames_per_buffer=8000` control? How does it affect performance?**
> It sets how many audio samples are read per `stream.read()` call. Larger values mean less frequent reads (lower CPU overhead) but higher latency. 8000 samples at 16000 Hz = 0.5 seconds of audio per read.

**7. Explain the difference between `recognizer.AcceptWaveform()` returning `True` vs `False`.**
> `True` means Vosk has finished processing a complete utterance and a final result is ready. `False` means it has only a partial result so far — the user is still speaking.

**8. What is the difference between `recognizer.Result()` and `recognizer.PartialResult()`?**
> `Result()` returns the final, confirmed transcription of a completed phrase as a JSON string. `PartialResult()` returns an in-progress guess that may still change as more audio arrives.

**9. Why is `json.loads()` used when reading the recognizer result?**
> Both `Result()` and `PartialResult()` return a JSON-formatted string (e.g., `{"text": "hello world"}`). `json.loads()` converts that string into a Python dictionary so the code can access the `"text"` key.

**10. How does the code detect the words "start" and "stop"? Why use `.lower()` when checking?**
> It checks `if "start" in text.lower()`. `.lower()` converts the transcribed text to lowercase first so the check works regardless of whether Vosk returns "Start", "START", or "start".

**11. Why is the "start" and "stop" word stripped from captured text on line 50?**
> If the user says "start remind me to call mom", the word "start" is a control word, not part of the actual reminder. Stripping it prevents the command word from appearing in the saved reminder text.

**12. What does `exception_on_overflow=False` do in `stream.read()`?**
> Normally, if audio data arrives faster than the program reads it, PyAudio raises an `IOError`. Setting this to `False` silently drops overflowed frames instead of crashing, keeping the app running smoothly.

**13. Why is there a `try/except KeyboardInterrupt` block? What does it allow the user to do?**
> It lets the user press `Ctrl+C` to stop listening at any time. Instead of crashing, the program catches the interrupt and returns whatever has been recorded so far.

**14. Why is the `finally` block used in `record_speech_once()`? What would happen without it?**
> The `finally` block guarantees that the microphone stream and PyAudio instance are always closed and released, even if an exception is raised. Without it, the microphone could remain locked, preventing other apps from using it.

**15. What does `stream.stop_stream()` do compared to `stream.close()`? Why are both called?**
> `stop_stream()` pauses audio capture but keeps the stream object alive. `close()` fully releases the stream's resources. Both are called to properly shut down in two stages.

**16. What does `p.terminate()` do, and why is it important?**
> It shuts down the entire PyAudio instance and releases the underlying PortAudio library resources. Without it, the audio subsystem may not be freed, causing resource leaks or issues if the program is restarted.

**17. What does `" ".join(recorded_lines)` produce at the end?**
> It joins all captured phrases (stored as a list of strings) into a single string separated by spaces, producing the full reminder text, e.g., `"call mom buy groceries"`.

**18. What is `end="\r"` doing in the partial result print statement?**
> `\r` is a carriage return — it moves the cursor back to the beginning of the current line without advancing to a new line. This causes each new partial result to overwrite the previous one on the same line, creating a live-updating display.

---

## 3. database.py — SQLite Storage

**1. Why is SQLite used instead of a full database like MySQL or PostgreSQL?**
> SQLite is a serverless, file-based database that requires zero configuration. For a single-user desktop app like this one, it is simpler and sufficient. MySQL/PostgreSQL require a running server process and are designed for multi-user/networked scenarios.

**2. What does `CREATE TABLE IF NOT EXISTS` ensure? Why is this safer than just `CREATE TABLE`?**
> It only creates the table if it does not already exist. Plain `CREATE TABLE` would raise an error every time the program starts after the first run, crashing the app.

**3. Explain each column in the `reminders` table.**
> `id` — unique auto-incremented integer identifier; `date` — reminder date as text (e.g., `20-Oct-2025`); `time` — reminder time as text (e.g., `15:30`); `subject` — the reminder text/description; `notified` — `0` = pending, `1` = notification already fired; `created_at` — timestamp when the reminder was added.

**4. What does `INTEGER PRIMARY KEY AUTOINCREMENT` mean?**
> `PRIMARY KEY` makes the column uniquely identify each row. `AUTOINCREMENT` means SQLite automatically assigns the next available integer to each new row, so you never need to supply an ID manually.

**5. What does `DEFAULT 0` mean on the `notified` column? What value represents "done"?**
> Every new reminder automatically gets `notified = 0` (pending) without needing to explicitly pass it during insert. A value of `1` means the notification has already been fired.

**6. Why does `add_reminder()` return `cursor.lastrowid`?**
> `lastrowid` is the `id` of the row that was just inserted. Returning it lets the caller (e.g., `ollai.py`) know the database ID of the new reminder, which is then saved in `response.json`.

**7. What is a context manager (`with` statement) and why is it used for database connections?**
> A context manager automatically runs setup and teardown code. `with get_connection() as conn` ensures the connection is properly closed when the block exits, even if an exception occurs, preventing connection leaks.

**8. In `get_due_reminders()`, why does the code fetch all unnotified reminders and filter in Python, rather than filtering entirely in SQL?**
> The date format stored (`%d-%b-%Y`) is a human-readable string, not SQLite's native date format. SQLite cannot directly compare it with `datetime.now()`, so the filtering is done in Python using `datetime.strptime()` to parse and compare properly.

**9. What date/time format is used for storing dates? Why use `%d-%b-%Y` instead of ISO format?**
> `%d-%b-%Y` produces strings like `20-Oct-2025`. It is used because the LLM prompt explicitly instructs the model to return this format, making it easy to parse back. ISO format (`2025-10-20`) would be more standard but this format was chosen to match the prompt rules.

**10. What does `datetime.strptime()` do, and what would happen if the date doesn't match the expected format?**
> `strptime()` parses a string into a `datetime` object using a format string. If the stored date doesn't match `"%d-%b-%Y %H:%M"`, it raises a `ValueError`. The code handles this with a `try/except ValueError: pass`, silently skipping malformed rows.

**11. What is a parameterised query (using `?`)? Why is it used instead of f-strings for SQL queries?**
> A parameterised query uses `?` as a placeholder and passes values separately. This prevents SQL injection attacks — if user input contains SQL characters (like `'; DROP TABLE reminders;`), they are treated as literal data, not as SQL code.

**12. In `edit_reminder()`, how does the function handle the case where no fields are passed?**
> It checks `if not fields:` and prints `"Nothing to update."` then returns early, so no SQL UPDATE is executed.

**13. Why does `mark_reminder_as_done()` use `DELETE` instead of just setting `notified = 1`?**
> The function is named "delete" from the user's perspective — when the user says `delete <id>`, they want the reminder permanently removed. The `mark_as_notified()` function in the same file sets `notified = 1` for the scheduler's use.

**14. What does `cursor.rowcount` tell you after a `DELETE` statement?**
> It gives the number of rows that were actually deleted. If `rowcount == 0`, no row with that ID existed in the database, meaning the user entered an invalid ID.

**15. What is `conn.commit()` and when is it necessary?**
> `commit()` permanently saves all changes made in the current transaction to the database file. It is required after any `INSERT`, `UPDATE`, or `DELETE` — without it, changes are lost when the connection closes.

---

## 4. reminder_scheduler.py — Background Notifications

**1. What is threading and why is it used here instead of running the scheduler in the main loop?**
> Threading allows two pieces of code to run concurrently. The scheduler must check for due reminders every minute while the main loop simultaneously waits for user commands. A single-threaded approach would block one or the other.

**2. What does `daemon=True` mean when creating a thread? What happens to a daemon thread when the main program exits?**
> A daemon thread is a background thread that is automatically killed when the main program exits. Without `daemon=True`, Python would wait for the scheduler thread to finish before closing, keeping the app alive even after the user quits.

**3. What is the purpose of the `interval` parameter in `_scheduler_loop()`? What is its default value?**
> `interval` controls how many seconds the scheduler sleeps between checks. The default is `60` seconds (1 minute), so reminders are fired within one minute of their due time.

**4. Why does the scheduler use `time.sleep(interval)` at the end of each loop?**
> To avoid running in a tight loop that would consume 100% CPU. Sleeping for 60 seconds means the scheduler only wakes up once per minute to check for due reminders.

**5. How does the `_notify()` function decide which notification method to use?**
> It tries `plyer` first. If `plyer` is not installed (`ImportError`), it falls back to platform-specific commands: `osascript` on macOS, `notify-send` on Linux. If neither works, it prints the reminder to the terminal as a last resort.

**6. What is the `plyer` library and what does `pn.notify()` do?**
> `plyer` is a Python library that provides a unified cross-platform API for system features like notifications. `pn.notify()` sends a desktop notification with a title, message, and timeout duration.

**7. How does the code handle a system where `plyer` is not installed?**
> The import is wrapped in a `try/except ImportError` block. If it fails, `pass` is executed and the code falls through to the platform-specific fallback methods.

**8. What is `platform.system()` used for? Name the three platforms handled.**
> It returns the name of the operating system as a string. The three platforms handled are `"Darwin"` (macOS), `"Linux"`, and implicitly Windows (the `print()` fallback at the end).

**9. What is `subprocess.run()` and how is it used to trigger notifications on macOS and Linux?**
> `subprocess.run()` launches an external system command from Python. On macOS it runs `osascript` (AppleScript) to show a notification; on Linux it runs `notify-send` to trigger a desktop notification via the system's notification daemon.

**10. Why is there a `try/except` inside `_scheduler_loop()`? What does it prevent?**
> Any error inside the loop (e.g., a database error or notification failure) is caught and printed, but the loop continues running. Without it, a single error would crash the entire scheduler thread, stopping all future notifications.

**11. What does `create_table()` being called inside `start_scheduler_thread()` guard against?**
> It ensures the database table exists before the scheduler tries to query it, in case the scheduler thread starts before `main()` has a chance to call `create_table()` itself.

**12. What is a race condition and could one occur here between the scheduler and the main thread both accessing the database?**
> A race condition is when two threads access shared data simultaneously, potentially corrupting it. SQLite uses file-level locking, so concurrent writes are serialised safely, but brief `OperationalError: database is locked` errors could still occur under high load.

---

## 5. ollai.py — LLM Integration (Ollama)

**1. What is Ollama and what role does it play in this project?**
> Ollama is a tool that runs large language models (LLMs) locally on your machine. In this project it acts as the "brain" that interprets free-form voice text and extracts structured reminder information (date, time, subject).

**2. What AI model is used by default? What does `llama3.2:3b` mean?**
> `llama3.2:3b` — the LLaMA 3.2 model with 3 billion parameters. "3b" indicates its size: smaller models are faster and need less RAM but may be less accurate than larger ones (e.g., 7b, 70b).

**3. What is prompt engineering? Examine `build_prompt()` — what information is injected into the prompt and why?**
> Prompt engineering is crafting the text sent to an LLM to guide its output. `build_prompt()` injects today's date, current time, "tomorrow" and "day after tomorrow" dates, and output format rules so the LLM can resolve relative dates correctly and always returns valid JSON.

**4. Why does `build_prompt()` include today's date and current time in the prompt?**
> LLMs have no awareness of the current date/time at inference. Without this context, phrases like "in 30 minutes" or "tomorrow" would be meaningless to the model.

**5. What does `shutil.which("ollama")` check? Why is this check done before running the subprocess?**
> It checks whether the `ollama` executable exists anywhere on the system PATH (similar to the Unix `which` command). If it returns `None`, Ollama is not installed and the code raises a clear `FileNotFoundError` instead of a confusing crash later.

**6. What does `subprocess.run()` do in `run_ollama()`? Why is `capture_output=True` used?**
> `subprocess.run()` executes the `ollama run <model>` shell command. `capture_output=True` redirects stdout and stderr into `result.stdout` and `result.stderr` so the program can read the LLM's response rather than having it printed directly to the terminal.

**7. What does `result.returncode != 0` indicate?**
> A non-zero return code means the subprocess exited with an error. For Ollama this typically means the model name was wrong, the model wasn't downloaded, or Ollama crashed.

**8. In `parse_llm_output()`, why is `re.sub(r"```(?:json)?", "", ...)` needed?**
> LLMs often wrap their JSON response in markdown code fences like ` ```json ... ``` `. These must be stripped before calling `json.loads()`, which only accepts clean JSON.

**9. What does `re.search(r"\{.*?\}", clean, re.DOTALL)` do? Why is `re.DOTALL` needed?**
> It finds the first `{...}` block in the string — the JSON object. `re.DOTALL` makes `.` match newline characters too, so multi-line JSON objects (where keys are on separate lines) are captured correctly.

**10. Why does the code check `{"time","date","subject"} - data.keys()`?**
> This set difference finds any keys expected from the LLM that are missing from the parsed dictionary. If any are missing, the reminder cannot be saved, so a `ValueError` is raised with a helpful message.

**11. What happens if the LLM returns `"Null"` for the time field?**
> The reminder is still saved to the database with `time = "Null"`. The Google Calendar integration is skipped (`if reminder["time"] != "Null"` check), since a calendar event requires a specific time.

**12. How does the code optionally integrate with Google Calendar? How is the availability of this feature detected?**
> At the top of the file, `from Calender_integration import add_event_to_calendar` is attempted inside a `try/except`. If it succeeds, `_calendar_available = True`. Later, this flag is checked before calling `add_event_to_calendar()`.

**13. Why is the result saved to `response.json`? What is the purpose of this file?**
> It logs the last reminder interaction (input text, raw LLM output, parsed result, DB ID) for debugging. It helps developers inspect what the LLM returned and verify the parser worked correctly.

**14. What is a graceful fallback and how is it implemented in `main()` when audio fails?**
> A graceful fallback handles an error by providing an alternative instead of crashing. If `record_speech_once()` raises an exception, the code catches it, prints a warning, and asks the user to type their reminder instead.

**15. What does `try: from Calender_integration import ... except Exception: pass` accomplish?**
> It makes Google Calendar support optional. If the `google-api-python-client` library is not installed, or `credentials.json` is missing, the import fails silently and the rest of the app continues to work without calendar features.

---

## 6. rule_based_parser.py — Rule-Based Date Parser

**1. What is the difference between this file and `ollai.py`? When would you use one over the other?**
> `ollai.py` uses a local LLM for flexible natural language understanding. `rule_based_parser.py` uses the `dateparser` library and regex — no AI required. Use the rule-based approach when Ollama is unavailable or for simpler, well-structured inputs.

**2. What is the `dateparser` library and what does it do?**
> `dateparser` is a Python library that converts natural language date/time strings (like "next Friday at 3pm" or "in 2 hours") into Python `datetime` objects without needing an LLM.

**3. What does `"PREFER_DATES_FROM": "future"` mean in the dateparser settings?**
> When a date is ambiguous (e.g., "Monday" could be last Monday or next Monday), this setting makes `dateparser` choose the future occurrence, which is the correct behaviour for a reminder app.

**4. What does `"RELATIVE_BASE": datetime.now()` do?**
> It sets the reference point for relative date phrases like "in 30 minutes" or "tomorrow". Without this, `dateparser` might use a default base time that doesn't reflect the actual current time.

**5. What happens when `dateparser.parse()` returns `None`? How does the code handle it?**
> `None` means `dateparser` could not find a date in the text. The code returns a fallback dictionary with today's date, time as `"Null"`, and the original text as the subject.

**6. Why is `timedelta` used in `_tomorrow_str()` and `_day_after_str()`?**
> `timedelta(days=1)` adds exactly one day to `datetime.now()`, giving tomorrow's date. `timedelta(days=2)` gives the day after tomorrow. This is more reliable than adding 24 hours (which could be wrong near daylight saving transitions).

**7. What is the purpose of the `patterns` list in `parse_reminder()`? What kinds of phrases do they remove?**
> They are regex patterns that strip date/time phrases from the subject text, so the reminder description doesn't include time noise. Examples removed: "tomorrow", "at 5 pm", "in 30 minutes", "next Monday".

**8. Why is `re.sub()` used with `flags=re.IGNORECASE`?**
> So patterns match regardless of capitalisation — "Tomorrow", "TOMORROW", and "tomorrow" are all removed correctly.

**9. Why is `" ".join(subject.split())` used after cleaning the subject text?**
> After removing substrings with regex, the text may contain multiple consecutive spaces. `split()` splits on any whitespace and discards empty strings; `join()` reassembles with single spaces, producing clean text.

**10. What is `build_prompt()` doing in this file — is it ever actually used by `parse_reminder()`?**
> `build_prompt()` exists as a utility to generate an LLM prompt (inherited from an earlier version). It is **not** used by `parse_reminder()` — the function uses `dateparser` and regex only. It is only used when the script is run standalone (in `__main__`).

---

## 7. Calender_integration.py — Google Calendar API

**1. What is OAuth 2.0 and why is it needed to access Google Calendar?**
> OAuth 2.0 is an authorisation framework that lets users grant an application access to their account without sharing their password. Google requires it so that the app can create calendar events on behalf of the user securely.

**2. What are `credentials.json` and `token.json`? Where does each come from?**
> `credentials.json` is downloaded from the Google Cloud Console — it contains the app's client ID and secret. `token.json` is generated automatically after the user logs in for the first time; it stores the access and refresh tokens so future runs don't require re-login.

**3. What does `SCOPES = ["https://www.googleapis.com/auth/calendar"]` restrict?**
> It limits the permissions requested from the user to only Google Calendar access. The app cannot read Gmail, Drive, or other Google services with this scope.

**4. In `_get_service()`, what does the code do if the token is expired but a refresh token exists?**
> It calls `creds.refresh(Request())`, which silently fetches a new access token from Google using the stored refresh token, without requiring the user to log in again.

**5. What is `InstalledAppFlow.from_client_secrets_file()` and when is it triggered?**
> It creates an OAuth flow object using the app credentials from `credentials.json`. It is triggered when no valid token exists (first run or token deleted), opening a browser window for the user to log in and grant permission.

**6. What does `flow.run_local_server(port=0)` do?**
> It starts a temporary local web server to receive Google's OAuth redirect after the user approves access in the browser. `port=0` lets the OS assign a free port automatically.

**7. Why is the token saved back to `token.json` after refreshing?**
> So the new (refreshed) token is persisted to disk. Without saving it, the next run would find an expired token again and trigger a new browser login unnecessarily.

**8. What does `build("calendar", "v3", credentials=creds)` return?**
> It returns a Google API service object for the Calendar API v3, authenticated with the user's credentials. All subsequent API calls (like creating events) are made through this object.

**9. In `add_event_to_calendar()`, why is `dt_end = dt + timedelta(minutes=30)` used?**
> Google Calendar events require both a start and end time. Since reminders don't have a natural duration, the code arbitrarily sets a 30-minute block as a reasonable default.

**10. What does `"reminders": {"useDefault": False, "overrides": [...]}` configure?**
> It disables Google's default reminder settings and replaces them with custom ones — a popup 10 minutes before and an email 30 minutes before the event.

**11. Why are two reminder methods (`popup` and `email`) set at different times (10 min vs 30 min)?**
> The email is sent earlier (30 min) to give the user advance notice in their inbox. The popup (10 min) is a last-minute on-screen alert for immediate attention.

**12. What does `service.events().insert(calendarId="primary", body=event).execute()` do?**
> It calls the Google Calendar API to create a new event in the user's primary calendar. `body=event` is the event dictionary. `.execute()` sends the HTTP request and returns the created event's data.

**13. What does `.get("htmlLink", "")` return and why is a default of `""` provided?**
> `htmlLink` is the URL to view the event in Google Calendar. `.get("htmlLink", "")` safely returns an empty string if the key is missing (e.g., if the API response is incomplete), preventing a `KeyError`.

---

## 8. Time_taker.py — Regex Time Parser

**1. What design pattern does the `TimeTaker` class use for parsing?**
> It uses a dictionary of named regex patterns and iterates through them in order, stopping at the first match. This is a simple form of the **Chain of Responsibility** pattern.

**2. What are the three time patterns the class recognises? Give an example input for each.**
> `"minutes"` — e.g., "in 30 minutes"; `"hours"` — e.g., "in 2 hours"; `"at_time"` — e.g., "at 5 pm" or "at 14:30".

**3. What does `r"in (\d+) minutes?"` match? What does the `?` after `s` do?**
> It matches phrases like "in 5 minutes" or "in 5 minute". The `?` makes the `s` optional, so both singular ("minute") and plural ("minutes") are matched.

**4. What does `match.group(1)` return for the pattern `r"in (\d+) minutes?"`?**
> It returns the captured number as a string — e.g., if the input is "in 45 minutes", `match.group(1)` returns `"45"`. The `int()` call then converts it to an integer.

**5. What is the default `reminder_time` if no time pattern matches in the command?**
> `now + timedelta(minutes=5)` — 5 minutes from the current time. This is a fallback so a reminder is still created even if no time was specified.

**6. How does the code handle 12-hour clock (AM/PM) conversion to 24-hour format?**
> If `am_pm == "pm"` and the hour is not 12, it adds 12 (e.g., 5 pm → 17). If `am_pm == "am"` and the hour is 12 (midnight), it sets the hour to 0. Otherwise the hour is used as-is.

**7. Why is there a check `if reminder_time < now: reminder_time += timedelta(days=1)` for the `at_time` pattern?**
> If the user says "at 9 am" and it is already 11 am, the parsed time would be in the past. Adding one day pushes it to 9 am tomorrow, which is the logical intended behaviour.

**8. Why is `re.IGNORECASE` passed as a flag?**
> So patterns match regardless of capitalisation — "In 30 Minutes", "AT 5 PM", etc. are all correctly parsed.

**9. What is the purpose of `command.replace(match.group(0), "")` when building `reminder_text`?**
> It removes the matched time phrase from the reminder text. For example, "remind me to call mom in 30 minutes" becomes "remind me to call mom" after removing "in 30 minutes".

**10. How does `TimeTaker` differ from the `dateparser`-based approach in `rule_based_parser.py`?**
> `TimeTaker` is a hand-written class with only three hardcoded patterns — simple, fast, and requires no external library. `rule_based_parser.py` uses the `dateparser` library which handles a much wider variety of natural language expressions automatically.

**11. What would happen if the user says "remind me to call mom" with no time?**
> No pattern matches, so `match` remains `None`. `reminder_text` is set to `command` (the full string minus "remind me" and "to"). `reminder_time` defaults to 5 minutes from now.

---

## 9. check_db.py — Database Viewer Utility

**1. What is the purpose of `check_db.py`? Is it part of the main app flow?**
> It is a standalone developer/admin utility for inspecting the database directly. It is not imported or called by `main.py` — it is run separately (`python check_db.py`) to view, debug, or manually delete reminders.

**2. How does `view_all_reminders()` differ from `view_pending_reminders()` in `database.py`?**
> `view_all_reminders()` retrieves every row including notified/done ones (`SELECT` without a `WHERE` clause). `view_pending_reminders()` filters with `WHERE notified = 0` to show only active reminders.

**3. What SQL column is used to distinguish pending from done reminders?**
> The `notified` column. `0` = pending (not yet notified), `1` = done (notification already fired).

**4. What does `cursor.rowcount == 0` check after a `DELETE` statement?**
> It checks if any rows were actually deleted. If zero rows were affected, the ID the user entered does not exist in the database, and an appropriate message is shown.

**5. Why is user input wrapped in `int(input(...))` and a `try/except ValueError`?**
> `input()` always returns a string. `int()` converts it to an integer for use in the SQL query. If the user types a non-numeric value (e.g., "abc"), `int()` raises a `ValueError`, which is caught to display a friendly error message instead of crashing.

**6. Why is `KeyboardInterrupt` caught in the `if __name__ == "__main__"` block?**
> So the user can exit the menu at any time by pressing `Ctrl+C` without seeing a Python traceback. The exception is caught and a clean exit message is printed instead.

---

## 10. main.py — CLI Entry Point

**1. What is `if __name__ == "__main__"` and why is every Python file's standalone code inside it?**
> `__name__` is `"__main__"` only when a file is run directly. When the file is imported as a module, `__name__` is the module name, so the block is skipped. This prevents test/demo code from running when the module is imported by another file.

**2. How does `sys.argv` work? What would `sys.argv` contain when running `python main.py --no-audio`?**
> `sys.argv` is a list of command-line arguments. For `python main.py --no-audio`, it would be `["main.py", "--no-audio"]`. The code checks `"--no-audio" not in sys.argv` to decide whether to use the microphone.

**3. What does `line.split(maxsplit=1)` do? Why `maxsplit=1` specifically?**
> It splits the input into at most 2 parts. For `"type remind me to call mom"`, `parts = ["type", "remind me to call mom"]`. `maxsplit=1` ensures the rest of the text after the command word is kept together as one string.

**4. Why is `from voice2 import record_speech_once` done inside the `if` block rather than at the top of the file?**
> It is a **lazy import** — the `vosk` and `pyaudio` libraries (which require hardware) are only imported when actually needed. This lets the program start faster and avoids errors on systems without a microphone when running in `--no-audio` mode.

**5. What does `start_scheduler_thread(interval=60)` do in relation to the main loop?**
> It starts the reminder scheduler in a separate background (daemon) thread. This thread runs independently, checking every 60 seconds for due reminders and firing notifications, while the main thread handles user commands.

**6. Why is `print("Command: ", end="", flush=True)` used with `flush=True`?**
> `end=""` prevents a newline so the cursor stays on the same line as the prompt. `flush=True` forces the output buffer to be written to the terminal immediately, ensuring the prompt appears before `input()` waits for the user.

**7. What is the purpose of `time.sleep(1)` inside the `except Exception` block?**
> It adds a 1-second pause after an unexpected error before the loop continues. This prevents the app from flooding the terminal with error messages in a tight crash loop if an error recurs rapidly.

**8. What does the `finally` block guarantee, and is there one in `main()`?**
> A `finally` block always runs whether an exception occurred or not. There is no `finally` in `main()` — clean-up of threads isn't needed because the scheduler thread is a daemon and dies automatically when the program exits.

**9. How does the app handle an unknown command like `"foo"`?**
> The `else` branch at the bottom of the command chain prints `"Unknown command 'foo'. Type 'help' for available commands."` and the loop continues waiting for the next input.

**10. Why does `_edit_reminder_cli()` pass `None` (via `or None`) to `edit_reminder()` when a field is left blank?**
> `edit_reminder()` only updates fields that are not `None`. Passing `None` for a blank input tells it to leave that field unchanged in the database, so the user can edit just one field without accidentally wiping the others.

---

## 11. Design & Architecture Questions

**1. Why is the database logic separated into its own file (`database.py`) rather than written directly in `main.py`?**
> Separation makes the code easier to maintain, test, and reuse. Any part of the project (scheduler, CLI, check_db) can import `database.py` without duplicating SQL code. If the database schema changes, only `database.py` needs updating.

**2. What is separation of concerns and how does this project demonstrate it?**
> Separation of concerns means each module has one clear responsibility. Here: `voice2.py` handles audio, `ollai.py` handles AI parsing, `database.py` handles storage, `reminder_scheduler.py` handles timing, and `main.py` handles user interaction — none of these cross into each other's domain.

**3. Why is Ollama used instead of calling an online API like OpenAI? What are the trade-offs?**
> Ollama runs the LLM locally — no API key needed, no cost per call, no internet required, and user data stays private. The trade-off is that local models (3b parameters) are less capable than large cloud models, and require a powerful-enough machine to run.

**4. Could two threads writing to the same SQLite database at the same time cause issues? How does SQLite handle this?**
> Yes, concurrent writes can cause a `database is locked` error. SQLite serialises writes using file-level locking — only one writer can proceed at a time. For this app's low frequency of writes, this is acceptable.

**5. What would you change to make this project handle multiple users?**
> Replace SQLite with a proper server-based database (e.g., PostgreSQL), add a `user_id` column to the reminders table, add authentication, and separate each user's reminders in queries.

**6. The project has two parsers: `Time_taker.py` and `rule_based_parser.py`. Why might both exist?**
> They likely represent different stages of development. `Time_taker.py` is a simpler, hand-crafted version written first. `rule_based_parser.py` is a more complete replacement using `dateparser`. Both are kept as reference implementations.

**7. If you wanted to add a web interface instead of a CLI, which files would you NOT need to change?**
> `database.py`, `reminder_scheduler.py`, `ollai.py`, `voice2.py`, and `Calender_integration.py` are all backend/logic files and would remain unchanged. Only `main.py` (the CLI loop) would be replaced with a web framework like Flask.

**8. What is the role of `response.json`? Is saving to a JSON file a good long-term approach?**
> It logs the most recent voice input → LLM output → parsed reminder pipeline for debugging. It is not a good long-term approach — each run overwrites the previous log, so history is lost. A proper logging system or database table would be better.

**9. What security concerns exist with `credentials.json` and `token.json` being in the project folder?**
> Anyone with access to these files can impersonate the app and access the user's Google Calendar. They should never be committed to version control (add to `.gitignore`), and ideally stored in a secure location outside the project folder.

**10. How would you write unit tests for `parse_reminder()` in `rule_based_parser.py`?**
> Use Python's `unittest` or `pytest`. Create test cases with known inputs (e.g., `"call mom tomorrow at 3pm"`) and assert the output dictionary has the correct `date`, `time`, and `subject`. Mock `datetime.now()` to make tests time-independent.

---

## 12. Python Concepts Tested by This Code

**1. What is the difference between `str.strip()`, `str.lower()`, and `str.split()`?**
> `strip()` removes leading/trailing whitespace. `lower()` converts all characters to lowercase. `split()` splits the string into a list of words on whitespace (or a given delimiter).

**2. Explain f-strings with an example from the code.**
> An f-string starts with `f"..."` and embeds Python expressions inside `{}`. Example from `main.py`: `f"Mode: {'Voice' if use_audio else 'Text (--no-audio)'}"` — the expression inside `{}` is evaluated and inserted into the string at runtime.

**3. What is a `try/except/finally` block? Give an example from this project.**
> `try` runs code that might fail; `except` catches specific errors; `finally` always runs for cleanup. Example from `record_speech_once()`: the `try` listens for audio, `KeyboardInterrupt` is caught to return partial results, and `finally` always closes the microphone stream.

**4. What is the difference between a module and a package in Python?**
> A module is a single `.py` file. A package is a directory containing an `__init__.py` file and multiple modules. In this project, `database.py` is a module; `venv/Lib/site-packages/pip` is a package.

**5. What does `import json` give you, and how is `json.loads()` vs `json.dumps()` used?**
> `import json` provides tools to work with JSON data. `json.loads(string)` **parses** a JSON string into a Python dict/list. `json.dumps(obj)` **serialises** a Python object into a JSON string. The project uses `json.loads()` to read Vosk results and `json.dump()` to write `response.json`.

**6. What is `re.search()` vs `re.sub()` vs `re.DOTALL`?**
> `re.search(pattern, string)` finds the first match of a pattern anywhere in a string, returning a match object or `None`. `re.sub(pattern, replacement, string)` replaces all matches with the replacement string. `re.DOTALL` is a flag that makes `.` match newline characters in addition to all other characters.

**7. What is the difference between `thread.daemon = True` and a non-daemon thread?**
> When all non-daemon threads finish, Python exits, killing any remaining daemon threads automatically. A non-daemon thread keeps the program alive until it finishes on its own. The scheduler uses `daemon=True` so the app exits cleanly when the user quits.

**8. What does `with open("file", "w") as f` do, and why use it over `f = open(...)`?**
> It opens the file, executes the block, then automatically closes the file when the block exits — even if an exception occurs. `f = open(...)` requires `f.close()` to be called manually; if the code crashes before that, the file may be left open or partially written.

**9. What is a dictionary in Python? How is one accessed with `.get("key", default)`?**
> A dictionary is a collection of key-value pairs, e.g., `{"time": "15:00", "date": "01-Jun-2026"}`. `.get("key", default)` returns the value for `"key"` if it exists, or `default` if it does not — preventing a `KeyError` crash.

**10. What is `timedelta` and how is it used to calculate future dates/times?**
> `timedelta` from the `datetime` module represents a duration of time. Adding it to a `datetime` object shifts the date/time forward. Example: `datetime.now() + timedelta(days=1)` gives tomorrow's date; `datetime.now() + timedelta(minutes=30)` gives the time 30 minutes from now.
