import { useState } from "react";

export default function ApprovalPanel({ onDecision, busy }) {
  const [feedback, setFeedback] = useState("");

  return (
    <section className="panel panel-approval panel-enter">
      <h3>
        <span className="panel-icon panel-icon-approval">🙋</span> Human Approval Required
      </h3>
      <p className="panel-hint">
        Review the plan and generated code above before the Reviewer and
        Report agents run.
      </p>
      <textarea
        placeholder="Feedback (optional)"
        value={feedback}
        onChange={(e) => setFeedback(e.target.value)}
        rows={3}
      />
      <div className="approval-actions">
        <button
          className="btn btn-primary"
          disabled={busy}
          onClick={() => onDecision(true, feedback)}
        >
          {busy ? <span className="spinner" /> : "✅"} Approve &amp; Continue
        </button>
        <button
          className="btn btn-ghost-danger"
          disabled={busy}
          onClick={() => onDecision(false, feedback)}
        >
          ❌ Reject
        </button>
      </div>
    </section>
  );
}
