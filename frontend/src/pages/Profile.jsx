import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import {
  Plus,
  X,
  Trash,
  CaretDown,
  CaretUp,
  UploadSimple,
  CheckCircle,
  FloppyDisk,
} from "@phosphor-icons/react";
import { api } from "../api";

const LOCATIONS = [
  { key: "nyc", label: "NYC" },
  { key: "boston", label: "Boston" },
  { key: "remote", label: "Remote" },
];

const newId = () =>
  window.crypto?.randomUUID ? window.crypto.randomUUID() : Math.random().toString(36).slice(2);

function SectionCard({ title, hint, children }) {
  return (
    <div className="card p-5 mb-5">
      <div className="mb-3">
        <h2 className="text-base font-bold text-ink">{title}</h2>
        {hint && <p className="text-xs text-muted mt-0.5">{hint}</p>}
      </div>
      {children}
    </div>
  );
}

function Field({ label, children }) {
  return (
    <label className="block mb-3">
      <span className="block text-xs font-semibold text-ink-2 mb-1">{label}</span>
      {children}
    </label>
  );
}

const inputCls =
  "w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-ink focus:outline-none focus:ring-2 focus:ring-accent/30";

function ChipList({ items, onChange, placeholder }) {
  const [draft, setDraft] = useState("");
  const add = () => {
    const v = draft.trim();
    if (!v || items.includes(v)) return;
    onChange([...items, v]);
    setDraft("");
  };
  return (
    <div>
      <div className="flex flex-wrap gap-2 mb-2">
        {items.map((it) => (
          <span
            key={it}
            className="inline-flex items-center gap-1 bg-page border border-border rounded-full px-3 py-1 text-xs font-medium text-ink-2"
          >
            {it}
            <button onClick={() => onChange(items.filter((x) => x !== it))}>
              <X size={12} weight="bold" />
            </button>
          </span>
        ))}
        {items.length === 0 && <span className="text-xs text-muted">None added yet.</span>}
      </div>
      <div className="flex gap-2">
        <input
          className={inputCls}
          placeholder={placeholder}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), add())}
        />
        <button
          onClick={add}
          className="px-3 rounded-lg bg-accent text-white text-sm font-semibold flex items-center gap-1"
        >
          <Plus size={14} weight="bold" /> Add
        </button>
      </div>
    </div>
  );
}

function LocationToggle({ locations, onChange }) {
  const toggle = (key) =>
    onChange(locations.includes(key) ? locations.filter((l) => l !== key) : [...locations, key]);
  return (
    <div className="flex gap-4">
      {LOCATIONS.map(({ key, label }) => (
        <label key={key} className="flex items-center gap-2 text-sm font-medium text-ink">
          <input
            type="checkbox"
            checked={locations.includes(key)}
            onChange={() => toggle(key)}
            className="accent-[var(--accent)] w-4 h-4"
          />
          {label}
        </label>
      ))}
    </div>
  );
}

function SkillsEditor({ skills, onChange }) {
  const updateCategory = (idx, patch) =>
    onChange(skills.map((s, i) => (i === idx ? { ...s, ...patch } : s)));
  const removeCategory = (idx) => onChange(skills.filter((_, i) => i !== idx));
  const addCategory = () =>
    onChange([...skills, { category: "New Category", items: [] }]);

  return (
    <div className="space-y-4">
      {skills.map((s, idx) => (
        <div key={idx} className="border border-border rounded-lg p-3">
          <div className="flex items-center gap-2 mb-2">
            <input
              className={inputCls}
              value={s.category}
              onChange={(e) => updateCategory(idx, { category: e.target.value })}
            />
            <button onClick={() => removeCategory(idx)} className="text-muted hover:text-red-600">
              <Trash size={16} />
            </button>
          </div>
          <ChipList
            items={s.items}
            onChange={(items) => updateCategory(idx, { items })}
            placeholder="Add a skill and press Enter"
          />
        </div>
      ))}
      <button
        onClick={addCategory}
        className="text-sm font-semibold text-accent flex items-center gap-1"
      >
        <Plus size={14} weight="bold" /> Add skill category
      </button>
    </div>
  );
}

