import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getTicket, updateTicketStatus } from "../api/tickets";

export default function TicketDetail() {
  const { id } = useParams();
  const [ticket, setTicket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState("open");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    async function load() {
      try {
        const data = await getTicket(id);
        setTicket(data);
        setStatus(data.status);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [id]);

  async function handleStatusSave() {
    setSaving(true);
    try {
      const updated = await updateTicketStatus(id, status);
      setTicket(updated);
    } catch (err) {
      alert(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <p className="text-slate-500">Loading ticket…</p>;
  if (!ticket) return <p className="text-red-600">Ticket not found.</p>;

  return (
    <div className="space-y-6 max-w-4xl">
      <Link to="/tickets" className="text-brand-600 text-sm hover:underline">
        ← Back to list
      </Link>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <div className="flex flex-wrap justify-between gap-4">
          <h2 className="text-2xl font-bold">Ticket #{ticket.id}</h2>
          <div className="flex items-center gap-2">
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            >
              <option value="open">Open</option>
              <option value="resolved">Resolved</option>
              <option value="escalated">Escalated</option>
            </select>
            <button
              onClick={handleStatusSave}
              disabled={saving}
              className="px-4 py-2 bg-brand-600 text-white rounded-lg text-sm hover:bg-brand-700 disabled:opacity-50"
            >
              {saving ? "Saving…" : "Update status"}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
          <div><span className="text-slate-500">Category</span><p className="font-medium">{ticket.category}</p></div>
          <div><span className="text-slate-500">Priority</span><p className="font-medium">{ticket.priority}</p></div>
          <div><span className="text-slate-500">Workflow</span><p className="font-medium">{ticket.assigned_workflow}</p></div>
          <div><span className="text-slate-500">Confidence</span><p className="font-medium">{ticket.routing_confidence_score?.toFixed(2)}</p></div>
        </div>

        <div>
          <h3 className="text-sm font-semibold text-slate-500 uppercase">Original Message</h3>
          <p className="mt-1 p-4 bg-slate-50 rounded-lg">{ticket.raw_message}</p>
        </div>

        <div>
          <h3 className="text-sm font-semibold text-slate-500 uppercase">Summary</h3>
          <p className="mt-1">{ticket.summary}</p>
        </div>

        <div>
          <h3 className="text-sm font-semibold text-slate-500 uppercase">Suggested Reply</h3>
          <p className="mt-1 p-4 bg-green-50 border border-green-100 rounded-lg">{ticket.suggested_reply}</p>
        </div>

        {ticket.similar_tickets?.length > 0 && (
          <div>
            <h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Similar Resolved Tickets</h3>
            <ul className="space-y-3">
              {ticket.similar_tickets.map((sim, i) => (
                <li key={i} className="p-3 bg-slate-50 rounded-lg text-sm border border-slate-100">
                  <span className="text-xs text-brand-600 font-medium">
                    Score: {(sim.similarity_score ?? 0).toFixed(3)}
                  </span>
                  <p className="mt-1 text-slate-700">{sim.raw_message?.slice(0, 200)}</p>
                  {sim.suggested_reply && (
                    <p className="mt-1 text-slate-500 italic">Reply: {sim.suggested_reply.slice(0, 150)}…</p>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
