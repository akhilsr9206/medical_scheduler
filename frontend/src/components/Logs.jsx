import React, { useEffect, useRef } from "react";

export default function Logs({ logs }) {
  const endRef = useRef(null);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);
  return (
    <div className="logs">
      <div className="log-messages">
        {logs.map((l, i) => <div key={i} className="log">{l}</div>)}
        <div ref={endRef} />
      </div>
    </div>
  );
}
