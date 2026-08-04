export default function AgentPanel({ icon, title, tone = "default", agent, children }) {
  if (!children) return null;
  return (
    <section className={`panel panel-${tone} panel-enter`}>
      <h3>
        <span className={`panel-icon${agent ? ` panel-icon-${agent}` : ""}`}>{icon}</span>{" "}
        {title}
      </h3>
      <div className="panel-body">{children}</div>
    </section>
  );
}
