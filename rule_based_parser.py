# rule_based_parser.py

import re
import json
from datetime import datetime, timedelta

import dateparser

from voice2 import record_speech_once


# -----------------------------
# Helper Functions
# -----------------------------

def _today_str():
    return datetime.now().strftime("%d-%b-%Y")


def _tomorrow_str():
    return (datetime.now() + timedelta(days=1)).strftime("%d-%b-%Y")


def _day_after_str():
    return (datetime.now() + timedelta(days=2)).strftime("%d-%b-%Y")


def _current_time():
    return datetime.now().strftime("%H:%M")


# -----------------------------
# Prompt Builder
# -----------------------------

def build_prompt(rec_text: str) -> str:

    return (
        "You are a reminder parser. Convert the spoken text "
        "into a reminder.\n"

        "Today is {today}. Current time is {now}.\n\n"

        "Rules:\n"

        "- 'tomorrow' = {tomorrow}\n"
        "- 'day after tomorrow' = {dat}\n"
        "- 'in X minutes' -> add X minutes to current time\n"
        "- 'in X hours' -> add X hours to current time\n"
        "- No date mentioned -> use today: {today}\n"
        "- No time mentioned -> use 'Null'\n"
        "- Time in 24-hour HH:MM format\n"
        "- Date in DD-Mon-YYYY format (e.g. 20-Oct-2025)\n\n"

        "Respond ONLY with valid JSON, no extra text:\n"

        '{{ "time": "HH:MM or Null", '
        '"date": "DD-Mon-YYYY", '
        '"subject": "reminder text" }}\n\n'

        "Spoken text: {text}"
    ).format(
        today=_today_str(),
        tomorrow=_tomorrow_str(),
        dat=_day_after_str(),
        now=_current_time(),
        text=rec_text
    )


# -----------------------------
# Rule-Based Parser
# -----------------------------

def parse_reminder(text):

    parsed_date = dateparser.parse(
        text,
        settings={
            "PREFER_DATES_FROM": "future",
            "RELATIVE_BASE": datetime.now(),
        }
    )

    if not parsed_date:
        return {
            "time": "Null",
            "date": _today_str(),
            "subject": text
        }

    # Remove time phrases from subject
    subject = text.lower()

    patterns = [
        r"tomorrow",
        r"day after tomorrow",
        r"today",
        r"tonight",
        r"in\s+\d+\s+(minutes?|hours?|days?)",
        r"next\s+\w+",
        r"at\s+\d{1,2}(:\d{2})?\s*(am|pm)?",
        r"\d{1,2}(:\d{2})?\s*(am|pm)",
    ]

    for pattern in patterns:
        subject = re.sub(pattern, "", subject, flags=re.IGNORECASE)

    subject = subject.replace("remind me", "")
    subject = subject.replace("set reminder", "")
    subject = subject.strip()

    subject = " ".join(subject.split())

    # Time handling
    parsed_time = parsed_date.strftime("%H:%M")

    return {
        "time": parsed_time,
        "date": parsed_date.strftime("%d-%b-%Y"),
        "subject": subject
    }


# -----------------------------
# Main
# -----------------------------

if __name__ == "__main__":

    print("\n=== Voice Reminder System ===\n")

    # Start Vosk speech recognition
    speech_text = record_speech_once()

    print("\nSpeech captured:")
    print(speech_text)

    # Build prompt
    prompt = build_prompt(speech_text)

    print("\nGenerated Prompt:\n")
    print(prompt)

    # Parse reminder
    result = parse_reminder(speech_text)

    print("\nParsed JSON Output:\n")
    print(json.dumps(result, indent=4))