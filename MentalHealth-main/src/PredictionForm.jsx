import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

const C = {
  bg: "#071109",
  panel: "#0c1b0f",
  panelAlt: "#102014",
  border: "rgba(34,197,94,0.16)",
  borderStrong: "rgba(34,197,94,0.28)",
  green: "#22c55e",
  greenDark: "#14532d",
  greenPale: "rgba(34,197,94,0.08)",
  text: "#f0fdf4",
  textMid: "rgba(240,253,244,0.72)",
  textDim: "rgba(240,253,244,0.44)",
  yellow: "#fbbf24",
  red: "#f87171",
  blue: "#60a5fa",
};

const DEFAULT_FORM = {
  age: 28,
  gender: "Female",
  employment_status: "Employed",
  work_environment: "Hybrid",
  mental_health_history: "No",
  seeks_treatment: "No",
  stress_level: 5,
  sleep_hours: 7,
  physical_activity_days: 3,
  external_id: "",
  department: "",
  burnout_gender: "Female",
  company_type: "Service",
  wfh_setup_available: "Yes",
  designation: 2,
  resource_allocation: 5,
  mental_fatigue_score: 5,
  tenure_days: 365,
  burn_rate: 0.5,
  productivity_baseline: 65,
};

const MODEL_OPTIONS = [
  { id: "mental", label: "Mental Health" },
  { id: "burnout", label: "Burnout" },
  { id: "recovery", label: "Recovery Timeline" },
];

function calculateScores(formData) {
  const depressionScore = Math.max(
    0,
    Math.min(
      30,
      15 +
        formData.stress_level * 1.2 +
        (formData.sleep_hours < 10 ? (10 - formData.sleep_hours) * 0.8 : 0) -
        formData.physical_activity_days * 0.6 +
        (formData.mental_health_history === "Yes" ? 5 : 0) -
        (formData.seeks_treatment === "Yes" ? 3 : 0) +
        (formData.employment_status === "Unemployed" ? 3 : 0),
    ),
  );

  const anxietyScore = Math.max(
    0,
    Math.min(
      21,
      10.5 +
        formData.stress_level * 0.8 +
        (7 - formData.sleep_hours) * 0.5 -
        formData.physical_activity_days * 0.4 +
        (formData.mental_health_history === "Yes" ? 3 : 0) -
        (formData.seeks_treatment === "Yes" ? 2 : 0) +
        (formData.employment_status === "Unemployed" ? 2 : 0),
    ),
  );

  let socialSupportScore = 50;
  socialSupportScore += ["Employed", "Student"].includes(formData.employment_status) ? 15 : 0;
  socialSupportScore += formData.work_environment === "On-site" ? 10 : formData.work_environment === "Hybrid" ? 5 : 0;
  socialSupportScore -= formData.stress_level * 2;
  socialSupportScore += formData.physical_activity_days * 2;
  socialSupportScore -= formData.mental_health_history === "Yes" ? 10 : 0;
  socialSupportScore += formData.seeks_treatment === "Yes" ? 8 : 0;
  socialSupportScore += formData.sleep_hours > 5 ? (formData.sleep_hours - 5) * 1.5 : 0;
  socialSupportScore = Math.max(0, Math.min(100, socialSupportScore));

  let productivityScore = 50;
  productivityScore += formData.sleep_hours * 4;
  productivityScore += formData.physical_activity_days * 3;
  productivityScore -= formData.stress_level * 2.5;
  productivityScore -= formData.mental_health_history === "Yes" && formData.seeks_treatment === "No" ? 10 : 0;
  productivityScore += formData.seeks_treatment === "Yes" ? 5 : 0;
  productivityScore += formData.employment_status === "Employed" ? 5 : 0;
  productivityScore = Math.max(0, Math.min(100, productivityScore));

  return {
    depression_score: Math.round(depressionScore * 10) / 10,
    anxiety_score: Math.round(anxietyScore * 10) / 10,
    social_support_score: Math.round(socialSupportScore * 10) / 10,
    productivity_score: Math.round(productivityScore * 10) / 10,
  };
}

