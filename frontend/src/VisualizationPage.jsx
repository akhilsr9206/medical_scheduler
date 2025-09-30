import React, { useEffect, useState, useCallback } from "react";
import ReactFlow, { MiniMap, Controls, Background } from "reactflow";
import { useNavigate } from "react-router-dom";
import "reactflow/dist/style.css";

const nodeWidth = 160;
const nodeHeight = 60;
const xGap = 220; // horizontal spacing between doctors
const yGap = 100; // vertical spacing between levels

// Department edge colors
const deptColors = [
  "#FF5733",
  "#33FF57",
  "#3357FF",
  "#FF33A8",
  "#FF8F33",
  "#8F33FF",
  "#33FFF0",
];

function createNode(id, label, x, y, color = "#89CFF0") {
  return {
    id,
    data: { label },
    position: { x, y },
    style: {
      width: nodeWidth,
      height: nodeHeight,
      backgroundColor: color,
      borderRadius: "10px",
      border: "2px solid #555",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      textAlign: "center",
      padding: "5px",
      fontSize: "0.85rem",
    },
  };
}

export default function VisualizationPage() {
  const navigate = useNavigate();
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);

  const buildTree = useCallback((graphData) => {
    const nodes = [];
    const edges = [];

    // Root node: Hospital
    const rootId = "hospital";
    nodes.push(createNode(rootId, "🏥 Hospital", 1000, 20, "#FFD700"));

    const deptNames = Object.keys(graphData);
    let deptX = 400; // starting x for first department
    const deptY = 120;
    const deptSpacing = 100; // minimum gap between departments

    deptNames.forEach((deptName, deptIndex) => {
      const doctors = Object.entries(graphData[deptName] || {});
      const numDocs = doctors.length;
      const deptWidth = Math.max(numDocs * xGap, 300); // enough width for all doctors

      // Department node
      const deptId = `dept-${deptName}`;
      const deptCenterX = deptX + deptWidth / 2;
      nodes.push(createNode(deptId, deptName, deptCenterX, deptY, "#89CFF0"));

      // Hospital → Department edge
      edges.push({
        id: `e-${rootId}-${deptId}`,
        source: rootId,
        target: deptId,
        type: "smoothstep",
        arrowHeadType: "arrowclosed",
        style: {
          stroke: deptColors[deptIndex % deptColors.length],
          strokeWidth: 3,
        },
      });

      // Doctors
      const docY = deptY + 120;
      const docXStart = deptX + nodeWidth / 2;
      doctors.forEach(([docName, info], docIndex) => {
        const docId = `doc-${deptName}-${docName}`;
        const docX = docXStart + docIndex * xGap;

        nodes.push(
          createNode(
            docId,
            <>
              <div>{docName}</div>
              <small>
                {info.duty_start} - {info.duty_end}
              </small>
            </>,
            docX,
            docY,
            "#90ee90"
          )
        );

        // Department → Doctor edge
        edges.push({
          id: `e-${deptId}-${docId}`,
          source: deptId,
          target: docId,
          type: "smoothstep",
          arrowHeadType: "arrowclosed",
          style: {
            stroke: deptColors[deptIndex % deptColors.length],
            strokeWidth: 2,
          },
        });

        // Patients
        const patients = Object.entries(info.slots || {});
        patients.forEach(([slot, sInfo], patIndex) => {
          const patId = `pat-${deptName}-${docName}-${slot}`;
          const patX = docX;
          const patY = docY + 80 + patIndex * 80;

          nodes.push(
            createNode(
              patId,
              <>
                <div>{sInfo.patient}</div>
                <small>
                  {slot} {sInfo.emergency ? "⚠️" : ""}
                </small>
              </>,
              patX,
              patY,
              sInfo.emergency ? "#ff4d4d" : "#ffd700"
            )
          );

          // Doctor → Patient edge
          edges.push({
            id: `e-${docId}-${patId}`,
            source: docId,
            target: patId,
            type: "smoothstep",
            arrowHeadType: "arrowclosed",
            animated: sInfo.emergency,
            style: {
              stroke: sInfo.emergency ? "#cc0000" : "#555",
              strokeWidth: 2,
            },
          });
        });
      });

      // Update deptX for next department
      deptX += deptWidth + deptSpacing;
    });

    return { nodes, edges };
  }, []);

  useEffect(() => {
    fetch("http://localhost:8000/graph")
      .then((res) => res.json())
      .then((data) => {
        const { nodes, edges } = buildTree(data);
        setNodes(nodes);
        setEdges(edges);
      })
      .catch((err) => console.error("Failed to fetch graph:", err));
  }, [buildTree]);

  return (
    <div style={{ width: "100vw", height: "100vh" }}>
      <button
        onClick={() => navigate("/")}
        style={{ position: "absolute", zIndex: 10, margin: 15 }}
      >
        ← Back
      </button>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <MiniMap />
        <Controls />
        <Background />
      </ReactFlow>
    </div>
  );
}
