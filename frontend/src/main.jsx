import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import Plot from "react-plotly.js";
import "./styles.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

function Result({ result }) {
  if (result.type === "eda") return <Eda report={result.data} />;
  const rows = Array.isArray(result.data) ? result.data : [];
  const columns = rows.length ? Object.keys(rows[0]) : [];
  const chart = result.chart;
  return <>
    <p className="answer">{result.answer}</p>
    {rows.length > 0 && <div className="table-wrap"><table><thead><tr>{columns.map(column => <th key={column}>{column}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={index}>{columns.map(column => <td key={column}>{String(row[column] ?? "")}</td>)}</tr>)}</tbody></table></div>}
    {chart && <div className="chart"><Plot data={chart.data} layout={{ ...chart.layout, autosize: true }} config={{ responsive: true, displaylogo: false }} useResizeHandler style={{ width: "100%" }} /></div>}
    <p className="explanation">{result.explanation}</p>
  </>;
}

function Eda({ report }) {
  const overview = report.overview;
  return <div className="eda"><p className="answer">Dataset analysis is ready.</p><div className="metrics"><span>{overview.rows.toLocaleString()} rows</span><span>{overview.columns} columns</span><span>{overview.duplicate_rows} duplicates</span></div>
    <h4>Insights</h4><ul>{report.insights.map((insight, index) => <li key={index}>{insight}</li>)}</ul>
    <h4>Missing values</h4><MiniTable rows={report.missing_values} />
    <h4>Numerical statistics</h4><MiniTable rows={report.numerical_statistics} />
  </div>;
}

function MiniTable({ rows }) {
  if (!rows?.length) return <p className="muted">None found.</p>;
  const columns = Object.keys(rows[0]);
  return <div className="table-wrap"><table><thead><tr>{columns.map(column => <th key={column}>{column}</th>)}</tr></thead><tbody>{rows.slice(0, 25).map((row, index) => <tr key={index}>{columns.map(column => <td key={column}>{String(row[column] ?? "")}</td>)}</tr>)}</tbody></table></div>;
}

function App() {
  const [dataset, setDataset] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const upload = async event => {
    const file = event.target.files?.[0]; if (!file) return;
    setBusy(true); setError("");
    try { const form = new FormData(); form.append("file", file); const response = await fetch(`${API}/upload`, { method: "POST", body: form }); const body = await response.json(); if (!response.ok) throw new Error(body.error); setDataset(body); setMessages([]); }
    catch (cause) { setError(cause.message || "Upload failed."); } finally { setBusy(false); }
  };
  const changeSheet = async event => {
    const sheet_name = event.target.value; setBusy(true); setError("");
    try { const response = await fetch(`${API}/dataset/${dataset.dataset_id}/sheet`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sheet_name }) }); const body = await response.json(); if (!response.ok) throw new Error(body.error); setDataset({ ...dataset, profile: body.profile }); setMessages([]); }
    catch (cause) { setError(cause.message); } finally { setBusy(false); }
  };
  const ask = async suppliedQuestion => {
    const text = (suppliedQuestion || question).trim(); if (!text || !dataset || busy) return;
    setQuestion(""); setBusy(true); setError(""); setMessages(current => [...current, { role: "user", text }]);
    try { const response = await fetch(`${API}/query`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ dataset_id: dataset.dataset_id, question: text }) }); const body = await response.json(); if (!response.ok) throw new Error(body.error); setMessages(current => [...current, { role: "assistant", result: body }]); }
    catch (cause) { setError(cause.message || "Query failed."); } finally { setBusy(false); }
  };
  const examples = dataset ? ["How many rows are there?", ...dataset.profile.numeric_columns.slice(0, 1).map(column => `What is the average ${column}?`), ...dataset.profile.categorical_columns.slice(0, 1).map(column => `How many records are in each ${column}?`), "Analyze this dataset"] : [];
  return <main><header><div><p className="eyebrow">SAFE PANDAS ANALYSIS</p><h1>Data Chat Assistant</h1><p>Upload an Excel workbook, then ask plain-English questions about the active sheet.</p></div><label className="upload">{busy ? "Working…" : "Upload Excel"}<input type="file" accept=".xlsx,.xls" onChange={upload} disabled={busy} /></label></header>
    {error && <div className="error">{error}</div>}
    {dataset && <section className="dataset"><div><strong>{dataset.profile.dataset_name}</strong><span>{dataset.profile.rows.toLocaleString()} rows · {dataset.profile.columns} columns · {dataset.profile.duplicate_rows} duplicate rows</span></div><label>Sheet <select value={dataset.profile.active_sheet} onChange={changeSheet} disabled={busy}>{dataset.profile.sheets.map(sheet => <option key={sheet}>{sheet}</option>)}</select></label></section>}
    <section className="chat">{!dataset && <div className="empty"><h2>Start with a workbook</h2><p>Excel files only for now: `.xlsx` or `.xls`.</p></div>}{messages.map((message, index) => <article className={`message ${message.role}`} key={index}>{message.role === "user" ? <p>{message.text}</p> : <Result result={message.result} />}</article>)}{busy && dataset && <article className="message assistant"><p className="muted">Working with your dataframe…</p></article>}</section>
    {dataset && <><div className="suggestions">{examples.map(example => <button key={example} onClick={() => ask(example)} disabled={busy}>{example}</button>)}</div><form className="composer" onSubmit={event => { event.preventDefault(); ask(); }}><input value={question} onChange={event => setQuestion(event.target.value)} placeholder="Ask a question about this dataset…" disabled={busy} /><button disabled={busy || !question.trim()}>Send</button></form></>}
  </main>;
}

createRoot(document.getElementById("root")).render(<App />);