function buildPayload(formData) {
  const scores = calculateScores(formData);
  return {
    age: Number(formData.age),
    gender: formData.gender,
    employment_status: formData.employment_status,
    work_environment: formData.work_environment,
    mental_health_history: formData.mental_health_history,
    seeks_treatment: formData.seeks_treatment,
    stress_level: Number(formData.stress_level),
    sleep_hours: Number(formData.sleep_hours),
    physical_activity_days: Number(formData.physical_activity_days),
    ...scores,
    external_id: formData.external_id.trim(),
    department: formData.department.trim(),
  };
}

function buildBurnoutPayload(formData) {
  return {
    gender: formData.burnout_gender,
    company_type: formData.company_type,
    wfh_setup_available: formData.wfh_setup_available,
    designation: Number(formData.designation),
    resource_allocation: Number(formData.resource_allocation),
    mental_fatigue_score: Number(formData.mental_fatigue_score),
    tenure_days: Number(formData.tenure_days),
  };
}

function buildRecoveryPayload(formData) {
  return {
    ...buildBurnoutPayload(formData),
    burn_rate: Number(formData.burn_rate),
    productivity_baseline: Number(formData.productivity_baseline),
  };
}

function Field({ label, children, hint }) {
  return (
    <label style={{ display: "block" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, marginBottom: 8 }}>
        <span style={{ fontSize: 12, letterSpacing: "0.08em", textTransform: "uppercase", color: C.textDim, fontWeight: 700 }}>{label}</span>
        {hint ? <span style={{ fontSize: 12, color: C.green, fontWeight: 700 }}>{hint}</span> : null}
      </div>
      {children}
    </label>
  );
}

