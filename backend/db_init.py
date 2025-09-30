# backend/db_init.py
import sqlite3
import random
from datetime import datetime, timedelta

DB_PATH = "scheduler.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Create tables
cursor.execute("""
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    department TEXT,
    duty_start TEXT,
    duty_end TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_name TEXT,
    doctor_id INTEGER,
    department TEXT,
    time_slot TEXT,
    emergency INTEGER DEFAULT 0
)
""")

# Clear old data
cursor.execute("DELETE FROM doctors")
cursor.execute("DELETE FROM appointments")
conn.commit()

# Departments and doctors with duty times
departments = {
    "Ortho": [
        ("Dr. Jayshankar", "09:00", "11:00"),
        ("Dr. Shalu Susan", "10:00", "12:00"),
        ("Dr. Alex", "14:00", "16:00")
    ],
    "Physician": [
        ("Dr. Aravind", "09:00", "12:00"),
        ("Dr. Deepak", "10:00", "13:00"),
        ("Dr. Kripa", "14:00", "16:30")
    ],
    "Surgeon": [
        ("Dr. Arjun", "09:00", "12:00"),
        ("Dr. Aleena", "10:00", "13:00"),
        ("Dr. Radhakrishnan", "17:00", "19:00")
    ],
    "Dietician": [
        ("Dr. Sreelekshmi", "09:00", "11:00"),
        ("Dr. Athira", "10:00", "12:00"),
        ("Dr. Harikrishnan", "10:00", "12:00")
    ]
}

# Insert doctors
doctor_ids = {}
for dept, docs in departments.items():
    for name, start, end in docs:
        cursor.execute(
            "INSERT INTO doctors (name, department, duty_start, duty_end) VALUES (?, ?, ?, ?)",
            (name, dept, start, end)
        )
        doctor_ids[name] = cursor.lastrowid

# Realistic patient names
first_names = [
    "Akhil", "Anand", "Priya", "Sana", "Rohit", "Meera", "Arjun", "Nisha",
    "Kajal", "Vikas", "Anjali", "Rita", "Deepak", "Shreya", "Alan", "Brian",
    "Chitra", "Dinesh", "Ela", "Farah", "Gopal", "Hina", "Isha", "Jatin",
    "Kiran", "Lina", "Maya", "Naveen", "Omar", "Pooja", "Quinn", "Rakesh"
]
last_names = [
    "Sharma", "Patel", "Reddy", "Kumar", "Singh", "Nair", "Thomas", "Menon",
    "Iyer", "Joseph", "Das", "Gupta", "Chowdhury"
]

def generate_slots(duty_start, duty_end):
    """Generate 15-minute slots between start and end times."""
    slots = []
    start_dt = datetime.strptime(duty_start, "%H:%M")
    end_dt = datetime.strptime(duty_end, "%H:%M")
    current = start_dt
    while current <= end_dt:
        slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=15)
    return slots

# Seed random appointments for each doctor within their duty time
for name, did in [(n, doctor_ids[n]) for n in doctor_ids]:
    cursor.execute("SELECT duty_start, duty_end, department FROM doctors WHERE id=?", (did,))
    duty_start, duty_end, dept = cursor.fetchone()
    
    available_slots = generate_slots(duty_start, duty_end)
    num_appointments = random.randint(1, min(6, len(available_slots)))  # don't exceed slot count
    chosen_slots = random.sample(available_slots, num_appointments)

    for slot in chosen_slots:
        patient_name = f"{random.choice(first_names)} {random.choice(last_names)}"
        cursor.execute(
            "INSERT INTO appointments (patient_name, doctor_id, department, time_slot) VALUES (?, ?, ?, ?)",
            (patient_name, did, dept, slot)
        )

conn.commit()
conn.close()
print("Database created and seeded with realistic names and valid duty-time appointments.")