function BulletsEditor({ bullets, onChange }) {
  const update = (idx, text) =>
    onChange(bullets.map((b, i) => (i === idx ? { ...b, text } : b)));
  const remove = (idx) => onChange(bullets.filter((_, i) => i !== idx));
  const add = () => onChange([...bullets, { id: newId(), text: "" }]);

  return (
    <div className="space-y-2">
      {bullets.map((b, idx) => (
        <div key={b.id} className="flex gap-2 items-start">
          <textarea
            className={inputCls + " min-h-[52px]"}
            value={b.text}
            onChange={(e) => update(idx, e.target.value)}
          />
          <button onClick={() => remove(idx)} className="text-muted hover:text-red-600 mt-2">
            <Trash size={16} />
          </button>
        </div>
      ))}
      <button onClick={add} className="text-sm font-semibold text-accent flex items-center gap-1">
        <Plus size={14} weight="bold" /> Add bullet
      </button>
    </div>
  );
}

function ExperienceEditor({ experience, onChange }) {
  const [openId, setOpenId] = useState(experience[0]?.id || null);
  const update = (idx, patch) =>
    onChange(experience.map((x, i) => (i === idx ? { ...x, ...patch } : x)));
  const remove = (idx) => onChange(experience.filter((_, i) => i !== idx));
  const add = () => {
    const item = {
      id: newId(),
      company: "",
      title: "",
      start_date: "",
      end_date: "",
      current: false,
      bullets: [],
    };
    onChange([item, ...experience]);
    setOpenId(item.id);
  };

  return (
    <div className="space-y-3">
      {experience.map((exp, idx) => {
        const open = openId === exp.id;
        return (
          <div key={exp.id} className="border border-border rounded-lg overflow-hidden">
            <button
              onClick={() => setOpenId(open ? null : exp.id)}
              className="w-full flex items-center justify-between px-3 py-2.5 bg-page text-left"
            >
              <span className="text-sm font-semibold text-ink">
                {exp.title || "Untitled role"} {exp.company && `— ${exp.company}`}
              </span>
              {open ? <CaretUp size={16} /> : <CaretDown size={16} />}
            </button>
            {open && (
              <div className="p-3 space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Company">
                    <input
                      className={inputCls}
                      value={exp.company}
                      onChange={(e) => update(idx, { company: e.target.value })}
                    />
                  </Field>
                  <Field label="Title">
                    <input
                      className={inputCls}
                      value={exp.title}
                      onChange={(e) => update(idx, { title: e.target.value })}
                    />
                  </Field>
                  <Field label="Start date (YYYY-MM)">
                    <input
                      className={inputCls}
                      value={exp.start_date || ""}
                      onChange={(e) => update(idx, { start_date: e.target.value })}
                    />
                  </Field>
                  <Field label="End date (YYYY-MM)">
                    <input
                      className={inputCls}
                      value={exp.end_date || ""}
                      disabled={exp.current}
                      onChange={(e) => update(idx, { end_date: e.target.value })}
                    />
                  </Field>
                </div>
                <label className="flex items-center gap-2 text-sm font-medium text-ink">
                  <input
                    type="checkbox"
                    checked={exp.current}
                    onChange={(e) => update(idx, { current: e.target.checked, end_date: e.target.checked ? null : exp.end_date })}
                    className="accent-[var(--accent)] w-4 h-4"
                  />
                  Current role
                </label>
                <div>
                  <span className="block text-xs font-semibold text-ink-2 mb-1">Bullets</span>
                  <BulletsEditor bullets={exp.bullets} onChange={(bullets) => update(idx, { bullets })} />
                </div>
                <button
                  onClick={() => remove(idx)}
                  className="text-sm font-semibold text-red-600 flex items-center gap-1"
                >
                  <Trash size={14} /> Remove this role
                </button>
              </div>
            )}
          </div>
        );
      })}
      <button onClick={add} className="text-sm font-semibold text-accent flex items-center gap-1">
        <Plus size={14} weight="bold" /> Add work experience
      </button>
    </div>
  );
}

