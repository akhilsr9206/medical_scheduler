// src/main.jsx
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import App from "./App";
import VisualizationPage from "./VisualizationPage"; // Graph visualization page
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<App />} />
      <Route path="/visualization" element={<VisualizationPage />} />
    </Routes>
  </BrowserRouter>
);
