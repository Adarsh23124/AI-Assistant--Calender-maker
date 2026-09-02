import sys
import time
from database import create_table, view_pending_reminders, edit_reminder, mark_reminder_as_done
from reminder_scheduler import start_scheduler_thread
from ollai import process_voice_input


def print_help():
    print("\n  Commands:")
    print("  add / voice       - Add a reminder via voice")
    print("  type <text>       - Add a reminder directly as text")
    print("  list              - Show pending reminders")
    print("  edit <id>         - Edit a reminder by ID")
    print("  delete <id>       - Delete a reminder by ID")
    print("  help              - Show this menu")
    print("  quit              - Exit\n")


def _edit_reminder_cli(reminder_id: int):
    print(f"  Editing reminder ID {reminder_id}. Press Enter to keep current value.")
    subject = input("  New subject    : ").strip()
    date    = input("  New date (DD-Mon-YYYY): ").strip()
    time_   = input("  New time (HH:MM): ").strip()
    edit_reminder(
        reminder_id,
        date    = date    or None,
        time    = time_   or None,
        subject = subject or None,
    )


def main():
    # use_audio = "--no-audio" not in sys.argv — Checks if the user ran the program with the --no-audio
    #flag. If they did, use_audio = False (skip microphone).

    use_audio = "--no-audio" not in sys.argv

    print("=" * 55)
    print("   Voice-Controlled Reminder App")
    print("=" * 55)
    print(f"   Mode: {'Voice' if use_audio else 'Text (--no-audio)'}")
    print_help()

    create_table()
    view_pending_reminders()
    start_scheduler_thread(interval=60)
    print("Background scheduler running.\n")

    while True:
        try:
            print("Command: ", end="", flush=True)
            line = input().strip()

            if not line:
                continue

            parts = line.split(maxsplit=1)
            cmd   = parts[0].lower()
            arg   = parts[1] if len(parts) > 1 else ""

            if cmd in {"quit", "exit"}:
                print("Goodbye!"); break

            elif cmd in {"help", "?"}:
                print_help()

            elif cmd == "list":
                view_pending_reminders()

            elif cmd in {"add", "voice"}:
                if use_audio:
                    print("Listening... (speak your reminder)")
                    from voice2 import record_speech_once
                    text = record_speech_once()
                    if not text:
                        print("Nothing captured — try again.\n"); continue
                else:
                    print("Type your reminder: ", end="", flush=True)
                    text = input().strip()
                result = process_voice_input(text)
                if result:
                    print(f"\nReminder set: \"{result['subject']}\" on {result['date']} at {result['time']}\n")
                else:
                    print("Could not create reminder — please try again.\n")

            elif cmd == "type":
                text = arg if arg else input("  Type your reminder: ").strip()
                if not text: continue
                result = process_voice_input(text)
                if result:
                    print(f"\nReminder set: \"{result['subject']}\" on {result['date']} at {result['time']}\n")
                else:
                    print("Could not create reminder — please try again.\n")

            elif cmd == "edit":
                if not arg:
                    print("Usage: edit <id>"); continue
                try:
                    _edit_reminder_cli(int(arg))
                    view_pending_reminders()
                except ValueError:
                    print(f"Invalid ID: {arg}")

            elif cmd == "delete":
                if not arg:
                    print("Usage: delete <id>"); continue
                try:
                    mark_reminder_as_done(int(arg))
                    view_pending_reminders()
                except ValueError:
                    print(f"Invalid ID: {arg}")

            else:
                print(f"Unknown command '{cmd}'. Type 'help' for available commands.\n")

        except KeyboardInterrupt:
            print("\nGoodbye!"); break
        except Exception as exc:
            print(f"Error: {exc}\n", file=sys.stderr)
            time.sleep(1)


if __name__ == "__main__":
    main()
