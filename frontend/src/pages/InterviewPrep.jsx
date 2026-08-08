import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import ReactMarkdown from "react-markdown";
import { Plus, Sparkle, CalendarPlus } from "@phosphor-icons/react";
import { api } from "../api";

function AddRoundForm({ appId, onAdded }) {
  const [date, setDate] = useState("");
  const [roundType, setRoundType] = useState("");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    try {
      await api.addInterviewRound(appId, { date: date || null, round_type: roundType || null, notes });
      setDate("");
      setRoundType("");
      setNotes("");
      await onAdded();
      toast.success("Round added");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to add round");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-wrap items-end gap-2 border border-border rounded-lg p-3 bg-page">
      <label className="flex flex-col gap-1">
        <span className="text-xs font-semibold text-ink-2">Date</span>
        <input type="date" className="px-2 py-1.5 rounded-lg border border-border bg-white text-xs" value={date} onChange={(e) => setDate(e.target.value)} />
      </label>
      <label className="flex flex-col gap-1">
        <span className="text-xs font-semibold text-ink-2">Round type</span>
        <input
          className="px-2 py-1.5 rounded-lg border border-border bg-white text-xs"
          placeholder="e.g. Phone screen, Onsite"
          value={roundType}
          onChange={(e) => setRoundType(e.target.value)}
        />
      </label>
      <label className="flex flex-col gap-1 flex-1 min-w-[160px]">
        <span className="text-xs font-semibold text-ink-2">Notes</span>
        <input
          className="px-2 py-1.5 rounded-lg border border-border bg-white text-xs"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </label>
      <button
        onClick={submit}
        disabled={busy}
        className="px-3 py-1.5 rounded-lg bg-accent text-white text-xs font-bold flex items-center gap-1 disabled:opacity-50"
      >
        <Plus size={14} weight="bold" /> Add round
      </button>
    </div>
  );
}

function InterviewCard({ app, reload }) {
  const [genBusy, setGenBusy] = useState(false);

  const genPrep = async () => {
    setGenBusy(true);
    try {
      await api.generateInterviewPrep(app.id);
      toast.success("Prep plan generated");
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Prep plan generation failed");
    } finally {
      setGenBusy(false);
    }
  };

  const rounds = app.interview?.rounds || [];

  return (
    <div className="card p-4">
      <div className="mb-3">
        <div className="text-sm font-bold text-ink">{app.title}</div>
        <div className="text-xs text-ink-2">{app.company}</div>
      </div>

      <div className="mb-3">
        <span className="flex items-center gap-1.5 text-xs font-bold text-ink uppercase tracking-wide mb-2">
          <CalendarPlus size={14} /> Rounds
        </span>
        {rounds.length > 0 && (
          <div className="space-y-1.5 mb-2">
            {rounds.map((r) => (
              <div key={r.id} className="text-xs bg-page border border-border rounded-lg px-2.5 py-1.5">
                <span className="font-semibold">{r.date || "No date"}</span>
                {r.round_type && <span> · {r.round_type}</span>}
                {r.notes && <span className="text-muted"> — {r.notes}</span>}
              </div>
            ))}
          </div>
        )}
        <AddRoundForm appId={app.id} onAdded={reload} />
      </div>

      <div>
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-bold text-ink uppercase tracking-wide">Prep plan</span>
          <button
            onClick={genPrep}
            disabled={genBusy}
            className="px-2.5 py-1 rounded-lg bg-accent text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
          >
            <Sparkle size={12} weight="bold" /> {genBusy ? "Generating…" : app.interview?.prep_plan_md ? "Regenerate" : "Generate prep plan"}
          </button>
        </div>
        {app.interview?.prep_plan_md ? (
          <div className="prose-doc">
            <ReactMarkdown>{app.interview.prep_plan_md}</ReactMarkdown>
          </div>
        ) : (
          <p className="text-xs text-muted">
            Not generated yet — combines the job description with real interview experiences from Reddit and the web.
          </p>
        )}
      </div>
    </div>
  );
}

export default function InterviewPrep() {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);

  const reload = async () => {
    setLoading(true);
    try {
      setApplications(await api.getApplications({ status: "interviewing" }));
    } catch (err) {
      toast.error("Failed to load interviews");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    reload();
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-extrabold text-ink mb-1">Interview Prep</h1>
      <p className="text-xs text-muted mb-5">
        Shows applications with status "interviewing". Change an application's status on the Applications
        tab once you've got a date on the books.
      </p>

      {loading ? (
        <div className="text-sm text-muted">Loading…</div>
      ) : applications.length === 0 ? (
        <div className="text-sm text-muted">No applications are marked "interviewing" yet.</div>
      ) : (
        <div className="space-y-4">
          {applications.map((app) => (
            <InterviewCard key={app.id} app={app} reload={reload} />
          ))}
        </div>
      )}
    </div>
  );
}
