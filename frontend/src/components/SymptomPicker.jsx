import { useMemo, useState } from "react";

export default function SymptomPicker({
  symptoms,
  cities,
  selected,
  onToggle,
  onRemove,
  city,
  onCityChange,
  onSubmit,
  loading,
}) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return symptoms;
    return symptoms.filter((s) => s.label.toLowerCase().includes(q));
  }, [symptoms, query]);

  const selectedSet = useMemo(() => new Set(selected), [selected]);

  return (
    <div className="panel">
      <div className="panel__label">Intake — Symptoms</div>
      <div className="panel__body">
        <input
          className="intake-search"
          type="text"
          placeholder="Search symptoms (e.g. headache, fever, rash)…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />

        <div className="selected-chips">
          {selected.length === 0 && (
            <span className="hint" style={{ margin: 0 }}>
              No symptoms selected yet.
            </span>
          )}
          {selected.map((key) => {
            const s = symptoms.find((sy) => sy.key === key);
            return (
              <span className="chip" key={key}>
                {s ? s.label : key}
                <button type="button" onClick={() => onRemove(key)} aria-label="Remove">
                  ×
                </button>
              </span>
            );
          })}
        </div>

        <div className="symptom-list">
          {filtered.map((s) => (
            <div className="symptom-row" key={s.key}>
              <label>
                <input
                  type="checkbox"
                  checked={selectedSet.has(s.key)}
                  onChange={() => onToggle(s.key)}
                />
                {s.label}
              </label>
              {s.severity > 0 && (
                <span className="symptom-row__severity">sev {s.severity}</span>
              )}
            </div>
          ))}
          {filtered.length === 0 && (
            <div className="symptom-row" style={{ color: "var(--ink-soft)" }}>
              No matches.
            </div>
          )}
        </div>

        <div className="field-row">
          <label htmlFor="city-select">City (for hospitals)</label>
          <select
            id="city-select"
            value={city || ""}
            onChange={(e) => onCityChange(e.target.value || null)}
          >
            <option value="">Any / show all</option>
            {cities.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <button
          className="run-btn"
          onClick={onSubmit}
          disabled={loading || selected.length === 0}
        >
          {loading ? "Analyzing…" : "Run diagnosis"}
        </button>

        <p className="hint">
          Select every symptom that applies, then run the diagnosis. This tool
          gives an informational estimate only — it is not a substitute for
          professional medical advice.
        </p>
      </div>
    </div>
  );
}