function EducationEditor({ education, onChange }) {
  const update = (idx, patch) =>
    onChange(education.map((x, i) => (i === idx ? { ...x, ...patch } : x)));
  const remove = (idx) => onChange(education.filter((_, i) => i !== idx));
  const add = () =>
    onChange([
      ...education,
      { id: newId(), school: "", degree: "", field: "", gpa: "", start_date: "", grad_date: "", courses: [] },
    ]);

  return (
    <div className="space-y-3">
      {education.map((edu, idx) => (
        <div key={edu.id} className="border border-border rounded-lg p-3 space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Field label="School">
              <input className={inputCls} value={edu.school} onChange={(e) => update(idx, { school: e.target.value })} />
            </Field>
            <Field label="Degree">
              <input className={inputCls} value={edu.degree || ""} onChange={(e) => update(idx, { degree: e.target.value })} />
            </Field>
            <Field label="Field of study">
              <input className={inputCls} value={edu.field || ""} onChange={(e) => update(idx, { field: e.target.value })} />
            </Field>
            <Field label="GPA">
              <input className={inputCls} value={edu.gpa || ""} onChange={(e) => update(idx, { gpa: e.target.value })} />
            </Field>
            <Field label="Start date (YYYY-MM)">
              <input className={inputCls} value={edu.start_date || ""} onChange={(e) => update(idx, { start_date: e.target.value })} />
            </Field>
            <Field label="Graduation date (YYYY-MM)">
              <input className={inputCls} value={edu.grad_date || ""} onChange={(e) => update(idx, { grad_date: e.target.value })} />
            </Field>
          </div>
          <div>
            <span className="block text-xs font-semibold text-ink-2 mb-1">Courses</span>
            <ChipList items={edu.courses || []} onChange={(courses) => update(idx, { courses })} placeholder="Add a course and press Enter" />
          </div>
          <button onClick={() => remove(idx)} className="text-sm font-semibold text-red-600 flex items-center gap-1">
            <Trash size={14} /> Remove
          </button>
        </div>
      ))}
      <button onClick={add} className="text-sm font-semibold text-accent flex items-center gap-1">
        <Plus size={14} weight="bold" /> Add education
      </button>
    </div>
  );
}

function ResumeTemplateUpload({ resumeTemplate, onUploaded }) {
  const [busy, setBusy] = useState(false);
  const handleFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const res = await api.uploadResumeTemplate(file);
      onUploaded(res);
      toast.success("Resume template uploaded");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Upload failed");
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  return (
    <div className="flex items-center gap-3">
      {resumeTemplate?.uploaded ? (
        <span className="inline-flex items-center gap-1 text-sm text-accent font-semibold">
          <CheckCircle size={16} weight="fill" /> {resumeTemplate.filename}
        </span>
      ) : (
        <span className="text-sm text-muted">No template uploaded yet.</span>
      )}
      <label className="px-3 py-2 rounded-lg border border-border bg-white text-sm font-semibold text-ink cursor-pointer flex items-center gap-2">
        <UploadSimple size={16} weight="bold" />
        {busy ? "Uploading…" : "Upload .docx"}
        <input type="file" accept=".docx" className="hidden" onChange={handleFile} disabled={busy} />
      </label>
    </div>
  );
}

