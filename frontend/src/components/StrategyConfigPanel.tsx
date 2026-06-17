import { useState, type CSSProperties } from "react";
import type {
  ConfigSchema,
  FieldMeta,
  StrategyConfig,
} from "../api/types";

interface StrategyConfigPanelProps {
  config: StrategyConfig;
  schema: ConfigSchema;
  onChange: (config: StrategyConfig) => void;
}

function setNested<T extends object>(obj: T, path: string[], value: unknown): T {
  const next = structuredClone(obj);
  let cur: Record<string, unknown> = next as Record<string, unknown>;
  for (let i = 0; i < path.length - 1; i++) {
    cur = cur[path[i]] as Record<string, unknown>;
  }
  cur[path[path.length - 1]] = value;
  return next;
}

function FieldInput({
  meta,
  value,
  onChange,
}: {
  meta: FieldMeta;
  value: unknown;
  onChange: (v: unknown) => void;
}) {
  if (meta.type === "bool") {
    return (
      <input
        type="checkbox"
        checked={Boolean(value)}
        onChange={(e) => onChange(e.target.checked)}
        style={{ width: 16, height: 16 }}
      />
    );
  }
  if (meta.type === "enum" && meta.options) {
    return (
      <select
        style={inputStyle}
        value={String(value ?? "")}
        onChange={(e) => onChange(e.target.value)}
      >
        {meta.options.map((opt) => (
          <option key={opt} value={opt}>
            {opt}
          </option>
        ))}
      </select>
    );
  }
  if (
    meta.type === "int" ||
    meta.type === "percent" ||
    meta.type === "permille"
  ) {
    return (
      <input
        style={inputStyle}
        type="number"
        inputMode="numeric"
        value={value === undefined || value === null ? "" : String(value)}
        min={meta.min}
        max={meta.max}
        step={meta.step ?? 1}
        onChange={(e) => {
          const n = parseInt(e.target.value, 10);
          onChange(Number.isNaN(n) ? 0 : n);
        }}
      />
    );
  }
  if (meta.type === "float") {
    return (
      <input
        style={inputStyle}
        type="number"
        inputMode="decimal"
        value={value === undefined || value === null ? "" : String(value)}
        min={meta.min}
        max={meta.max}
        step={meta.step ?? 1}
        onChange={(e) => {
          const n = parseFloat(e.target.value);
          onChange(Number.isNaN(n) ? 0 : n);
        }}
      />
    );
  }
  return (
    <input
      style={inputStyle}
      type="text"
      value={String(value ?? "")}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}

function Section({
  title,
  children,
  defaultOpen = true,
}: {
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div style={sectionStyle}>
      <button type="button" style={sectionHeader} onClick={() => setOpen(!open)}>
        {open ? "▼" : "▶"} {title}
      </button>
      {open && <div style={sectionBody}>{children}</div>}
    </div>
  );
}

function renderFields(
  values: Record<string, unknown>,
  fieldSchema: Record<string, FieldMeta>,
  pathPrefix: string[],
  onUpdate: (path: string[], value: unknown) => void,
  groupFilter?: string
) {
  return Object.entries(fieldSchema)
    .filter(([, meta]) => !groupFilter || meta.group === groupFilter)
    .map(([key, meta]) => (
      <label key={key} style={labelStyle}>
        {meta.label}
        <FieldInput
          meta={meta}
          value={values[key]}
          onChange={(v) => onUpdate([...pathPrefix, key], v)}
        />
      </label>
    ));
}

export default function StrategyConfigPanel({
  config,
  schema,
  onChange,
}: StrategyConfigPanelProps) {
  const bfSchema = (schema.macro.bull_flag ?? {}) as Record<string, FieldMeta>;
  const hodSchema = (schema.macro.hod_breakout ?? {}) as Record<string, FieldMeta>;
  const macroTopSchema = schema.macro as Record<string, FieldMeta>;
  const microRulesSchema = (schema.micro.rules ?? {}) as Record<
    string,
    Record<string, FieldMeta>
  >;

  const update = (path: string[], value: unknown) => {
    onChange(setNested(config, path, value));
  };

  const bf = config.macro.bull_flag as unknown as Record<string, unknown>;
  const hod = config.macro.hod_breakout as unknown as Record<string, unknown>;

  const groups = ["General", "Pattern", "Pullback Entry", "Breakout Entry"];

  return (
    <div style={{ marginTop: 16 }}>
      <h2 style={{ fontSize: 16, marginBottom: 12 }}>Strategy Config</h2>

      <Section title="Macro — Bull-Flag">
        {groups.map((group) => (
          <div key={group}>
            <h3 style={groupTitle}>{group}</h3>
            <div style={fieldGrid}>
              {renderFields(bf, bfSchema, ["macro", "bull_flag"], update, group)}
            </div>
          </div>
        ))}
      </Section>

      <Section title="Macro — HOD Breakout" defaultOpen={false}>
        <div style={fieldGrid}>
          {macroTopSchema.enabled_hod_breakout && (
            <label style={labelStyle}>
              {(macroTopSchema.enabled_hod_breakout as FieldMeta).label}
              <FieldInput
                meta={macroTopSchema.enabled_hod_breakout as FieldMeta}
                value={config.macro.enabled_hod_breakout}
                onChange={(v) => update(["macro", "enabled_hod_breakout"], v)}
              />
            </label>
          )}
          {macroTopSchema.priority && (
            <label style={labelStyle}>
              {(macroTopSchema.priority as FieldMeta).label}
              <FieldInput
                meta={macroTopSchema.priority as FieldMeta}
                value={config.macro.priority}
                onChange={(v) => update(["macro", "priority"], v)}
              />
            </label>
          )}
          {macroTopSchema.max_active_bars && (
            <label style={labelStyle}>
              {(macroTopSchema.max_active_bars as FieldMeta).label}
              <FieldInput
                meta={macroTopSchema.max_active_bars as FieldMeta}
                value={config.macro.max_active_bars}
                onChange={(v) => update(["macro", "max_active_bars"], v)}
              />
            </label>
          )}
          {Object.entries(hodSchema).map(([key, meta]) => (
            <label key={key} style={labelStyle}>
              {meta.label}
              <FieldInput
                meta={meta}
                value={hod[key]}
                onChange={(v) => update(["macro", "hod_breakout", key], v)}
              />
            </label>
          ))}
        </div>
      </Section>

      <Section title="Micro Filters">
        {Object.entries(microRulesSchema).map(([ruleName, ruleFields]) => (
          <div key={ruleName} style={{ marginBottom: 12 }}>
            <h3 style={groupTitle}>{ruleName}</h3>
            <div style={fieldGrid}>
              {Object.entries(ruleFields).map(([key, meta]) => (
                <label key={key} style={labelStyle}>
                  {meta.label}
                  <FieldInput
                    meta={meta}
                    value={config.micro.rules[ruleName]?.[key as keyof typeof config.micro.rules[string]]}
                    onChange={(v) =>
                      update(["micro", "rules", ruleName, key], v)
                    }
                  />
                </label>
              ))}
            </div>
          </div>
        ))}
      </Section>

      <Section title="Position / Risk">
        <div style={fieldGrid}>
          {Object.entries(schema.position).map(([key, meta]) => (
            <label key={key} style={labelStyle}>
              {meta.label}
              <FieldInput
                meta={meta}
                value={config.position[key as keyof typeof config.position]}
                onChange={(v) => update(["position", key], v)}
              />
            </label>
          ))}
        </div>
      </Section>
    </div>
  );
}

const sectionStyle: CSSProperties = {
  border: "1px solid #30363d",
  borderRadius: 8,
  marginBottom: 12,
  overflow: "hidden",
};

const sectionHeader: CSSProperties = {
  width: "100%",
  textAlign: "left",
  padding: "10px 14px",
  background: "#161b22",
  border: "none",
  color: "#e6edf3",
  cursor: "pointer",
  fontWeight: 600,
  fontSize: 14,
};

const sectionBody: CSSProperties = {
  padding: 14,
  background: "#0d1117",
};

const groupTitle: CSSProperties = {
  fontSize: 12,
  color: "#8b949e",
  margin: "8px 0 6px",
  textTransform: "uppercase",
  letterSpacing: "0.04em",
};

const fieldGrid: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))",
  gap: 12,
};

const labelStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 4,
  fontSize: 12,
  color: "#8b949e",
};

const inputStyle: CSSProperties = {
  padding: "6px 8px",
  borderRadius: 6,
  border: "1px solid #30363d",
  background: "#161b22",
  color: "#e6edf3",
  minWidth: 0,
};
