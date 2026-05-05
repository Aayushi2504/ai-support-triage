import { useState } from "react";
import { submitTicket } from "../api/tickets";

const CATEGORY_COLORS = {
  billing: "bg-amber-100 text-amber-800",
  shipping: "bg-blue-100 text-blue-800",
  product_defect: "bg-red-100 text-red-800",
  account_issue: "bg-purple-100 text-purple-800",
  general_inquiry: "bg-slate-100 text-slate-800",
  escalation: "bg-rose-100 text-rose-800",
};

function Badge({ label, className = "" }) {
  return (
    <span className={`inline-block px-2 py-1 rounded-full text-xs font-semibold ${className}`}>
      {label}
    </span>
  );
}

export default function TicketSubmit() {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!message.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const ticket = await submitTicket(message.trim());
      setResult(ticket);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Submit Support Ticket</h2>
        <p className="text-sm text-gray-500">Describe the issue and we'll take it from there.</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 space-y-4">
        <textarea
          className="w-full h-40 p-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 resize-y"
          placeholder="Describe your issue..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || !message.trim()}
          className="px-5 py-2.5 bg-brand-600 text-white rounded-lg font-medium hover:bg-brand-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? "Running pipeline…" : "Submit Ticket"}
        </button>
      </form>

      {loading && (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
          <div className="inline-block w-8 h-8 border-4 border-brand-500 border-t-transparent rounded-full animate-spin" />
          <p className="mt-4 text-slate-600">Classifying, extracting entities, routing, retrieving context…</p>
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-800 rounded-lg p-4">{error}</div>
      )}

      {result && (
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-lg font-semibold">Ticket #{result.id}</h3>
            <Badge
              label={result.category}
              className={CATEGORY_COLORS[result.category] || "bg-slate-100"}
            />
            <Badge label={result.priority} className="bg-slate-100 text-slate-700" />
            <Badge label={result.assigned_workflow} className="bg-brand-100 text-brand-800" />
          </div>

          {result.entities && (
            <div>
              <h4 className="text-sm font-semibold text-slate-500 uppercase mb-2">Extracted Entities</h4>
              <dl className="grid grid-cols-2 gap-2 text-sm">
                {Object.entries(result.entities).map(([key, val]) => (
                  <div key={key} className="bg-slate-50 rounded p-2">
                    <dt className="text-slate-500">{key.replace(/_/g, " ")}</dt>
                    <dd className="font-medium">{val ?? "—"}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          <div>
            <h4 className="text-sm font-semibold text-slate-500 uppercase mb-1">Summary</h4>
            <p className="text-slate-800">{result.summary}</p>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-slate-500 uppercase mb-1">Suggested Reply</h4>
            <p className="text-slate-800 bg-green-50 border border-green-100 rounded-lg p-4">{result.suggested_reply}</p>
          </div>

          {result.pipeline_latencies && (
            <div>
              <h4 className="text-sm font-semibold text-slate-500 uppercase mb-2">Pipeline Latency (ms)</h4>
              <div className="flex flex-wrap gap-2">
                {Object.entries(result.pipeline_latencies).map(([stage, ms]) => (
                  <span key={stage} className="text-xs bg-slate-100 px-2 py-1 rounded">
                    {stage}: {ms}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
