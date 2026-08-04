import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { reportDownloadUrl } from "../api";
import { downloadTextFile } from "../utils";

export default function ReportPanel({ threadId, report }) {
  if (!report) return null;
  return (
    <section className="panel panel-enter">
      <h3>
        <span className="panel-icon panel-icon-report">📄</span> Final Report
      </h3>
      <div className="markdown-body">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{report}</ReactMarkdown>
      </div>
      <div className="download-actions">
        <button
          className="btn btn-secondary"
          onClick={() => downloadTextFile(`report-${threadId.slice(0, 8)}.md`, report)}
        >
          ⬇ Download (.md)
        </button>
        <a className="btn btn-secondary" href={reportDownloadUrl(threadId, "pdf")}>
          ⬇ Download (.pdf)
        </a>
      </div>
    </section>
  );
}
