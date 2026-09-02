import sqlite3
from datetime import datetime

DB_NAME = "reminders.db"

def get_connection():
    """Establishes and returns a connection to the SQLite database."""
    return sqlite3.connect(DB_NAME)


def view_all_reminders():
    """Displays all reminders in the database, including pending and completed ones, with detailed information."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, date, time, subject, notified, created_at FROM reminders")
        rows = cursor.fetchall()

    print("\n" + "="*65)
    print("         ALL REMINDERS IN DATABASE")
    print("="*65)

    if not rows:
        print("  No reminders found in the database.")
    else:
        for row in rows:
            rid, date, time, subject, notified, created_at = row
            status = "✅ Done / Notified" if notified else "⏳ Pending"
            print(f"\n  ID       : {rid}")
            print(f"  Subject  : {subject}")
            print(f"  Date     : {date}")
            print(f"  Time     : {time}")
            print(f"  Status   : {status}")
            print(f"  Created  : {created_at}")
            print("  " + "-"*50)

    print(f"\n  Total reminders: {len(rows)}")
    print("="*65 + "\n")


def view_pending_only():
    """Displays only the pending reminders that have not been notified yet."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, date, time, subject, created_at FROM reminders WHERE notified = 0"
        )
        rows = cursor.fetchall()

    print("\n" + "="*65)
    print("         PENDING REMINDERS")
    print("="*65)

    if not rows:
        print("  No pending reminders.")
    else:
        for row in rows:
            rid, date, time, subject, created_at = row
            print(f"\n  ID       : {rid}")
            print(f"  Subject  : {subject}")
            print(f"  Date     : {date}  at  {time}")
            print(f"  Created  : {created_at}")
            print("  " + "-"*50)

    print(f"\n  Total pending: {len(rows)}")
    print("="*65 + "\n")


def delete_reminder():
    """Prompts the user to enter a reminder ID and deletes the corresponding reminder from the database."""
    view_all_reminders()
    try:
        rid = int(input("  Enter the ID of the reminder to delete: "))
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM reminders WHERE id = ?", (rid,))
            conn.commit()
            if cursor.rowcount == 0:
                print(f"  No reminder found with ID {rid}.")
            else:
                print(f"  Reminder {rid} deleted successfully.")
    except ValueError:
        print("  Invalid input — please enter a number.")


def menu():
    """Displays the main menu for the database viewer and handles user choices for viewing or deleting reminders."""
    while True:
        print("\n" + "="*65)
        print("         DATABASE VIEWER — VoiceReminder")
        print("="*65)
        print("  1. View ALL reminders (pending + done)")
        print("  2. View PENDING reminders only")
        print("  3. Delete a reminder by ID")
        print("  4. Exit")
        print("="*65)

        choice = input("  Choose an option (1-4): ").strip()

        if choice == "1":
            view_all_reminders()
        elif choice == "2":
            view_pending_only()
        elif choice == "3":
            delete_reminder()
        elif choice == "4":
            print("  Exiting database viewer.\n")
            break
        else:
            print("  Invalid choice — please enter 1, 2, 3 or 4.")

if __name__ == "__main__":
    try:
        menu()
    except KeyboardInterrupt:
        print("\n  Exiting.\n")
