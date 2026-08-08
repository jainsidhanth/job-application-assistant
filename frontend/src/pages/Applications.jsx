import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { AnimatePresence, motion } from "framer-motion";
import {
  CaretDown, CaretUp, Sparkle, DownloadSimple, Copy, MapPin, MagnifyingGlass, UsersThree, UploadSimple,
} from "@phosphor-icons/react";
import { api } from "../api";
import { StatusChip } from "../components/Shared";
import EditableDocPreview from "../components/EditableDocPreview";
import ImportConnectionsModal from "../components/ImportConnectionsModal";

const STATUS_OPTIONS = [
  "discovered", "generating", "ready", "applied", "interviewing", "offer", "rejected", "closed",
];

function wordCount(text) {
  return (text || "").trim().split(/\s+/).filter(Boolean).length;
}

function ResumeEditor({ resume, onSave }) {
  return (
    <EditableDocPreview
      value={resume}
      onSave={onSave}
      renderEditor={({ value, onChange }) => (
        <div className="space-y-3">
          <div>
            <span className="block text-xs font-semibold text-ink-2 mb-1">Summary</span>
            <textarea
              className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm min-h-[70px]"
              value={value.summary}
              onChange={(e) => onChange({ ...value, summary: e.target.value })}
            />
          </div>
          {value.experience.map((exp, expIdx) => (
            <div key={expIdx} className="border border-border rounded-lg p-3">
              <div className="text-xs font-bold text-ink mb-2">{exp.title} - {exp.company}</div>
              <div className="space-y-2">
                {exp.bullets.map((b, bIdx) => (
                  <textarea
                    key={b.id}
                    className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm min-h-[52px]"
                    value={b.rewritten_text}
                    onChange={(e) => {
                      const experience = value.experience.map((ex, i) =>
                        i !== expIdx
                          ? ex
                          : {
                              ...ex,
                              bullets: ex.bullets.map((bb, j) =>
                                j !== bIdx ? bb : { ...bb, rewritten_text: e.target.value }
                              ),
                            }
                      );
                      onChange({ ...value, experience });
                    }}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    />
  );
}

function CoverLetterEditor({ coverLetter, onSave }) {
  return (
    <EditableDocPreview
      value={coverLetter}
      onSave={(v) => onSave({ body: v.body })}
      renderEditor={({ value, onChange }) => {
        const wc = wordCount(value.body);
        return (
          <div>
            <textarea
              className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm min-h-[220px]"
              value={value.body}
              onChange={(e) => onChange({ ...value, body: e.target.value })}
            />
            <div className={`text-xs mt-1 font-semibold ${wc > 200 ? "text-red-600" : "text-muted"}`}>
              {wc} / 200 words
            </div>
          </div>
        );
      }}
    />
  );
}

function OutreachSection({ app, reload }) {
  const [name, setName] = useState(app.hiring_contact?.name || "");
  const [title, setTitle] = useState(app.hiring_contact?.title || "");
  const [busy, setBusy] = useState(null);

  const saveContact = async () => {
    if (!name.trim()) return;
    setBusy("contact");
    try {
      await api.setContact(app.id, { name: name.trim(), title: title.trim() || null });
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to save contact");
    } finally {
      setBusy(null);
    }
  };

  const findProfile = async () => {
    setBusy("find");
    try {
      await api.findContact(app.id);
      toast.success("Searched for a matching profile");
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Profile lookup failed");
    } finally {
      setBusy(null);
    }
  };

  const genOutreach = async () => {
    setBusy("outreach");
    try {
      await api.generateOutreach(app.id);
      toast.success("Outreach message drafted");
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Outreach generation failed");
    } finally {
      setBusy(null);
    }
  };

  const markSent = async () => {
    await api.markOutreachSent(app.id);
    reload();
  };

  return (
    <div>
      <span className="text-xs font-bold text-ink uppercase tracking-wide">LinkedIn outreach</span>
      <p className="text-xs text-muted mb-2">
        Draft-only - you review and send this yourself on LinkedIn. Nothing here is sent automatically.
      </p>

      <div className="flex flex-wrap items-center gap-2 mb-2">
        <input
          className="px-2 py-1.5 rounded-lg border border-border bg-white text-xs flex-1 min-w-[140px]"
          placeholder="Hiring manager / recruiter name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          className="px-2 py-1.5 rounded-lg border border-border bg-white text-xs flex-1 min-w-[120px]"
          placeholder="Title (optional)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <button
          onClick={saveContact}
          disabled={busy === "contact" || !name.trim()}
          className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 disabled:opacity-50"
        >
          Save
        </button>
      </div>

      {app.hiring_contact?.name && (
        <div className="flex flex-wrap items-center gap-2 mb-2">
          <button
            onClick={findProfile}
            disabled={busy === "find"}
            className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1 disabled:opacity-50"
          >
            <MagnifyingGlass size={12} /> {busy === "find" ? "Searching…" : "Find profile via web search"}
          </button>
          <button
            onClick={genOutreach}
            disabled={busy === "outreach"}
            className="px-2.5 py-1 rounded-lg bg-accent text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
          >
            <Sparkle size={12} weight="bold" /> {busy === "outreach" ? "Drafting…" : app.outreach ? "Regenerate draft" : "Draft message"}
          </button>
        </div>
      )}

      {app.hiring_contact?.linkedin_url_guess && (
        <p className="text-xs text-ink-2 bg-page border border-border rounded-lg p-2 mb-2 whitespace-pre-wrap">
          {app.hiring_contact.linkedin_url_guess}
        </p>
      )}

      {app.outreach && (
        <div>
          <textarea
            readOnly
            className="w-full px-3 py-2 rounded-lg border border-border bg-page text-sm min-h-[120px]"
            value={app.outreach.linkedin_message_draft}
          />
          <div className="flex items-center gap-3 mt-2">
            <button
              onClick={() => {
                navigator.clipboard.writeText(app.outreach.linkedin_message_draft);
                toast.success("Copied");
              }}
              className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1"
            >
              <Copy size={12} /> Copy
            </button>
            <label className="flex items-center gap-1.5 text-xs font-medium text-ink">
              <input
                type="checkbox"
                checked={!!app.outreach.sent}
                onChange={markSent}
                disabled={app.outreach.sent}
                className="accent-[var(--accent)] w-4 h-4"
              />
              Sent on LinkedIn
            </label>
          </div>
        </div>
      )}
    </div>
  );
}

function ReferralSection({ app, reload }) {
  const [matches, setMatches] = useState(null);
  const [busy, setBusy] = useState(null);

  const findMatches = async () => {
    setBusy("match");
    try {
      setMatches(await api.matchReferral(app.id));
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Matching failed");
    } finally {
      setBusy(null);
    }
  };

  const draft = async (connectionId) => {
    setBusy(connectionId);
    try {
      await api.generateReferral(app.id, connectionId);
      toast.success("Referral message drafted");
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Referral generation failed");
    } finally {
      setBusy(null);
    }
  };

  const markAsked = async () => {
    await api.markReferralAsked(app.id);
    reload();
  };

  return (
    <div>
      <span className="text-xs font-bold text-ink uppercase tracking-wide">Referral</span>
      <p className="text-xs text-muted mb-2">
        Matched against your imported LinkedIn connections - draft-only, you send it yourself.
      </p>

      <button
        onClick={findMatches}
        disabled={busy === "match"}
        className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1 mb-2 disabled:opacity-50"
      >
        <UsersThree size={12} /> {busy === "match" ? "Searching…" : "Find connections at this company"}
      </button>

      {matches && matches.length === 0 && (
        <p className="text-xs text-muted mb-2">No connections found at {app.company}.</p>
      )}
      {matches && matches.length > 0 && (
        <div className="space-y-1.5 mb-2">
          {matches.map((c) => (
            <div key={c.id} className="flex items-center justify-between text-xs bg-page border border-border rounded-lg px-2.5 py-1.5">
              <span>{c.full_name} - {c.position}</span>
              <button
                onClick={() => draft(c.id)}
                disabled={busy === c.id}
                className="px-2 py-0.5 rounded-md bg-accent text-white font-semibold disabled:opacity-50"
              >
                {busy === c.id ? "Drafting…" : "Draft ask"}
              </button>
            </div>
          ))}
        </div>
      )}

      {app.referral && (
        <div>
          <textarea
            readOnly
            className="w-full px-3 py-2 rounded-lg border border-border bg-page text-sm min-h-[120px]"
            value={app.referral.message_draft}
          />
          <div className="flex items-center gap-3 mt-2">
            <button
              onClick={() => {
                navigator.clipboard.writeText(app.referral.message_draft);
                toast.success("Copied");
              }}
              className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1"
            >
              <Copy size={12} /> Copy
            </button>
            <label className="flex items-center gap-1.5 text-xs font-medium text-ink">
              <input
                type="checkbox"
                checked={!!app.referral.asked}
                onChange={markAsked}
                disabled={app.referral.asked}
                className="accent-[var(--accent)] w-4 h-4"
              />
              Asked
            </label>
          </div>
        </div>
      )}
    </div>
  );
}

function ApplicationCard({ app, reload }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(null);

  const genResume = async () => {
    setBusy("resume");
    try {
      await api.generateResume(app.id);
      toast.success("Resume generated");
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Resume generation failed");
    } finally {
      setBusy(null);
    }
  };

  const genCoverLetter = async () => {
    setBusy("cover-letter");
    try {
      await api.generateCoverLetter(app.id);
      toast.success("Cover letter generated");
      await reload();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Cover letter generation failed");
    } finally {
      setBusy(null);
    }
  };

  const setStatus = async (status) => {
    await api.updateApplication(app.id, { status });
    reload();
  };

  const toggleApplied = async () => {
    await api.updateApplication(app.id, { applied: !app.tracking?.applied });
    reload();
  };

  return (
    <div className="card overflow-hidden">
      <button onClick={() => setOpen((o) => !o)} className="w-full flex items-center justify-between px-4 py-3 text-left">
        <div>
          <div className="text-sm font-bold text-ink">{app.title}</div>
          <div className="text-xs text-ink-2 flex items-center gap-1">
            {app.company}
            {app.location && (
              <>
                <MapPin size={12} /> {app.location}
              </>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusChip status={app.status} />
          {open ? <CaretUp size={16} /> : <CaretDown size={16} />}
        </div>
      </button>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4 space-y-4 border-t border-border pt-4">
              <div>
                <span className="block text-xs font-semibold text-ink-2 mb-1">Job description</span>
                <p className="text-xs text-ink-2 max-h-32 overflow-y-auto whitespace-pre-wrap">{app.jd_text}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <select
                  className="px-2 py-1.5 rounded-lg border border-border bg-white text-xs"
                  value={app.status}
                  onChange={(e) => setStatus(e.target.value)}
                >
                  {STATUS_OPTIONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
                <label className="flex items-center gap-1.5 text-xs font-medium text-ink">
                  <input
                    type="checkbox"
                    checked={!!app.tracking?.applied}
                    onChange={toggleApplied}
                    className="accent-[var(--accent)] w-4 h-4"
                  />
                  Applied
                </label>
              </div>

              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-ink uppercase tracking-wide">Resume</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={genResume}
                      disabled={busy === "resume"}
                      className="px-2.5 py-1 rounded-lg bg-accent text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
                    >
                      <Sparkle size={12} weight="bold" /> {busy === "resume" ? "Generating…" : app.resume ? "Regenerate" : "Generate"}
                    </button>
                    {app.resume && (
                      <a
                        href={api.downloadUrl(app.id, "resume")}
                        className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1"
                      >
                        <DownloadSimple size={12} /> Download .docx
                      </a>
                    )}
                  </div>
                </div>
                {app.resume ? (
                  <ResumeEditor resume={app.resume} onSave={(v) => api.saveResumeEdit(app.id, v).then(reload)} />
                ) : (
                  <p className="text-xs text-muted">Not generated yet.</p>
                )}
              </div>

              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-ink uppercase tracking-wide">Cover letter</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={genCoverLetter}
                      disabled={busy === "cover-letter"}
                      className="px-2.5 py-1 rounded-lg bg-accent text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
                    >
                      <Sparkle size={12} weight="bold" /> {busy === "cover-letter" ? "Generating…" : app.cover_letter ? "Regenerate" : "Generate"}
                    </button>
                    {app.cover_letter && (
                      <>
                        <button
                          onClick={() => {
                            navigator.clipboard.writeText(app.cover_letter.body);
                            toast.success("Copied");
                          }}
                          className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1"
                        >
                          <Copy size={12} /> Copy
                        </button>
                        <a
                          href={api.downloadUrl(app.id, "cover-letter")}
                          className="px-2.5 py-1 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1"
                        >
                          <DownloadSimple size={12} /> Download .docx
                        </a>
                      </>
                    )}
                  </div>
                </div>
                {app.cover_letter ? (
                  <CoverLetterEditor coverLetter={app.cover_letter} onSave={(v) => api.saveCoverLetterEdit(app.id, v).then(reload)} />
                ) : (
                  <p className="text-xs text-muted">Not generated yet.</p>
                )}
              </div>

              <OutreachSection app={app} reload={reload} />
              <ReferralSection app={app} reload={reload} />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function Applications() {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("");
  const [showImport, setShowImport] = useState(false);

  const reload = async () => {
    setLoading(true);
    try {
      const params = statusFilter ? { status: statusFilter } : {};
      setApplications(await api.getApplications(params));
    } catch (err) {
      toast.error("Failed to load applications");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <h1 className="text-2xl font-extrabold text-ink">Applications</h1>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowImport(true)}
            className="px-3 py-2 rounded-lg border border-border bg-white text-sm font-semibold text-ink-2 flex items-center gap-2"
          >
            <UploadSimple size={16} weight="bold" /> Import connections
          </button>
          <select
            className="px-3 py-2 rounded-lg border border-border bg-white text-sm"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All statuses</option>
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
      </div>

      {showImport && <ImportConnectionsModal onClose={() => setShowImport(false)} />}

      {loading ? (
        <div className="text-sm text-muted">Loading applications…</div>
      ) : applications.length === 0 ? (
        <div className="text-sm text-muted">No applications yet. Track one from the Discover tab.</div>
      ) : (
        <div className="space-y-3">
          {applications.map((app) => (
            <ApplicationCard key={app.id} app={app} reload={reload} />
          ))}
        </div>
      )}
    </div>
  );
}
