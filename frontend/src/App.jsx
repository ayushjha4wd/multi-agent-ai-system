import { useEffect, useState } from "react";
import { startRun, approveRun, getHistory } from "./api";
import AgentPanel from "./components/AgentPanel";
import ApprovalPanel from "./components/ApprovalPanel";
import ReportPanel from "./components/ReportPanel";
import HistorySidebar from "./components/HistorySidebar";
import Stepper from "./components/Stepper";
import "./App.css";

function sessionToRun(session) {
  return {
    thread_id: session.thread_id || session.id,
    status: session.approval_status === "rejected" ? "rejected" : "completed",
    user_request: session.user_request,
    plan: session.plan,
    research_notes: session.research_notes,
    code: session.code,
    approval_status: session.approval_status,
    review: session.review,
    code_execution_log: "",
    report: session.report,
  };
}

function getInitialTheme() {
  try {
    const saved = localStorage.getItem("theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // localStorage unavailable (e.g. private browsing) -- fall through
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

export default function App() {
  const [task, setTask] = useState("");
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(false);
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [viewingHistoryId, setViewingHistoryId] = useState(null);
  const [theme, setTheme] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("theme", theme);
    } catch {
      // ignore -- theme just won't persist across reloads
    }
  }, [theme]);

  const refreshHistory = () => {
    setHistoryLoading(true);
    getHistory(10)
      .then(setHistory)
      .catch(() => {})
      .finally(() => setHistoryLoading(false));
  };

  useEffect(refreshHistory, []);

  const handleRun = async (e) => {
    e.preventDefault();
    if (!task.trim() || loading) return;
    setError("");
    setRun(null);
    setViewingHistoryId(null);
    setLoading(true);
    try {
      const result = await startRun(task);
      setRun(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDecision = async (approved, feedback) => {
    if (!run) return;
    setApproving(true);
    setError("");
    try {
      const result = await approveRun(run.thread_id, approved, feedback);
      setRun(result);
      refreshHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setApproving(false);
    }
  };

  const handleSelectHistory = (session) => {
    setError("");
    setViewingHistoryId(session.id);
    setRun(sessionToRun(session));
  };

  const handleNewRun = () => {
    setRun(null);
    setViewingHistoryId(null);
    setError("");
    setTask("");
  };

  const isHistorical = viewingHistoryId !== null;

  return (
    <div className="app-shell">
      <HistorySidebar
        sessions={history}
        loading={historyLoading}
        activeId={viewingHistoryId}
        onSelect={handleSelectHistory}
        onNewRun={handleNewRun}
      />

      <main className="main">
        <header className="hero">
          <button
            className="theme-toggle"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            aria-label="Toggle color theme"
            title="Toggle light / dark theme"
          >
            {theme === "dark" ? "☀" : "🌙"}
          </button>
          <h1>
            Multi-Agent <span className="gradient-text">AI Assistant</span>
          </h1>
          <p className="subtitle">
            Planner → Research → Coding → Human Approval → Reviewer → Report,
            orchestrated with LangGraph and an open-source Hugging Face model.
          </p>
          <div className="stack-pills">
            <span className="stack-pill">⚙ LangGraph</span>
            <span className="stack-pill">🤗 Hugging Face</span>
            <span className="stack-pill">⚡ FastAPI</span>
            <span className="stack-pill">⚛ React</span>
          </div>
        </header>

        {!isHistorical && (
          <form className="task-form" onSubmit={handleRun}>
            <textarea
              placeholder="Describe your task, e.g. Build a spam email detector"
              value={task}
              onChange={(e) => setTask(e.target.value)}
              rows={3}
              disabled={loading}
            />
            <button className="btn btn-primary" type="submit" disabled={loading}>
              {loading && <span className="spinner" />}
              {loading ? "Running Planner → Research → Coding…" : "Run"}
            </button>
          </form>
        )}

        {isHistorical && (
          <div className="historical-banner">
            <span>📜 Viewing a past run</span>
            <button className="btn btn-secondary btn-sm" onClick={handleNewRun}>
              Start a new run
            </button>
          </div>
        )}

        {error && <div className="error-banner">⚠ {error}</div>}

        {loading && (
          <div className="loading-state">
            <span className="spinner spinner-lg" />
            <p>Agents are working — this can take up to a minute…</p>
          </div>
        )}

        {run && (
          <div className="results">
            <Stepper run={run} />

            <div className="results-grid">
              <div>
                <AgentPanel icon="📋" title="Planner" agent="plan">
                  <pre>{run.plan}</pre>
                </AgentPanel>
                <AgentPanel icon="🔎" title="Research Agent" agent="research">
                  <pre>{run.research_notes}</pre>
                </AgentPanel>
              </div>
              <div>
                <AgentPanel icon="💻" title="Coding Agent" agent="code">
                  <pre>{run.code}</pre>
                </AgentPanel>
              </div>
            </div>

            {!isHistorical && run.status === "awaiting_approval" && (
              <ApprovalPanel onDecision={handleDecision} busy={approving} />
            )}

            {run.status === "rejected" && (
              <div className="rejected-banner">✕ Run stopped: the plan/code was rejected.</div>
            )}

            {run.review && (
              <AgentPanel icon="🧐" title="Reviewer Agent" agent="review">
                <pre>{run.review}</pre>
                {run.code_execution_log && (
                  <details>
                    <summary>Code execution log</summary>
                    <pre>{run.code_execution_log}</pre>
                  </details>
                )}
              </AgentPanel>
            )}

            <ReportPanel threadId={run.thread_id} report={run.report} />
          </div>
        )}
      </main>
    </div>
  );
}
