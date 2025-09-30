// src/App.jsx
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import PatientForm from "./components/PatientForm";
import GraphView from "./components/GraphView";
import Logs from "./components/Logs";

export default function App() {
  const [graphData, setGraphData] = useState({});
  const [logs, setLogs] = useState([]);
  const navigate = useNavigate();

  useEffect(() => {
    // Initial fetch of the current scheduling structure
    fetch("http://localhost:8000/graph")
      .then((r) => r.json())
      .then((data) => setGraphData(data))
      .catch((err) => console.error("Fetch failed:", err));

    // Live updates via WebSocket
    const ws = new WebSocket("ws://localhost:8000/ws");
    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "log") {
          setLogs((prev) => [...prev.slice(-199), msg.message]);
        } else if (msg.type === "update") {
          setGraphData((prev) => {
            const next = JSON.parse(JSON.stringify(prev || {}));
            if (!next[msg.department]) next[msg.department] = {};
            if (!next[msg.department][msg.doctor]) {
              next[msg.department][msg.doctor] = {
                duty_start: msg.duty_start || "00:00",
                duty_end: msg.duty_end || "00:00",
                slots: {},
              };
            }
            next[msg.department][msg.doctor].slots[msg.slot] = {
              patient: msg.patient,
              emergency: msg.emergency,
            };
            return next;
          });
        } else if (msg.type === "error") {
          setLogs((prev) => [...prev, `ERROR: ${msg.message}`]);
        }
      } catch (e) {
        console.error("WS parse error", e);
      }
    };
    ws.onerror = (e) => console.error("WS error", e);
    ws.onclose = () => console.log("ws closed");
    return () => ws.close();
  }, []);

  return (
    <div className="container">
      <h1>Medical Appointment Scheduler</h1>
      <PatientForm />
      {/* GraphView gives a live structured overview */}
      <GraphView graphData={graphData} />

      <h2>Scheduling Logs</h2>
      <Logs logs={logs} />

      {/* Navigate to detailed visualization */}
      <button
        onClick={() => navigate("/visualization")}
        style={{
          marginTop: "20px",
          padding: "10px 20px",
          fontSize: "16px",
          borderRadius: "8px",
          background: "#007bff",
          color: "white",
          border: "none",
          cursor: "pointer",
        }}
      >
        Show Visualization
      </button>
    </div>
  );
}
