import "./MultiValueInput.css";

type MultiValueInputProps = {
  label: string;
  values: string[];
  onChange: (values: string[]) => void;
  placeholder?: string;
  inputType?: "email" | "tel" | "text";
  addLabel?: string;
};

export function MultiValueInput({
  label,
  values,
  onChange,
  placeholder,
  inputType = "text",
  addLabel = "Legg til",
}: MultiValueInputProps) {
  const rows = values.length > 0 ? values : [""];

  function updateAt(index: number, value: string) {
    const next = [...rows];
    next[index] = value;
    onChange(next.filter((v, i) => v.trim() || i < next.length - 1));
  }

  function addRow() {
    onChange([...rows.filter(Boolean), ""]);
  }

  function removeAt(index: number) {
    const next = rows.filter((_, i) => i !== index);
    onChange(next.length ? next : [""]);
  }

  return (
    <div className="multi-value-field">
      <span className="multi-value-label">{label}</span>
      <div className="multi-value-rows">
        {rows.map((value, index) => (
          <div key={index} className="multi-value-row">
            <input
              type={inputType}
              value={value}
              onChange={(e) => updateAt(index, e.target.value)}
              placeholder={placeholder}
            />
            {rows.length > 1 && (
              <button
                type="button"
                className="btn-icon"
                onClick={() => removeAt(index)}
                aria-label="Fjern"
                title="Fjern"
              >
                ×
              </button>
            )}
          </div>
        ))}
      </div>
      <button type="button" className="btn-ghost btn-add-value" onClick={addRow}>
        + {addLabel}
      </button>
    </div>
  );
}

export function compactContactValues(values: string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const raw of values) {
    const value = raw.trim();
    const key = inputTypeKey(value);
    if (value && !seen.has(key)) {
      seen.add(key);
      out.push(value);
    }
  }
  return out;
}

function inputTypeKey(value: string): string {
  if (value.includes("@")) return value.toLowerCase();
  return value.replace(/\D/g, "") || value;
}
