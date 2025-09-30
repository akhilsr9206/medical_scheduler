import sqlite3
import random

DB_PATH = "scheduler.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Clear old data
cursor.execute("DELETE FROM doctors")
cursor.execute("DELETE FROM appointments")

# Departments and doctors
departments = {
    "Ortho": ["Dr. Smith", "Dr. John", "Dr. Alice"],
    "Physician": ["Dr. Bob", "Dr. Carol", "Dr. Eve"],
    "Surgeon": ["Dr. Mallory", "Dr. Trent", "Dr. Oscar"],
    "Dietician": ["Dr. Grace", "Dr. Heidi"]
}

# Insert doctors
doctor_ids = {}
for dept, doctors in departments.items():
    for doctor in doctors:
        cursor.execute("INSERT INTO doctors (name, department) VALUES (?, ?)", (doctor, dept))
        doctor_ids[doctor] = cursor.lastrowid

# Example slots
slots = ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"]

# Seed appointments: each doctor has some slots taken
patients_counter = 1
for dept, doctors in departments.items():
    for doctor in doctors:
        num_patients = random.randint(2, 5)
        taken_slots = random.sample(slots, num_patients)
        for slot in taken_slots:
            patient_name = f"Patient_{patients_counter}"
            cursor.execute(
                "INSERT INTO appointments (patient_name, doctor_id, department, time_slot) VALUES (?, ?, ?, ?)",
                (patient_name, doctor_ids[doctor], dept, slot)
            )
            patients_counter += 1

conn.commit()
conn.close()
print("Seeded multiple doctors and patients")
