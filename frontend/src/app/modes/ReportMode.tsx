/** Report mode — view and export the latest server-generated report. */

import { useDataset } from "../App";

export function ReportMode() {
  const { dataset, report } = useDataset();

  if (!dataset) {
    return <div style={S.center}><p style={{ color: "#888" }}>No dataset loaded. Import data first, then run analyses in the <strong>Analysis</strong> tab.</p></div>;
  }

  const openHtml = () => {
    if (!report) return;
    const blob = new Blob([report.html], { type: "text/html" });
    window.open(URL.createObjectURL(blob), "_blank");
  };

  const downloadMarkdown = () => {
    if (!report) return;
    const blob = new Blob([report.markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${dataset.name}-report.md`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={S.container}>
      <h2 style={{ margin: "0 0 8px" }}>Report</h2>
      <p style={{ color: "#888", fontSize: 13, margin: "0 0 24px" }}>
        Dataset: <strong>{dataset.name}</strong> ({dataset.nRows} rows x {dataset.nColumns} columns)
      </p>

      {!report ? (
        <div style={S.card}>
          <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>No report yet</h3>
          <ol style={{ margin: 0, paddingLeft: 18, lineHeight: 1.8, fontSize: 13, color: "#555" }}>
            <li>Go to the <strong>Analysis</strong> tab</li>
            <li>Pick a recommendation to run an analysis</li>
            <li>Click <strong>Report</strong> next to the results</li>
            <li>The server builds the report from the re-executed analysis and safety notes</li>
          </ol>
        </div>
      ) : (
        <>
          <div style={S.toolbar}>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600, fontSize: 15 }}>{report.title}</div>
              <div style={{ fontSize: 12, color: "#888" }}>
                {report.section_count} section{report.section_count === 1 ? "" : "s"} · {report.format.toUpperCase()}
              </div>
            </div>
            <button style={S.btn} onClick={downloadMarkdown}>Download Markdown</button>
            <button style={S.btnPrimary} onClick={openHtml}>Open HTML</button>
          </div>
          <pre style={S.preview}>{report.markdown}</pre>
        </>
      )}
    </div>
  );
}

const S: Record<string, React.CSSProperties> = {
  container: { padding: 24, maxWidth: 900 },
  center: { display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#888" },
  card: { padding: 16, border: "1px solid #e0e0e0", borderRadius: 8, background: "#f8f9fa" },
  toolbar: { display: "flex", gap: 8, alignItems: "center", marginBottom: 12 },
  btn: { padding: "6px 12px", background: "#fff", color: "#333", border: "1px solid #ccc", borderRadius: 6, fontSize: 12, cursor: "pointer" },
  btnPrimary: { padding: "6px 12px", background: "#1a73e8", color: "#fff", border: "none", borderRadius: 6, fontSize: 12, cursor: "pointer" },
  preview: { padding: 16, border: "1px solid #e0e0e0", borderRadius: 8, background: "#fafafa", fontSize: 12, lineHeight: 1.6, whiteSpace: "pre-wrap", overflowX: "auto" },
};
