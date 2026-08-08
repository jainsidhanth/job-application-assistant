import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { FloppyDisk, ArrowCounterClockwise } from "@phosphor-icons/react";

/**
 * Generic editable-preview wrapper: owns a local edit buffer, diffs it against the
 * saved value, and exposes Save/Discard. `renderEditor` renders the actual fields
 * (resume bullets, cover-letter textarea, ...) and receives { value, onChange }.
 */
export default function EditableDocPreview({ value, onSave, renderEditor }) {
  const [draft, setDraft] = useState(value);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setDraft(value);
  }, [value]);

  const dirty = JSON.stringify(draft) !== JSON.stringify(value);

  const save = async () => {
    setSaving(true);
    try {
      await onSave(draft);
      toast.success("Saved");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Save failed");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      {renderEditor({ value: draft, onChange: setDraft })}
      <div className="flex items-center gap-2 mt-3">
        <button
          onClick={save}
          disabled={!dirty || saving}
          className="px-3 py-1.5 rounded-lg bg-accent text-white text-xs font-bold flex items-center gap-1.5 disabled:opacity-40"
        >
          <FloppyDisk size={14} weight="bold" /> {saving ? "Saving…" : "Save edits"}
        </button>
        {dirty && (
          <button
            onClick={() => setDraft(value)}
            className="px-3 py-1.5 rounded-lg border border-border text-xs font-semibold text-ink-2 flex items-center gap-1.5"
          >
            <ArrowCounterClockwise size={14} /> Discard
          </button>
        )}
      </div>
    </div>
  );
}
