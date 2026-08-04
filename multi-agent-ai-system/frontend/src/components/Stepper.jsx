const STEPS = [
  { key: "plan", label: "Planner", icon: "📋", agent: "plan" },
  { key: "research_notes", label: "Research", icon: "🔎", agent: "research" },
  { key: "code", label: "Coding", icon: "💻", agent: "code" },
  { key: "approval", label: "Approval", icon: "🙋", agent: "approval" },
  { key: "review", label: "Review", icon: "🧐", agent: "review" },
  { key: "report", label: "Report", icon: "📄", agent: "report" },
];

export default function Stepper({ run }) {
  if (!run) return null;

  const approvalDone = run.approval_status === "approved";
  const approvalRejected = run.status === "rejected";
  const approvalActive = run.status === "awaiting_approval";

  const stateFor = (key) => {
    if (key === "approval") {
      if (approvalRejected) return "rejected";
      if (approvalActive) return "active";
      if (approvalDone) return "done";
      return "pending";
    }
    const done = Boolean(run[key]);
    if (done) return "done";
    // Active = the first not-yet-done step, unless we're blocked on approval
    return "pending";
  };

  // Compute a single "active" step: the first pending one, but only advance
  // past "approval" once it's actually been approved.
  let activeKey = null;
  for (const step of STEPS) {
    const s = stateFor(step.key);
    if (s === "pending") {
      activeKey = step.key;
      break;
    }
    if (s === "active" || s === "rejected") {
      activeKey = step.key;
      break;
    }
  }

  return (
    <ol className="stepper">
      {STEPS.map((step) => {
        let state = stateFor(step.key);
        if (state === "pending" && step.key === activeKey) state = "active";
        return (
          <li
            key={step.key}
            className={`stepper-item stepper-${state} stepper-agent-${step.agent}`}
          >
            <span className="stepper-dot">
              {state === "done" ? "✓" : state === "rejected" ? "✕" : step.icon}
            </span>
            <span className="stepper-label">{step.label}</span>
          </li>
        );
      })}
    </ol>
  );
}
