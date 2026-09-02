import sys
import time
import threading
import platform
from database import create_table, get_due_reminders, mark_as_notified
 
 
def _notify(title: str, message: str):
    try:
        from plyer import notification as pn
        pn.notify(title=title, message=message, app_name="Voice Reminder", timeout=15)
        return
    except ImportError:
        pass
    system = platform.system()
    try:
        if system == "Darwin":
            import subprocess
            subprocess.run(["osascript","-e",f'display notification "{message}" with title "{title}"'],check=False)
            return
        if system == "Linux":
            import subprocess
            subprocess.run(["notify-send", title, message], check=False)
            return
    except Exception as exc:
        print(f"Notification error: {exc}", file=sys.stderr)
    print(f"\nREMINDER: {title} - {message}\n")
 
 
def _scheduler_loop(interval: int = 60):
    print("Scheduler started (checks every minute).")
    while True:
        try:
            for rid, date_str, time_str, subject in get_due_reminders():
                _notify("Reminder", f"{subject}  ({date_str} {time_str})")
                print(f"Fired reminder [{rid}]: {subject}")
                mark_as_notified(rid)
        except Exception as exc:
            print(f"Scheduler error: {exc}", file=sys.stderr)
        time.sleep(interval)
 
 
def start_scheduler_thread(interval: int = 60) -> threading.Thread:
    create_table()
    t = threading.Thread(target=_scheduler_loop, args=(interval,), daemon=True, name="ReminderScheduler")
    t.start()
    return t
 
 
if __name__ == "__main__":
    create_table()
    try:
        _scheduler_loop(60)
    except KeyboardInterrupt:
        print("\nScheduler stopped.")
