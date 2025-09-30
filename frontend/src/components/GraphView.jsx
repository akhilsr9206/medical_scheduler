import React from "react";

export default function GraphView({ graphData }) {
  // graphData: { dept: { doctorName: { duty_start, duty_end, slots: { "09:00": {patient, emergency}, ... } } } }
  return (
    <div className="graph-container">
      {Object.entries(graphData).map(([dept, doctors]) => (
        <div key={dept} className="department-column">
          <h3>{dept}</h3>
          <div className="doctor-row">
            {Object.entries(doctors).map(([docName, info]) => {
              // sort slots ascending by time
              const entries = Object.entries(info.slots || {}).sort(
                (a, b) => {
                  const [ta] = a; const [tb] = b;
                  return ta.localeCompare(tb);
                }
              );
              return (
                <div className="doctor-card" key={docName}>
                  <h4>{docName} <span className="duty-time">({info.duty_start}-{info.duty_end})</span></h4>
                  <div className="slots">
                    {entries.map(([slot, sInfo]) => (
                      <div key={slot} className={`slot ${sInfo.emergency ? "emergency" : "occupied"}`}>
                        <strong>{slot}</strong>: {sInfo.patient} {sInfo.emergency ? "⚠️" : ""}
                      </div>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
