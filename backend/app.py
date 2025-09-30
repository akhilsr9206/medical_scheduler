from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
from scheduler import assign_slot_with_logs, DB_PATH

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

connections = []

@app.get("/departments")
def get_departments():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT department FROM doctors")
    depts = [r[0] for r in cur.fetchall()]
    conn.close()
    return {"departments": depts}

@app.get("/doctors")
def get_doctors(department: str = None):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    if department:
        cur.execute("SELECT name FROM doctors WHERE department=?", (department,))
    else:
        cur.execute("SELECT name FROM doctors")
    docs = [r[0] for r in cur.fetchall()]
    conn.close()
    return {"doctors": docs}

@app.get("/graph")
def get_graph():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, name, department, duty_start, duty_end FROM doctors ORDER BY department, name")
    docs = cur.fetchall()
    graph = {}
    for doc_id, name, dept, ds, de in docs:
        cur.execute("SELECT time_slot, patient_name, emergency FROM appointments WHERE doctor_id=? ORDER BY time_slot", (doc_id,))
        rows = cur.fetchall()
        slots = {}
        for slot, patient, em in rows:
            slots[slot] = {"patient": patient, "emergency": bool(em)}
        graph.setdefault(dept, {})[name] = {"duty_start": ds, "duty_end": de, "slots": slots}
    conn.close()
    return graph

@app.post("/api/request-appointment")
async def request_appointment(payload: dict):
    patient_name = payload.get("name")
    department = payload.get("department")
    doctor = payload.get("doctor")
    emergency = bool(payload.get("emergency", False))
    emergency_time = payload.get("emergency_time")

    result, logs, error, affected_updates = assign_slot_with_logs(patient_name, department, doctor, emergency, emergency_time)

    # broadcast logs + all affected updates
    for ws in connections:
        try:
            for log in logs:
                await ws.send_json({"type": "log", "message": log})
            for upd in affected_updates:
                # fetch doctor name
                conn = sqlite3.connect(DB_PATH)
                cur = conn.cursor()
                cur.execute("SELECT name, department FROM doctors WHERE id=?", (upd["doctor_id"],))
                row = cur.fetchone()
                conn.close()
                if row:
                    doc_name, dept = row
                    await ws.send_json({
                        "type": "update",
                        "patient": upd["patient"],
                        "doctor": doc_name,
                        "slot": upd["slot"],
                        "department": dept,
                        "emergency": upd["emergency"]
                    })
            if error:
                await ws.send_json({"type": "error", "message": error})
        except Exception:
            pass

    if error:
        return {"error": error}
    return {"slot": result["slot"], "doctor": result["doctor"]}

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    connections.append(ws)
    try:
        while True:
            await ws.receive_text()
    except Exception:
        try:
            connections.remove(ws)
        except ValueError:
            pass
