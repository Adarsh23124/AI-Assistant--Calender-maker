import datetime
import re
 
 
class TimeTaker:
    def parse_command(self, command):
        patterns = {
            "minutes": r"in (\d+) minutes?",
            "hours":   r"in (\d+) hours?",
            "at_time": r"at (\d{1,2}):?(\d{0,2})\s*(am|pm)?",
        }
        now = datetime.datetime.now()
        reminder_time = now + datetime.timedelta(minutes=5)
        match = None
        for pattern_name, pattern in patterns.items():
            match = re.search(pattern, command, re.IGNORECASE)
            if match:
                if pattern_name == "minutes":
                    reminder_time = now + datetime.timedelta(minutes=int(match.group(1)))
                elif pattern_name == "hours":
                    reminder_time = now + datetime.timedelta(hours=int(match.group(1)))
                elif pattern_name == "at_time":
                    hour   = int(match.group(1))
                    minute = int(match.group(2)) if match.group(2) else 0
                    am_pm  = match.group(3)
                    if am_pm:
                        am_pm = am_pm.lower()
                        if am_pm == "pm" and hour != 12:
                            hour += 12
                        elif am_pm == "am" and hour == 12:
                            hour = 0
                    reminder_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if reminder_time < now:
                        reminder_time += datetime.timedelta(days=1)
                break
        reminder_text = command.replace(match.group(0), "") if match else command
        reminder_text = reminder_text.replace("remind me","").replace(" to ","").strip()
        return {
            "text": reminder_text or "Generic reminder",
            "time": reminder_time.strftime("%Y-%m-%d %H:%M:%S"),
        }
 
 
if __name__ == "__main__":
    parser = TimeTaker()
    tests = [
        "remind me to call mom in 30 minutes",
        "remind me to take medicine in 2 hours",
        "remind me to join meeting at 5 pm",
    ]
    for cmd in tests:
        print(f"Command : {cmd}")
        print(f"Parsed  : {parser.parse_command(cmd)}\n")
