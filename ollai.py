import json
import re
import shutil
import sys
from datetime import datetime, timedelta
 
from database import create_table, add_reminder
 
_calendar_available = False
try:
    from Calender_integration import add_event_to_calendar
    _calendar_available = True
except Exception:
    pass
 
 
def _today_str():
    """Returns today's date in DD-Mon-YYYY format as a string."""
    return datetime.now().strftime("%d-%b-%Y")

def _tomorrow_str():
    """Returns tomorrow's date in DD-Mon-YYYY format as a string."""
    return (datetime.now()+timedelta(days=1)).strftime("%d-%b-%Y")

def _day_after_str():
    """Returns the day after tomorrow's date in DD-Mon-YYYY format as a string."""
    return (datetime.now()+timedelta(days=2)).strftime("%d-%b-%Y")

def _current_time():
    """Returns the current time in HH:MM format as a string."""
    return datetime.now().strftime("%H:%M")
 
 
def build_prompt(rec_text: str) -> str:
    return (
        "The user can start the sentence with 'make me a reminder' or just say the reminder directly.\n"
        "You are a reminder parser. Convert the spoken text into a reminder.\n"
        "Today is {today}. Current time is {now}.\n\n"
        "Rules:\n"
        "- 'tomorrow' = {tomorrow}\n"
        "- 'day after tomorrow' = {dat}\n"
        "- 'in X minutes' -> add X minutes to current time\n"
        "- 'in X hours'   -> add X hours to current time\n"
        "- No date mentioned -> use today: {today}\n"
        "- No time mentioned -> use 'Null'\n"
        "- Time in 24-hour HH:MM format\n"
        "- Date in DD-Mon-YYYY format (e.g. 20-Oct-2025)\n\n"
        "Respond ONLY with valid JSON, no extra text:\n"
        '{{ "time": "HH:MM or Null", "date": "DD-Mon-YYYY", "subject": "reminder text" }}\n\n'
        "Spoken text: {text}"
    ).format(today=_today_str(), tomorrow=_tomorrow_str(),
             dat=_day_after_str(), now=_current_time(), text=rec_text)
 
 
def run_ollama(prompt: str, model: str = "llama3.2:3b") -> str:
    import subprocess
    if shutil.which("ollama") is None:
        raise FileNotFoundError("ollama not found in PATH. Is Ollama installed?")
    result = subprocess.run(
        ["ollama", "run", model], input=prompt,
        capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError(f"Ollama error: {result.stderr.strip()}")
    return result.stdout.strip()
 
 
def parse_llm_output(llm_output: str) -> dict:
    # Strip markdown code fences ( ‘ ‘ ‘ json ... ‘ ‘ ‘) if present
    clean = re.sub(r"```(?:json)?", "", llm_output).replace("```","").strip()
    # Extract the first { ... } JSON object
    match = re.search(r"\{.*?\}", clean, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON found in LLM output:\n{llm_output}")
    data = json.loads(match.group())
    missing = {"time","date","subject"} - data.keys()
    if missing:
        raise ValueError(f"LLM JSON missing keys: {missing}")
    return data
 
 
def process_voice_input(rec_text: str, model: str = "llama3.2:3b"):
    if not rec_text.strip():
        print("No input text."); return None
    print(f"\nRecorded: {rec_text}")
    prompt     = build_prompt(rec_text)
    print("Asking Ollama...")
    llm_output = run_ollama(prompt, model)
    print(f"LLM: {llm_output}")
    reminder   = parse_llm_output(llm_output)
    print(f"Parsed: {reminder}")
    # Save the reminder to database
    create_table()
    rid = add_reminder(reminder["date"], reminder["time"], reminder["subject"])
    print(f"Saved to database (ID={rid})")
    with open("response.json","w",encoding="utf-8") as f:
        json.dump({"model":model,"input":rec_text,"llm_output":llm_output,"parsed":reminder,"db_id":rid},f,indent=4)
    if _calendar_available and reminder["time"] != "Null":
        try:
            link = add_event_to_calendar(reminder["subject"], reminder["date"], reminder["time"])
            print(f"Google Calendar event: {link}")
            reminder["calendar_link"] = link
        except Exception as exc:
            print(f"Calendar error (reminder still saved): {exc}")
    elif not _calendar_available:
        print("Google Calendar not configured - skipping.")
    return reminder
 
 
def main(use_audio: bool = True):
    rec_text = ""
    if use_audio:
        try:
            from voice2 import record_speech_once
            rec_text = record_speech_once()
        except Exception as exc:
            print(f"Audio failed: {exc}", file=sys.stderr)
            print("Type your reminder (or leave empty to abort):")
            try: rec_text = input().strip()
            except: rec_text = ""
    if not rec_text:
        print("Nothing provided - exiting."); return
    try:
        process_voice_input(rec_text)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
 
 
if __name__ == "__main__":
    main(use_audio="--no-audio" not in sys.argv)
