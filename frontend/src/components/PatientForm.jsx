import React, { useEffect, useState } from "react";

export default function PatientForm() {
  const [name, setName] = useState("");
  const [department, setDepartment] = useState("");
  const [doctor, setDoctor] = useState("");
  const [emergency, setEmergency] = useState(false);
  const [emergencyTime, setEmergencyTime] = useState("");
  const [departments, setDepartments] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    fetch("http://localhost:8000/departments")
      .then((r) => r.json())
      .then((d) => setDepartments(d.departments || []))
      .catch(() => setDepartments([]));
  }, []);

  useEffect(() => {
    if (!department) {
      setDoctors([]);
      return;
    }
    fetch(`http://localhost:8000/doctors?department=${department}`)
      .then((r) => r.json())
      .then((d) => setDoctors(d.doctors || []))
      .catch(() => setDoctors([]));
  }, [department]);

  const submit = async (e) => {
    e.preventDefault();
    if (!name || !department) {
      setMessage("Name and department required");
      return;
    }
    if (emergency && !emergencyTime) {
      setMessage("Provide emergency time (HH:MM)");
      return;
    }
    setMessage("Booking...");
    try {
      const res = await fetch("http://localhost:8000/api/request-appointment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          department,
          doctor,
          emergency,
          emergency_time: emergency ? emergencyTime : undefined
        })
      });
      const data = await res.json();
      if (data.error) setMessage(`Error: ${data.error}`);
      else setMessage(`Booked with ${data.doctor} at ${data.slot}`);
    } catch (e) {
      setMessage("Network error");
    }
    setName("");
    setDoctor("");
    setDepartment("");
    setEmergency(false);
    setEmergencyTime("");
  };

  return (
    <form className="patient-form" onSubmit={submit}>
      <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Patient Name" required />
      <select value={department} onChange={(e) => setDepartment(e.target.value)} required>
        <option value="">Select Department</option>
        {departments.map((d) => <option key={d} value={d}>{d}</option>)}
      </select>
      <select value={doctor} onChange={(e) => setDoctor(e.target.value)}>
        <option value="">Any Doctor</option>
        {doctors.map((d) => <option key={d} value={d}>{d}</option>)}
      </select>

      <label>
        <input type="checkbox" checked={emergency} onChange={(e) => setEmergency(e.target.checked)} />
        Emergency
      </label>

      {emergency && (
        <input
          type="time"
          value={emergencyTime}
          onChange={(e) => setEmergencyTime(e.target.value)}
          step="60"
          required
        />
      )}

      <button type="submit">Book Appointment</button>
      <div className="form-message">{message}</div>
    </form>
  );
}
