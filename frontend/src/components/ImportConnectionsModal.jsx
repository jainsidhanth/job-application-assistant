import React, { useState } from "react";
import { toast } from "sonner";
import { X, UploadSimple } from "@phosphor-icons/react";
import { api } from "../api";

export default function ImportConnectionsModal({ onClose, onImported }) {
  const [busy, setBusy] = useState(false);

  const handleFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const res = await api.importConnections(file);
      toast.success(
        `Imported ${res.imported} new connections (${res.total_rows} rows, ${res.companies_seen} companies)`
      );
      onImported?.();
      onClose();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Import failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" onClick={onClose}>
      <div className="card p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-bold text-ink">Import LinkedIn connections</h2>
          <button onClick={onClose}>
            <X size={18} />
          </button>
        </div>
        <p className="text-xs text-muted mb-4">
          Export your connections from LinkedIn (Settings &amp; Privacy → Data privacy → Get a copy of
          your data → Connections) and upload the CSV here. This is your own data, so no automation or
          scraping is involved.
        </p>
        <label className="px-3 py-2 rounded-lg border border-border bg-white text-sm font-semibold text-ink cursor-pointer flex items-center gap-2 justify-center">
          <UploadSimple size={16} weight="bold" />
          {busy ? "Importing…" : "Choose CSV file"}
          <input type="file" accept=".csv" className="hidden" onChange={handleFile} disabled={busy} />
        </label>
      </div>
    </div>
  );
}
