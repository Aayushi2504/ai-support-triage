import { useEffect, useState } from "react";
import { getExperiments, getExperimentsSummary } from "../api/analytics";

export default function ExperimentPanel() {
  const [summary, setSummary] = useState([]);
  const [experiments, setExperiments] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getExperimentsSummary(), getExperiments()])
      .then(([s, e]) => {
        setSummary(s);
        setExperiments(e);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-slate-500">Loading experiments…</p>;

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold">Prompt Strategy Experiments</h2>
        <p className="text-slate-600 mt-1">
          Compare zero-shot vs few-shot classification strategies. Benchmark results run automatically in dev mode on startup.
        </p>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <h3 className="px-4 py-3 bg-slate-50 font-semibold text-sm border-b">Strategy Comparison</h3>
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-500 bg-slate-50">
            <tr>
              <th className="px-4 py-3 text-left">Strategy</th>
              <th className="px-4 py-3 text-left">Accuracy %</th>
              <th className="px-4 py-3 text-left">Avg Latency (ms)</th>
              <th className="px-4 py-3 text-left">Samples</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {summary.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-slate-500">
                  No experiment data yet. Submit tickets or run the backend in dev mode.
                </td>
              </tr>
            ) : (
              summary.map((row) => (
                <tr key={row.strategy_name} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium">{row.strategy_name}</td>
                  <td className="px-4 py-3">
                    {row.accuracy_pct != null ? `${row.accuracy_pct}%` : "—"}
                  </td>
                  <td className="px-4 py-3">{row.avg_latency_ms ?? "—"}</td>
                  <td className="px-4 py-3">{row.sample_count}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <h3 className="px-4 py-3 bg-slate-50 font-semibold text-sm border-b">Recent Experiment Runs</h3>
        <div className="overflow-x-auto max-h-96 overflow-y-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-500 bg-slate-50 sticky top-0">
              <tr>
                <th className="px-4 py-3 text-left">ID</th>
                <th className="px-4 py-3 text-left">Strategy</th>
                <th className="px-4 py-3 text-left">Accuracy</th>
                <th className="px-4 py-3 text-left">Latency (ms)</th>
                <th className="px-4 py-3 text-left">Test Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {experiments.slice(0, 50).map((exp) => (
                <tr key={exp.id}>
                  <td className="px-4 py-2">{exp.id}</td>
                  <td className="px-4 py-2">{exp.strategy_name}</td>
                  <td className="px-4 py-2">
                    {exp.accuracy != null ? `${(exp.accuracy * 100).toFixed(1)}%` : "—"}
                  </td>
                  <td className="px-4 py-2">{exp.latency_ms?.toFixed(0) ?? "—"}</td>
                  <td className="px-4 py-2 text-slate-500">
                    {exp.test_run_at ? new Date(exp.test_run_at).toLocaleString() : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
