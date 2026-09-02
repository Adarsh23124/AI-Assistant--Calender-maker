import sqlite3
from datetime import datetime
 
 
def get_connection(db_name: str = "reminders.db"):
    conn = sqlite3.connect(db_name)
    return conn
 
 
def create_table():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT NOT NULL,
                time        TEXT NOT NULL,
                subject     TEXT NOT NULL,
                notified    INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT NOT NULL
            )
        """)
        conn.commit()
 
 
def add_reminder(date: str, time: str, subject: str) -> int:
    with get_connection() as conn:
        cursor = conn.cursor()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            "INSERT INTO reminders (date, time, subject, created_at) VALUES (?, ?, ?, ?)",
            (date, time, subject, created_at),
        )
        conn.commit()
        return cursor.lastrowid
 
 
def get_due_reminders():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, date, time, subject FROM reminders WHERE notified = 0")
        rows = cursor.fetchall()
    due = []
    for row in rows:
        rid, date_str, time_str, subject = row
        try:
            dt = datetime.strptime(f"{date_str} {time_str}", "%d-%b-%Y %H:%M")
            if dt.strftime("%Y-%m-%d %H:%M") <= now_str:
                due.append(row)
        except ValueError:
            pass
    return due
 
 
def mark_as_notified(reminder_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET notified = 1 WHERE id = ?", (reminder_id,))
        conn.commit()
 
 
def view_pending_reminders():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, date, time, subject, created_at FROM reminders WHERE notified = 0"
        )
        rows = cursor.fetchall()
    print("\n  Pending Reminders:")
    if not rows:
        print("  No pending reminders.")
    else:
        for row in rows:
            print(f"  [{row[0]}] {row[1]} {row[2]} - {row[3]}  (added: {row[4]})")
    print()
 
 
def edit_reminder(reminder_id: int, date: str = None, time: str = None, subject: str = None):
    fields, values = [], []
    if date    is not None: fields.append("date = ?");    values.append(date)
    if time    is not None: fields.append("time = ?");    values.append(time)
    if subject is not None: fields.append("subject = ?"); values.append(subject)
    if not fields:
        print("Nothing to update."); return
    values.append(reminder_id)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE reminders SET {', '.join(fields)} WHERE id = ?", values)
        conn.commit()
    print(f"Reminder {reminder_id} updated.")


def mark_reminder_as_done(reminder_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        conn.commit()
    print(f"Reminder {reminder_id} removed.")
 
 
if __name__ == "__main__":
    create_table()
    rid = add_reminder("20-Oct-2025", "15:20", "Test reminder")
    print(f"Added ID {rid}")
    view_pending_reminders()
    mark_reminder_as_done(rid)
