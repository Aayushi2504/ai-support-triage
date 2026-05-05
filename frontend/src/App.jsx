import { NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./components/Dashboard";
import ExperimentPanel from "./components/ExperimentPanel";
import TicketDetail from "./components/TicketDetail";
import TicketList from "./components/TicketList";
import TicketSubmit from "./components/TicketSubmit";

const navClass = ({ isActive }) =>
  `px-3 py-2 rounded-lg text-sm font-medium transition ${
    isActive ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-200"
  }`;

function AppLogo() {
  return (
    <div className="flex items-center gap-2.5">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        fill="none"
        className="w-7 h-7 shrink-0 text-brand-600"
        aria-hidden="true"
      >
        <circle cx="5" cy="12" r="2.5" fill="currentColor" />
        <circle cx="19" cy="7" r="2.5" fill="currentColor" />
        <circle cx="19" cy="17" r="2.5" fill="currentColor" />
        <path
          d="M7.5 12H14M14 12L18.5 7M14 12L18.5 17"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <h1 className="text-xl font-extrabold text-brand-700 tracking-tight">AI Support Triage</h1>
    </div>
  );
}

export default function App() {
  return (
    <div className="min-h-screen">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-4">
          <AppLogo />
          <nav className="flex flex-wrap gap-2">
            <NavLink to="/" className={navClass} end>
              Submit
            </NavLink>
            <NavLink to="/tickets" className={navClass}>
              Tickets
            </NavLink>
            <NavLink to="/dashboard" className={navClass}>
              Analytics
            </NavLink>
            <NavLink to="/experiments" className={navClass}>
              Experiments
            </NavLink>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        <Routes>
          <Route path="/" element={<TicketSubmit />} />
          <Route path="/tickets" element={<TicketList />} />
          <Route path="/tickets/:id" element={<TicketDetail />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/experiments" element={<ExperimentPanel />} />
        </Routes>
      </main>
    </div>
  );
}
