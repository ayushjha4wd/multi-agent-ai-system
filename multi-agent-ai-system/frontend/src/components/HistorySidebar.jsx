import { formatRelativeTime } from "../utils";

const STATUS_ICON = { approved: "✓", rejected: "✕", pending: "…" };

export default function HistorySidebar({ sessions, loading, activeId, onSelect, onNewRun }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <span className="brand">
          <span className="brand-mark">✦</span> Agent Team
        </span>
      </div>

      <button className="btn btn-primary btn-block" onClick={onNewRun}>
        + New run
      </button>

      <h2>Run history</h2>
      {loading && <p className="muted">Loading…</p>}
      {!loading && sessions.length === 0 && (
        <p className="muted empty-history">
          No runs yet.
          <br />
          Completed runs will show up here.
        </p>
      )}
      <ul className="history-list">
        {sessions.map((s) => (
          <li key={s.id}>
            <button
              className={`history-item ${activeId === s.id ? "history-item-active" : ""}`}
              onClick={() => onSelect(s)}
            >
              <div className="history-request">{s.user_request || "(untitled)"}</div>
              <div className="history-meta">
                <span className={`history-status status-${s.approval_status}`}>
                  {STATUS_ICON[s.approval_status] || "•"} {s.approval_status}
                </span>
                <span className="history-time">{formatRelativeTime(s.created_at)}</span>
              </div>
            </button>
          </li>
        ))}
      </ul>

      <div className="sidebar-footer">
        Built with LangGraph · Hugging Face · FastAPI · React
      </div>
    </aside>
  );
}