export default function Profile() {
  const [p, setP] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.getProfile().then(setP).catch(() => toast.error("Failed to load profile"));
  }, []);

  const set = (k) => (v) => setP((prev) => ({ ...prev, [k]: v }));

  const save = async () => {
    setSaving(true);
    try {
      const updated = await api.updateProfile(p);
      setP(updated);
      toast.success("Profile saved");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Save failed");
    } finally {
      setSaving(false);
    }
  };

  if (!p) return <div className="text-sm text-muted">Loading profile…</div>;

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <h1 className="text-2xl font-extrabold text-ink">Profile</h1>
        <button
          onClick={save}
          disabled={saving}
          className="px-4 py-2 rounded-lg bg-accent text-white text-sm font-bold flex items-center gap-2 disabled:opacity-50"
        >
          <FloppyDisk size={16} weight="bold" /> {saving ? "Saving…" : "Save changes"}
        </button>
      </div>

      <SectionCard title="Contact">
        <div className="grid grid-cols-2 gap-3">
          <Field label="Name">
            <input className={inputCls} value={p.name || ""} onChange={(e) => set("name")(e.target.value)} />
          </Field>
          <Field label="Email">
            <input className={inputCls} value={p.email || ""} onChange={(e) => set("email")(e.target.value)} />
          </Field>
          <Field label="Phone">
            <input className={inputCls} value={p.phone || ""} onChange={(e) => set("phone")(e.target.value)} />
          </Field>
          <Field label="LinkedIn URL">
            <input className={inputCls} value={p.linkedin_url || ""} onChange={(e) => set("linkedin_url")(e.target.value)} />
          </Field>
        </div>
        <Field label="Professional summary">
          <textarea
            className={inputCls + " min-h-[80px]"}
            value={p.professional_summary || ""}
            onChange={(e) => set("professional_summary")(e.target.value)}
          />
        </Field>
      </SectionCard>

      <SectionCard title="Target roles" hint="Add every role title you want Discover to search for.">
        <ChipList items={p.target_roles || []} onChange={set("target_roles")} placeholder="e.g. Data Scientist — press Enter" />
      </SectionCard>

      <SectionCard title="Locations" hint="Search is limited to these three options.">
        <LocationToggle locations={p.locations || []} onChange={set("locations")} />
      </SectionCard>

      <SectionCard title="Skills">
        <SkillsEditor skills={p.skills || []} onChange={set("skills")} />
      </SectionCard>

      <SectionCard title="Work experience" hint="Bullets are rewritten individually when a resume is generated for a job.">
        <ExperienceEditor experience={p.work_experience || []} onChange={set("work_experience")} />
      </SectionCard>

      <SectionCard title="Education">
        <EducationEditor education={p.education || []} onChange={set("education")} />
      </SectionCard>

      <SectionCard title="Preferences">
        <div className="grid grid-cols-2 gap-3">
          <Field label="Salary expectation — min">
            <input
              type="number"
              className={inputCls}
              value={p.salary_expectation?.min ?? ""}
              onChange={(e) =>
                set("salary_expectation")({ ...p.salary_expectation, min: e.target.value ? Number(e.target.value) : null })
              }
            />
          </Field>
          <Field label="Salary expectation — max">
            <input
              type="number"
              className={inputCls}
              value={p.salary_expectation?.max ?? ""}
              onChange={(e) =>
                set("salary_expectation")({ ...p.salary_expectation, max: e.target.value ? Number(e.target.value) : null })
              }
            />
          </Field>
          <Field label="Work preference">
            <select
              className={inputCls}
              value={p.work_preference || ""}
              onChange={(e) => set("work_preference")(e.target.value || null)}
            >
              <option value="">Select…</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">Onsite</option>
            </select>
          </Field>
          <Field label="Total years of experience">
            <input
              type="number"
              step="0.5"
              className={inputCls}
              value={p.total_years_experience ?? ""}
              onChange={(e) => set("total_years_experience")(e.target.value ? Number(e.target.value) : null)}
            />
          </Field>
        </div>
        <label className="flex items-center gap-2 text-sm font-medium text-ink mt-1">
          <input
            type="checkbox"
            checked={!!p.open_to_relocate}
            onChange={(e) => set("open_to_relocate")(e.target.checked)}
            className="accent-[var(--accent)] w-4 h-4"
          />
          Open to relocate
        </label>
      </SectionCard>

      <SectionCard title="Company exclude list" hint="Jobs from these companies are filtered out of Discover results (your current employer is added by default).">
        <ChipList items={p.company_exclude_list || []} onChange={set("company_exclude_list")} placeholder="Company name — press Enter" />
      </SectionCard>

      <SectionCard title="Resume template" hint="Marker-based .docx used to generate resumes that match your existing formatting.">
        <ResumeTemplateUpload resumeTemplate={p.resume_template} onUploaded={(rt) => set("resume_template")({ ...p.resume_template, ...rt })} />
      </SectionCard>
    </div>
  );
}
