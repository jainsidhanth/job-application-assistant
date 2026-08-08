import React from "react";
import { Warning, CheckCircle, Question } from "@phosphor-icons/react";

export function H1bBadge({ signal }) {
  if (!signal) return null;
  const { negative_phrases_found, employer_seen_in_uscis_data, employer_petition_count } = signal;

  if (negative_phrases_found?.length > 0) {
    return (
      <span
        title={`JD language: "${negative_phrases_found[0]}"`}
        className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold bg-red-50 text-red-700 border border-red-200"
      >
        <Warning size={12} weight="bold" /> Sponsorship unlikely
      </span>
    );
  }
  if (employer_seen_in_uscis_data) {
    return (
      <span
        title={`Employer has ${employer_petition_count ?? "some"} historical H1B petitions on file`}
        className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200"
      >
        <CheckCircle size={12} weight="bold" /> Has sponsored H1B before
      </span>
    );
  }
  if (employer_seen_in_uscis_data === false) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold bg-page text-muted border border-border">
        <Question size={12} weight="bold" /> No H1B history found
      </span>
    );
  }
  return null;
}

export function LocationChip({ location }) {
  return (
    <span className="inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold bg-page text-ink-2 border border-border">
      {location || "Unspecified"}
    </span>
  );
}

const STATUS_STYLES = {
  discovered: "bg-page text-ink-2 border-border",
  generating: "bg-amber-50 text-amber-700 border-amber-200",
  ready: "bg-emerald-50 text-emerald-700 border-emerald-200",
  applied: "bg-blue-50 text-blue-700 border-blue-200",
  interviewing: "bg-purple-50 text-purple-700 border-purple-200",
  offer: "bg-emerald-50 text-emerald-700 border-emerald-200",
  rejected: "bg-red-50 text-red-700 border-red-200",
  closed: "bg-page text-muted border-border",
};

export function StatusChip({ status }) {
  const cls = STATUS_STYLES[status] || STATUS_STYLES.discovered;
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-bold border capitalize ${cls}`}>
      {status}
    </span>
  );
}