export default function PredictionForm() {
  const [form, setForm] = useState(DEFAULT_FORM);
  const [selectedModel, setSelectedModel] = useState("mental");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [compareResult, setCompareResult] = useState(null);

  const scores = calculateScores(form);
  const payload = buildPayload(form);
  const burnoutPayload = buildBurnoutPayload(form);
  const recoveryPayload = buildRecoveryPayload(form);

  const updateField = (field, value) => {
    setForm(current => ({ ...current, [field]: value }));
  };

  const submitPrediction = async event => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setCompareResult(null);

    try {
      const endpointMap = {
        mental: "/api/predict",
        burnout: "/api/predict/burnout",
        recovery: "/api/predict/recovery",
      };
      const payloadMap = {
        mental: payload,
        burnout: burnoutPayload,
        recovery: recoveryPayload,
      };

      const response = await fetch(`${API_BASE}${endpointMap[selectedModel]}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payloadMap[selectedModel]),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || data.error || "Prediction request failed.");
      }

      if (selectedModel === "mental") {
        const assessmentSnapshot = {
          saved_at: new Date().toISOString(),
          payload,
          result: {
            risk_level: data.risk_level,
            risk_score: data.risk_score,
            latency_ms: data.latency_ms,
          },
        };
        localStorage.setItem("latest_mental_prediction", JSON.stringify(assessmentSnapshot));
      }

      setResult({ model: selectedModel, data });
    } catch (submitError) {
      setError(submitError.message || "Unable to reach the prediction API.");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  const runCompare = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    setCompareResult(null);

    try {
      const requests = [
        fetch(`${API_BASE}/api/predict`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }),
        fetch(`${API_BASE}/api/predict/burnout`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(burnoutPayload),
        }),
        fetch(`${API_BASE}/api/predict/recovery`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(recoveryPayload),
        }),
      ];

      const [mentalRes, burnoutRes, recoveryRes] = await Promise.all(requests);
      const [mentalData, burnoutData, recoveryData] = await Promise.all([
        mentalRes.json(),
        burnoutRes.json(),
        recoveryRes.json(),
      ]);

      if (!mentalRes.ok) throw new Error(mentalData.detail || "Mental health model failed.");
      if (!burnoutRes.ok) throw new Error(burnoutData.detail || "Burnout model failed.");
      if (!recoveryRes.ok) throw new Error(recoveryData.detail || "Recovery model failed.");

      setCompareResult({
        mental: mentalData,
        burnout: burnoutData,
        recovery: recoveryData,
      });
    } catch (compareError) {
      setError(compareError.message || "Unable to run comparison.");
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setForm(DEFAULT_FORM);
    setSelectedModel("mental");
    setError("");
    setResult(null);
    setCompareResult(null);
  };

  const selectStyle = {
    width: "100%",
    background: C.panelAlt,
    border: `1px solid ${C.border}`,
    borderRadius: 12,
    padding: "12px 14px",
    color: C.text,
    outline: "none",
    fontSize: 14,
  };

  const inputStyle = {
    width: "100%",
    background: C.panelAlt,
    border: `1px solid ${C.border}`,
    borderRadius: 12,
    padding: "12px 14px",
    color: C.text,
    outline: "none",
    fontSize: 14,
  };

  const cardStyle = {
    background: C.panel,
    border: `1px solid ${C.border}`,
    borderRadius: 20,
    padding: 22,
    boxShadow: "0 20px 60px rgba(0,0,0,0.24)",
  };

  const scoreRows = [
    { label: "Depression", value: `${scores.depression_score}/30`, color: C.red },
    { label: "Anxiety", value: `${scores.anxiety_score}/21`, color: C.yellow },
    { label: "Social support", value: `${scores.social_support_score}/100`, color: C.blue },
    { label: "Productivity", value: `${scores.productivity_score}/100`, color: C.green },
  ];

  const recommendationRows = result?.model === "mental" ? (result?.data?.recommendations || []) : [];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.3fr) minmax(320px, 0.7fr)", gap: 22, animation: "fadeUp 0.35s ease" }}>
      <form onSubmit={submitPrediction} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontSize: 26, fontWeight: 800, color: C.text, letterSpacing: "-0.03em", marginBottom: 6 }}>Model Prediction Intake</h1>
          <p style={{ color: C.textDim, fontSize: 13, lineHeight: 1.6 }}>This form sends the real features to the Django API and returns the trained model output.</p>
        </div>

        <div style={cardStyle}>
          <Field label="Prediction model">
            <select value={selectedModel} onChange={e => setSelectedModel(e.target.value)} style={selectStyle}>
              {MODEL_OPTIONS.map(option => <option key={option.id} value={option.id}>{option.label}</option>)}
            </select>
          </Field>
        </div>

        <div style={cardStyle}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 16 }}>
            <Field label="Age">
              <input type="number" min="16" max="100" value={form.age} onChange={e => updateField("age", Number(e.target.value))} style={inputStyle} />
            </Field>
            <Field label="Gender">
              <select value={form.gender} onChange={e => updateField("gender", e.target.value)} style={selectStyle}>
                {[
                  "Female",
                  "Male",
                  "Non-binary",
                  "Prefer not to say",
                ].map(option => <option key={option} value={option}>{option}</option>)}
              </select>
            </Field>
            <Field label="Employment status">
              <select value={form.employment_status} onChange={e => updateField("employment_status", e.target.value)} style={selectStyle}>
                {["Employed", "Student", "Self-employed", "Unemployed"].map(option => <option key={option} value={option}>{option}</option>)}
              </select>
            </Field>
            <Field label="Work environment">
              <select value={form.work_environment} onChange={e => updateField("work_environment", e.target.value)} style={selectStyle}>
                {["On-site", "Remote", "Hybrid"].map(option => <option key={option} value={option}>{option}</option>)}
              </select>
            </Field>
          </div>
        </div>

        {(selectedModel === "burnout" || selectedModel === "recovery") ? (
          <div style={cardStyle}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text, marginBottom: 14 }}>Burnout/Recovery Features</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 16 }}>
              <Field label="Model gender">
                <select value={form.burnout_gender} onChange={e => updateField("burnout_gender", e.target.value)} style={selectStyle}>
                  {[
                    "Female",
                    "Male",
                  ].map(option => <option key={option} value={option}>{option}</option>)}
                </select>
              </Field>
              <Field label="Company type">
                <select value={form.company_type} onChange={e => updateField("company_type", e.target.value)} style={selectStyle}>
                  {["Service", "Product"].map(option => <option key={option} value={option}>{option}</option>)}
                </select>
              </Field>
              <Field label="WFH setup">
                <select value={form.wfh_setup_available} onChange={e => updateField("wfh_setup_available", e.target.value)} style={selectStyle}>
                  {["Yes", "No"].map(option => <option key={option} value={option}>{option}</option>)}
                </select>
              </Field>
              <Field label="Designation" hint={`${form.designation}/5`}>
                <input type="range" min="0" max="5" step="0.1" value={form.designation} onChange={e => updateField("designation", Number.parseFloat(e.target.value))} style={{ width: "100%" }} />
              </Field>
              <Field label="Resource allocation" hint={`${form.resource_allocation}/10`}>
                <input type="range" min="0" max="10" step="0.1" value={form.resource_allocation} onChange={e => updateField("resource_allocation", Number.parseFloat(e.target.value))} style={{ width: "100%" }} />
              </Field>
              <Field label="Mental fatigue" hint={`${form.mental_fatigue_score}/10`}>
                <input type="range" min="0" max="10" step="0.1" value={form.mental_fatigue_score} onChange={e => updateField("mental_fatigue_score", Number.parseFloat(e.target.value))} style={{ width: "100%" }} />
              </Field>
              <Field label="Tenure days">
                <input type="number" min="0" max="10000" value={form.tenure_days} onChange={e => updateField("tenure_days", Number(e.target.value))} style={inputStyle} />
              </Field>
              {selectedModel === "recovery" ? (
                <>
                  <Field label="Burn rate" hint={`${form.burn_rate}`}>
                    <input type="range" min="0" max="1" step="0.01" value={form.burn_rate} onChange={e => updateField("burn_rate", Number.parseFloat(e.target.value))} style={{ width: "100%" }} />
                  </Field>
                  <Field label="Productivity baseline" hint={`${form.productivity_baseline}/100`}>
                    <input type="range" min="0" max="100" step="1" value={form.productivity_baseline} onChange={e => updateField("productivity_baseline", Number(e.target.value))} style={{ width: "100%" }} />
                  </Field>
                </>
              ) : null}
            </div>
          </div>
        ) : null}

        <div style={cardStyle}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 16 }}>
            <Field label="Mental health history">
              <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 8 }}>
                {["Yes", "No"].map(option => (
                  <button key={option} type="button" onClick={() => updateField("mental_health_history", option)} style={{
                    padding: "11px 12px",
                    borderRadius: 12,
                    border: `1px solid ${form.mental_health_history === option ? C.green : C.border}`,
                    background: form.mental_health_history === option ? C.greenPale : "transparent",
                    color: form.mental_health_history === option ? C.green : C.textMid,
                    fontWeight: 700,
                    cursor: "pointer",
                  }}>
                    {option}
                  </button>
                ))}
              </div>
            </Field>
            <Field label="Seeking treatment">
              <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 8 }}>
                {["Yes", "No"].map(option => (
                  <button key={option} type="button" onClick={() => updateField("seeks_treatment", option)} style={{
                    padding: "11px 12px",
                    borderRadius: 12,
                    border: `1px solid ${form.seeks_treatment === option ? C.green : C.border}`,
                    background: form.seeks_treatment === option ? C.greenPale : "transparent",
                    color: form.seeks_treatment === option ? C.green : C.textMid,
                    fontWeight: 700,
                    cursor: "pointer",
                  }}>
                    {option}
                  </button>
                ))}
              </div>
            </Field>
            <div style={{ gridColumn: "1 / -1" }}>
              <Field label="Stress level" hint={`${form.stress_level}/10`}>
                <input type="range" min="1" max="10" value={form.stress_level} onChange={e => updateField("stress_level", Number(e.target.value))} style={{ width: "100%" }} />
              </Field>
            </div>
            <Field label="Sleep hours" hint={`${form.sleep_hours}h`}>
              <input type="range" min="0" max="24" step="0.5" value={form.sleep_hours} onChange={e => updateField("sleep_hours", Number.parseFloat(e.target.value))} style={{ width: "100%" }} />
            </Field>
            <Field label="Physical activity days" hint={`${form.physical_activity_days} days`}>
              <input type="range" min="0" max="7" value={form.physical_activity_days} onChange={e => updateField("physical_activity_days", Number(e.target.value))} style={{ width: "100%" }} />
            </Field>
          </div>
        </div>

        <div style={cardStyle}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 16 }}>
            <Field label="External ID (optional)">
              <input type="text" value={form.external_id} onChange={e => updateField("external_id", e.target.value)} placeholder="user_123" style={inputStyle} />
            </Field>
            <Field label="Department (optional)">
              <input type="text" value={form.department} onChange={e => updateField("department", e.target.value)} placeholder="Engineering" style={inputStyle} />
            </Field>
          </div>
        </div>

        {error ? (
          <div style={{ ...cardStyle, borderColor: "rgba(248,113,113,0.35)" }}>
            <div style={{ color: C.red, fontWeight: 800, marginBottom: 4 }}>Prediction failed</div>
            <div style={{ color: C.textMid, fontSize: 13, lineHeight: 1.6 }}>{error}</div>
          </div>
        ) : null}

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
          <button type="submit" disabled={loading} style={{
            padding: "12px 22px",
            border: "none",
            borderRadius: 12,
            background: loading ? C.greenDark : C.green,
            color: "#052e16",
            fontWeight: 800,
            cursor: loading ? "wait" : "pointer",
            boxShadow: "0 10px 20px rgba(34,197,94,0.18)",
          }}>
            {loading ? "Running model..." : "Predict Risk"}
          </button>
          <button type="button" onClick={resetForm} style={{
            padding: "12px 22px",
            borderRadius: 12,
            border: `1px solid ${C.border}`,
            background: "transparent",
            color: C.textMid,
            fontWeight: 700,
            cursor: "pointer",
          }}>
            Reset
          </button>
          <button type="button" onClick={runCompare} disabled={loading} style={{
            padding: "12px 22px",
            borderRadius: 12,
            border: `1px solid ${C.borderStrong}`,
            background: "transparent",
            color: C.text,
            fontWeight: 700,
            cursor: loading ? "wait" : "pointer",
          }}>
            {loading ? "Comparing..." : "Compare All Models"}
          </button>
        </div>
      </form>

      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div style={cardStyle}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text, marginBottom: 14 }}>Score Preview</div>
          {scoreRows.map(item => (
            <div key={item.label} style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderBottom: `1px solid rgba(255,255,255,0.04)` }}>
              <span style={{ color: C.textDim, fontSize: 12 }}>{item.label}</span>
              <span style={{ color: item.color, fontSize: 12, fontFamily: "'JetBrains Mono', monospace", fontWeight: 700 }}>{item.value}</span>
            </div>
          ))}
        </div>

        {result ? (
          <div style={cardStyle}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text }}>Model Output</div>
              <div style={{
                padding: "4px 10px",
                borderRadius: 999,
                border: `1px solid ${
                  result.model === "mental"
                    ? (result.data.risk_level === "High" ? C.red : result.data.risk_level === "Medium" ? C.yellow : C.green)
                    : result.model === "burnout"
                      ? (result.data.burnout_level === "High" ? C.red : result.data.burnout_level === "Medium" ? C.yellow : C.green)
                      : (result.data.recovery_bucket === "slow" ? C.red : result.data.recovery_bucket === "medium" ? C.yellow : C.green)
                }`,
                color: result.model === "mental"
                  ? (result.data.risk_level === "High" ? C.red : result.data.risk_level === "Medium" ? C.yellow : C.green)
                  : result.model === "burnout"
                    ? (result.data.burnout_level === "High" ? C.red : result.data.burnout_level === "Medium" ? C.yellow : C.green)
                    : (result.data.recovery_bucket === "slow" ? C.red : result.data.recovery_bucket === "medium" ? C.yellow : C.green),
                fontSize: 10,
                fontWeight: 800,
                letterSpacing: "0.08em",
              }}>
                {result.model === "mental" ? result.data.risk_level.toUpperCase() : result.model === "burnout" ? result.data.burnout_level.toUpperCase() : result.data.recovery_bucket.toUpperCase()}
              </div>
            </div>
            <div style={{ color: C.textDim, fontSize: 12, marginBottom: 8 }}>{result.model === "recovery" ? "Recovery timeline" : "Risk score"}</div>
            <div style={{ fontFamily: "'Syne', sans-serif", fontSize: 34, fontWeight: 800, color: C.text, lineHeight: 1 }}>
              {result.model === "mental"
                ? `${Math.round(result.data.risk_score * 100)}%`
                : result.model === "burnout"
                  ? `${Math.round(result.data.burnout_score * 100)}%`
                  : `${result.data.recovery_days} days`}
            </div>
            <div style={{ marginTop: 12, fontSize: 12, color: C.textDim }}>
              Latency: <span style={{ color: C.green, fontFamily: "'JetBrains Mono', monospace", fontWeight: 700 }}>{result.data.latency_ms} ms</span>
            </div>
            {result.model === "mental" ? (
              <div style={{ marginTop: 16 }}>
                <div style={{ fontSize: 12, color: C.textDim, marginBottom: 10 }}>Probabilities</div>
                {Object.entries(result.data.probabilities || {}).map(([key, value]) => (
                  <div key={key} style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                    <span style={{ color: C.textMid, fontSize: 12, textTransform: "capitalize" }}>{key}</span>
                    <span style={{ color: C.text, fontSize: 12, fontFamily: "'JetBrains Mono', monospace" }}>{Math.round(value * 100)}%</span>
                  </div>
                ))}
              </div>
            ) : null}
            {result.model === "recovery" ? (
              <div style={{ marginTop: 16, fontSize: 12, color: C.textMid }}>
                Productivity baseline used: <span style={{ color: C.text, fontFamily: "'JetBrains Mono', monospace" }}>{result.data.productivity_baseline_used}</span>
              </div>
            ) : null}
          </div>
        ) : (
          <div style={cardStyle}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text, marginBottom: 10 }}>How it works</div>
            <div style={{ color: C.textMid, fontSize: 13, lineHeight: 1.7 }}>
              The browser calculates the four derived scores, sends the full 13-feature payload to <span style={{ color: C.green, fontFamily: "'JetBrains Mono', monospace" }}>{API_BASE}/api/predict</span>, and the Django backend returns the model prediction plus recommendations.
            </div>
          </div>
        )}

        {recommendationRows.length ? (
          <div style={cardStyle}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text, marginBottom: 12 }}>Recommendations</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {recommendationRows.map((rec, index) => (
                <div key={`${rec.category}-${index}`} style={{ padding: 12, borderRadius: 14, background: C.panelAlt, border: `1px solid ${C.border}` }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 12, marginBottom: 6 }}>
                    <span style={{ color: C.text, fontSize: 12, fontWeight: 700, textTransform: "capitalize" }}>{rec.category.replace(/_/g, " ")}</span>
                    <span style={{ color: rec.priority === "critical" ? C.red : rec.priority === "high" ? C.yellow : C.blue, fontSize: 10, fontWeight: 800, letterSpacing: "0.08em" }}>{rec.priority.toUpperCase()}</span>
                  </div>
                  <div style={{ color: C.textMid, fontSize: 12, lineHeight: 1.6 }}>{rec.message}</div>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        {compareResult ? (
          <div style={cardStyle}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text, marginBottom: 12 }}>Compare Models</div>
            <div style={{ display: "grid", gap: 10 }}>
              <div style={{ padding: 12, borderRadius: 12, border: `1px solid ${C.border}`, background: C.panelAlt }}>
                <div style={{ color: C.textDim, fontSize: 11, marginBottom: 4 }}>Mental Health</div>
                <div style={{ color: C.text, fontWeight: 700, fontSize: 13 }}>{compareResult.mental.risk_level} ({Math.round(compareResult.mental.risk_score * 100)}%)</div>
              </div>
              <div style={{ padding: 12, borderRadius: 12, border: `1px solid ${C.border}`, background: C.panelAlt }}>
                <div style={{ color: C.textDim, fontSize: 11, marginBottom: 4 }}>Burnout</div>
                <div style={{ color: C.text, fontWeight: 700, fontSize: 13 }}>{compareResult.burnout.burnout_level} ({Math.round(compareResult.burnout.burnout_score * 100)}%)</div>
              </div>
              <div style={{ padding: 12, borderRadius: 12, border: `1px solid ${C.border}`, background: C.panelAlt }}>
                <div style={{ color: C.textDim, fontSize: 11, marginBottom: 4 }}>Recovery</div>
                <div style={{ color: C.text, fontWeight: 700, fontSize: 13 }}>{compareResult.recovery.recovery_days} days ({compareResult.recovery.recovery_bucket})</div>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
