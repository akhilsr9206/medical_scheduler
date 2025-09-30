import sqlite3
from datetime import datetime, timedelta
import heapq

DB_PATH = "scheduler.db"
SLOT_INTERVAL_MINUTES = 15  # 15-minute slots

def hhmm_to_minutes(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m

def minutes_to_hhmm(m):
    h = m // 60
    mm = m % 60
    return f"{h:02d}:{mm:02d}"

def generate_slots(start_time, end_time, interval=SLOT_INTERVAL_MINUTES):
    start = hhmm_to_minutes(start_time)
    end = hhmm_to_minutes(end_time)
    slots = []
    cur = start
    while cur + interval <= end:
        slots.append(minutes_to_hhmm(cur))
        cur += interval
    return slots

def get_doctors_in_department(department, doctor_name=None):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    if doctor_name:
        cur.execute("SELECT id, name, duty_start, duty_end FROM doctors WHERE department=? AND name=?", (department, doctor_name))
    else:
        cur.execute("SELECT id, name, duty_start, duty_end FROM doctors WHERE department=?", (department,))
    docs = cur.fetchall()
    conn.close()
    return docs

def fetch_taken_slots_for_doctor(doc_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT time_slot, id FROM appointments WHERE doctor_id=? ORDER BY time_slot", (doc_id,))
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

def insert_appointment(patient_name, doctor_id, department, time_slot, emergency=0):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO appointments (patient_name, doctor_id, department, time_slot, emergency) VALUES (?, ?, ?, ?, ?)",
                (patient_name, doctor_id, department, time_slot, emergency))
    app_id = cur.lastrowid
    conn.commit()
    conn.close()
    return app_id

def update_appointment_slot(app_id, new_slot):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE appointments SET time_slot=? WHERE id=?", (new_slot, app_id))
    conn.commit()
    conn.close()

def get_appointments_for_doctor_sorted(doc_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, patient_name, time_slot, emergency FROM appointments WHERE doctor_id=? ORDER BY time_slot", (doc_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def cascade_push(doc_id, blocked_slot, duty_start, duty_end, logs):
    interval = SLOT_INTERVAL_MINUTES
    apps = get_appointments_for_doctor_sorted(doc_id)
    slot_map = {row[2]: (row[0], row[1], row[3]) for row in apps}
    affected = []

    cur = hhmm_to_minutes(blocked_slot)
    end = hhmm_to_minutes(duty_end)

    # Find first free slot
    next_free = None
    search = cur
    while search + interval <= end:
        search += interval
        cand = minutes_to_hhmm(search)
        if cand not in slot_map:
            next_free = cand
            break
    if not next_free:
        logs.append(f"No room to push in doctor's duty window {duty_start}-{duty_end}")
        return False, affected

    logs.append(f"Found free slot {next_free} for cascading pushes for doctor {doc_id}")

    # Build chain from blocked_slot -> slot before next_free
    chain = []
    t = hhmm_to_minutes(next_free)
    while t > cur:
        t -= interval
        chain.append(minutes_to_hhmm(t))

    # Shift appointments forward
    for s in reversed(chain):
        app = slot_map.get(s)
        if app:
            app_id, patient_name, em = app
            new_slot = minutes_to_hhmm(hhmm_to_minutes(s) + interval)
            logs.append(f"Shifting {patient_name} from {s} -> {new_slot}")
            update_appointment_slot(app_id, new_slot)
            affected.append({"patient": patient_name, "slot": new_slot, "doctor_id": doc_id, "emergency": bool(em)})
            slot_map[new_slot] = slot_map.pop(s)
    return True, affected

def assign_slot_with_logs(patient_name, department, doctor_name=None, emergency=False, emergency_time=None):
    logs = []
    affected_updates = []
    docs = get_doctors_in_department(department, doctor_name)
    if not docs:
        return None, logs, "No doctor available", affected_updates

    logs.append(f"Doctors found: {[d[1] for d in docs]}")

    if emergency:
        if not emergency_time:
            return None, logs, "Emergency time required", affected_updates
        try:
            _ = hhmm_to_minutes(emergency_time)
        except Exception:
            return None, logs, "Invalid time format", affected_updates

        em_minutes = hhmm_to_minutes(emergency_time)

        # 1️⃣ If any doctor has free slot at emergency time, assign directly
        candidate_direct = []
        for doc in docs:
            doc_id, doc_name, duty_start, duty_end = doc
            ds = hhmm_to_minutes(duty_start)
            de = hhmm_to_minutes(duty_end)
            taken = fetch_taken_slots_for_doctor(doc_id)
            if ds <= em_minutes and em_minutes + SLOT_INTERVAL_MINUTES <= de and emergency_time not in taken:
                candidate_direct.append(doc)
        if candidate_direct:
            # assign to first available doctor
            doc_id, doc_name, duty_start, duty_end = candidate_direct[0]
            app_id = insert_appointment(patient_name, doc_id, department, emergency_time, emergency=1)
            logs.append(f"Assigned emergency {patient_name} to {doc_name} at {emergency_time} (direct free slot)")
            affected_updates.append({"patient": patient_name, "slot": emergency_time, "doctor_id": doc_id, "emergency": True})
            return {"doctor": doc_name, "slot": emergency_time}, logs, None, affected_updates

        # 2️⃣ Else: try cascading push per doctor
        for doc in docs:
            doc_id, doc_name, duty_start, duty_end = doc
            ds = hhmm_to_minutes(duty_start)
            de = hhmm_to_minutes(duty_end)
            if ds <= em_minutes and em_minutes + SLOT_INTERVAL_MINUTES <= de:
                logs.append(f"Attempting emergency on {doc_name} within duty {duty_start}-{duty_end}")
                success, shifted = cascade_push(doc_id, emergency_time, duty_start, duty_end, logs)
                if success:
                    app_id = insert_appointment(patient_name, doc_id, department, emergency_time, emergency=1)
                    logs.append(f"Assigned emergency {patient_name} to {doc_name} at {emergency_time} after cascading")
                    affected_updates.extend(shifted)
                    affected_updates.append({"patient": patient_name, "slot": emergency_time, "doctor_id": doc_id, "emergency": True})
                    return {"doctor": doc_name, "slot": emergency_time}, logs, None, affected_updates
                else:
                    logs.append(f"Could not cascade on {doc_name}, trying next doctor")

    # Normal scheduling fallback
    open_heap = []
    now_min = hhmm_to_minutes(datetime.now().strftime("%H:%M"))
    for doc in docs:
        doc_id, doc_name, duty_start, duty_end = doc
        all_slots = generate_slots(duty_start, duty_end)
        taken = set(fetch_taken_slots_for_doctor(doc_id))
        free_slots = [s for s in all_slots if s not in taken]
        logs.append(f"{doc_name} duty {duty_start}-{duty_end}, free slots: {free_slots}")
        for slot in free_slots:
            cost = max(0, hhmm_to_minutes(slot) - now_min)
            heapq.heappush(open_heap, (cost, hhmm_to_minutes(slot), doc_id, doc_name, slot))

    if open_heap:
        _, _, doc_id, doc_name, slot = heapq.heappop(open_heap)
        app_id = insert_appointment(patient_name, doc_id, department, slot, emergency=1 if emergency else 0)
        affected_updates.append({"patient": patient_name, "slot": slot, "doctor_id": doc_id, "emergency": emergency})
        logs.append(f"Assigned {patient_name} to {doc_name} at {slot}")
        return {"doctor": doc_name, "slot": slot}, logs, None, affected_updates

    logs.append("No available slots across doctors")
    return None, logs, "No available slots", affected_updates
