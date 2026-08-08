import React, { useEffect, useState } from "react";
import { Toaster } from "sonner";
import { UserCircle, MagnifyingGlass, Briefcase, ChatsCircle } from "@phosphor-icons/react";
import { api } from "./api";
import Profile from "./pages/Profile";
import Discover from "./pages/Discover";
import Applications from "./pages/Applications";
import InterviewPrep from "./pages/InterviewPrep";

const NAV = [
  { key: "profile", label: "Profile", icon: UserCircle },
  { key: "discover", label: "Discover", icon: MagnifyingGlass },
  { key: "applications", label: "Applications", icon: Briefcase },
  { key: "interview-prep", label: "Interview Prep", icon: ChatsCircle },
];

function StatTile({ label, value }) {
  return (
    <div className="bg-page border border-border rounded-lg px-2.5 py-2">
      <div className="text-lg font-extrabold text-ink">{value ?? "—"}</div>
      <div className="text-[10px] font-semibold text-muted uppercase tracking-wide">{label}</div>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("profile");
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.getStats().then(setStats).catch(() => {});
  }, [tab]);

  return (
    <div className="flex min-h-screen bg-page">
      <Toaster position="top-right" richColors />

      <aside className="w-64 shrink-0 border-r border-border bg-card p-5 flex flex-col gap-6">
        <div>
          <div className="text-lg font-extrabold tracking-tight text-ink">
            Job Application <span className="text-accent">Assistant</span>
          </div>
        </div>

        <nav className="flex flex-col gap-1">
          {NAV.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              data-testid={`nav-${key}`}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-semibold transition-colors ${
                tab === key
                  ? "bg-accent text-white"
                  : "text-ink-2 hover:bg-page"
              }`}
            >
              <Icon size={18} weight="bold" />
              {label}
            </button>
          ))}
        </nav>

        {stats && (
          <div className="grid grid-cols-2 gap-2 mt-auto">
            <StatTile label="Jobs found" value={stats.jobs_discovered} />
            <StatTile label="Applications" value={stats.applications} />
            <StatTile label="Applied" value={stats.applied} />
            <StatTile label="Interviewing" value={stats.interviewing} />
          </div>
        )}
      </aside>

      <main className="flex-1 p-8 max-w-5xl">
        {tab === "profile" && <Profile />}
        {tab === "discover" && <Discover />}
        {tab === "applications" && <Applications />}
        {tab === "interview-prep" && <InterviewPrep />}
      </main>
    </div>
  );
}
