import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getAnalyticsSummary } from "../api/analytics";

const SENTIMENT_COLORS = ["#22c55e", "#94a3b8", "#f59e0b", "#ef4444", "#cbd5e1"];

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalyticsSummary()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-slate-500">Loading analytics…</p>;
  if (!data) return <p className="text-red-600">Failed to load analytics.</p>;

  const categoryData = Object.entries(data.counts_by_category || {}).map(([name, count]) => ({
    name: name.replace(/_/g, " "),
    count,
  }));

  const sentimentData = Object.entries(data.sentiment_distribution || {}).map(([name, value]) => ({
    name,
    value,
  }));

  const latencyData = Object.entries(data.avg_latency_by_stage || {}).map(([stage, ms]) => ({
    stage: stage.replace(/_/g, " "),
    ms,
  }));

  const routingOverTime = data.routing_accuracy_over_time || [];

  return (
    <div className="space-y-8">
      <h2 className="text-2xl font-bold">Analytics Dashboard</h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <MetricCard
          label="Routing Accuracy"
          value={`${(data.routing_accuracy * 100).toFixed(1)}%`}
          sub="Correct workflow assignments"
        />
        <MetricCard
          label="Mis-routing Rate"
          value={`${(data.misrouting_rate * 100).toFixed(1)}%`}
          sub="Incorrect workflow predictions"
          highlight={data.misrouting_rate > 0.2}
        />
        <MetricCard
          label="Avg Resolution Time"
          value={data.avg_resolution_time_hours != null ? `${data.avg_resolution_time_hours}h` : "N/A"}
          sub="Resolved tickets only"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ChartCard title="Ticket Volume by Category">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={categoryData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Routing Accuracy Over Time">
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={routingOverTime}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} />
              <Tooltip formatter={(v) => [`${(v * 100).toFixed(1)}%`, "Accuracy"]} />
              <Line type="monotone" dataKey="accuracy" stroke="#4f46e5" strokeWidth={2} dot />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Sentiment Distribution">
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={sentimentData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                {sentimentData.map((_, i) => (
                  <Cell key={i} fill={SENTIMENT_COLORS[i % SENTIMENT_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Avg Latency per Pipeline Stage (ms)">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={latencyData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" />
              <YAxis type="category" dataKey="stage" width={120} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="ms" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
}

function MetricCard({ label, value, sub, highlight }) {
  return (
    <div
      className={`rounded-xl border p-5 ${
        highlight ? "border-rose-200 bg-rose-50" : "border-slate-200 bg-white"
      }`}
    >
      <p className="text-sm text-slate-500">{label}</p>
      <p className="text-3xl font-bold mt-1">{value}</p>
      <p className="text-xs text-slate-400 mt-1">{sub}</p>
    </div>
  );
}

function ChartCard({ title, children }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
      <h3 className="text-sm font-semibold text-slate-600 mb-3">{title}</h3>
      {children}
    </div>
  );
}
