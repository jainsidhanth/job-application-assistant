import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { MagnifyingGlass, ArrowSquareOut, PlusCircle } from "@phosphor-icons/react";
import { api } from "../api";
import { H1bBadge, LocationChip } from "../components/Shared";

const LOCATION_FILTERS = [
  { key: "", label: "All locations" },
  { key: "nyc", label: "NYC" },
  { key: "boston", label: "Boston" },
  { key: "remote", label: "Remote" },
];

export default function Discover() {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);
  const [locationFilter, setLocationFilter] = useState("");
  const [keyword, setKeyword] = useState("");
  const [showExcluded, setShowExcluded] = useState(false);
  const [trackedIds, setTrackedIds] = useState(new Set());

  const track = async (jobId) => {
    try {
      await api.createApplication({ job_id: jobId });
      setTrackedIds((prev) => new Set(prev).add(jobId));
      toast.success("Added to Applications");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to track this job");
    }
  };

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (locationFilter) params.location = locationFilter;
      if (keyword) params.keyword = keyword;
      if (!showExcluded) params.excluded = false;
      const data = await api.getJobs(params);
      setJobs(data);
    } catch (err) {
      toast.error("Failed to load jobs");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locationFilter, showExcluded]);

  const runSearch = async () => {
    setSearching(true);
    try {
      const res = await api.discover({});
      toast.success(`Found ${res.created_count} new job${res.created_count === 1 ? "" : "s"} across ${res.combos_searched} search${res.combos_searched === 1 ? "" : "es"}`);
      if (res.errors?.length) {
        res.errors.forEach((e) => toast.warning(e));
      }
      load();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Search failed");
    } finally {
      setSearching(false);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <h1 className="text-2xl font-extrabold text-ink">Discover</h1>
        <button
          onClick={runSearch}
          disabled={searching}
          className="px-4 py-2 rounded-lg bg-accent text-white text-sm font-bold flex items-center gap-2 disabled:opacity-50"
        >
          <MagnifyingGlass size={16} weight="bold" />
          {searching ? "Searching…" : "Search now"}
        </button>
      </div>
      <p className="text-xs text-muted mb-4">
        Searches your target roles from Profile across NYC / Boston / Remote via JSearch + Adzuna.
      </p>

      <div className="flex flex-wrap items-center gap-3 mb-5">
        <select
          className="px-3 py-2 rounded-lg border border-border bg-white text-sm"
          value={locationFilter}
          onChange={(e) => setLocationFilter(e.target.value)}
        >
          {LOCATION_FILTERS.map((l) => (
            <option key={l.key} value={l.key}>{l.label}</option>
          ))}
        </select>
        <input
          className="px-3 py-2 rounded-lg border border-border bg-white text-sm flex-1 min-w-[200px]"
          placeholder="Filter by title or company…"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && load()}
        />
        <button onClick={load} className="px-3 py-2 rounded-lg border border-border bg-white text-sm font-semibold">
          Apply
        </button>
        <label className="flex items-center gap-2 text-xs font-medium text-ink-2">
          <input
            type="checkbox"
            checked={showExcluded}
            onChange={(e) => setShowExcluded(e.target.checked)}
            className="accent-[var(--accent)] w-4 h-4"
          />
          Show excluded companies
        </label>
      </div>

      {loading ? (
        <div className="text-sm text-muted">Loading jobs…</div>
      ) : jobs.length === 0 ? (
        <div className="text-sm text-muted">
          No jobs yet. Set target roles + locations in Profile, then click "Search now".
        </div>
      ) : (
        <div className="space-y-3">
          {jobs.map((job) => (
            <div key={job.id} className="card p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-sm font-bold text-ink">{job.title}</div>
                  <div className="text-sm text-ink-2">{job.company}</div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="text-xs px-2 py-0.5 rounded-full bg-page border border-border text-muted uppercase font-semibold">
                    {job.source}
                  </span>
                  {job.excluded_by_company_list && (
                    <span className="text-xs px-2 py-0.5 rounded-full bg-red-50 text-red-700 border border-red-200 font-semibold">
                      Excluded
                    </span>
                  )}
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 mt-2">
                <LocationChip location={job.location} />
                <H1bBadge signal={job.h1b_signal} />
                {job.salary_text && (
                  <span className="text-xs text-ink-2 font-medium">{job.salary_text}</span>
                )}
              </div>
              <div className="flex items-center gap-3 mt-3">
                {job.url && (
                  <a
                    href={job.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-accent"
                  >
                    View posting <ArrowSquareOut size={12} weight="bold" />
                  </a>
                )}
                <button
                  onClick={() => track(job.id)}
                  disabled={trackedIds.has(job.id)}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-ink-2 disabled:text-muted"
                >
                  <PlusCircle size={14} weight="bold" />
                  {trackedIds.has(job.id) ? "Tracked" : "Track this application"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
