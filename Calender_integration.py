
import os
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
 
SCOPES           = ["https://www.googleapis.com/auth/calendar"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE       = "token.json"
 
 
def _get_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(
                    "credentials.json not found. Download it from Google Cloud Console."
                )
            flow  = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    return build("calendar", "v3", credentials=creds)
 
 
def add_event_to_calendar(title: str, date_str: str, time_str: str,
                           description: str = "Voice Reminder",
                           timezone: str = "Europe/London") -> str:
    dt     = datetime.strptime(f"{date_str} {time_str}", "%d-%b-%Y %H:%M")
    dt_end = dt + timedelta(minutes=30)
    fmt    = "%Y-%m-%dT%H:%M:%S"
    event  = {
        "summary": title,
        "description": description,
        "start": {"dateTime": dt.strftime(fmt),     "timeZone": timezone},
        "end":   {"dateTime": dt_end.strftime(fmt), "timeZone": timezone},
        "reminders": {"useDefault": False, "overrides": [
            {"method": "popup", "minutes": 10},
            {"method": "email", "minutes": 30},
        ]},
    }
    service = _get_service()
    created = service.events().insert(calendarId="primary", body=event).execute()
    return created.get("htmlLink", "")
 
 
if __name__ == "__main__":
    from datetime import date
    d    = (date.today() + timedelta(days=1)).strftime("%d-%b-%Y")
    link = add_event_to_calendar("Test from Voice Assistant", d, "10:00")
    print(f"Event created: {link}")
