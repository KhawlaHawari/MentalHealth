import { useState } from "react";
import { loginAccount, registerAccount } from "./authApi.js";

const C = {
  bg: "#050e07",
  surface: "#0a1a0d",
  surfaceAlt: "#0d2010",
  border: "rgba(34,197,94,0.12)",
  borderMid: "rgba(34,197,94,0.2)",
  green: "#22c55e",
  text: "#f0fdf4",
  textMid: "rgba(240,253,244,0.72)",
  textDim: "rgba(240,253,244,0.42)",
};

function Field({ label, children, hint }) {
  return (
    <label style={{ display: "block" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 10, marginBottom: 7 }}>
        <span style={{ fontSize: 11, letterSpacing: "0.08em", textTransform: "uppercase", color: C.textDim, fontWeight: 700 }}>{label}</span>
        {hint ? <span style={{ fontSize: 11, color: C.green, fontWeight: 700 }}>{hint}</span> : null}
      </div>
      {children}
    </label>
  );
}

export default function AuthPortal({ onAuth }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("student");
  const [organizationName, setOrganizationName] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async event => {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const payload = { email: email.trim().toLowerCase(), password };
      const result = mode === "login"
        ? await loginAccount(payload)
        : await registerAccount({ ...payload, role, organization_name: organizationName.trim() });
      onAuth(result);
    } catch (submitError) {
      setError(submitError.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  const inputStyle = {
    width: "100%",
    background: C.surfaceAlt,
    border: `1px solid ${C.border}`,
    borderRadius: 12,
    padding: "12px 14px",
    color: C.text,
    outline: "none",
    fontSize: 14,
  };

  return (
    <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: 24, background: `radial-gradient(circle at top, rgba(34,197,94,0.12), transparent 35%), ${C.bg}` }}>
      <div style={{ width: "min(1040px, 100%)", display: "grid", gridTemplateColumns: "minmax(0, 1fr) minmax(320px, 0.85fr)", gap: 20, alignItems: "stretch" }}>
        <div style={{ background: "linear-gradient(180deg, rgba(10,26,13,0.95), rgba(6,14,7,0.95))", border: `1px solid ${C.border}`, borderRadius: 24, padding: 28, boxShadow: "0 24px 80px rgba(0,0,0,0.35)" }}>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 8, background: "rgba(34,197,94,0.12)", border: `1px solid ${C.borderMid}`, borderRadius: 999, padding: "6px 12px", color: C.green, fontSize: 11, fontWeight: 700, letterSpacing: "0.08em", fontFamily: "'JetBrains Mono', monospace" }}>
            HEALTHAI ACCESS
          </div>
          <h1 style={{ marginTop: 18, fontFamily: "'Syne', sans-serif", fontSize: 40, lineHeight: 1.02, color: C.text, letterSpacing: "-0.04em", maxWidth: 560 }}>
            One account for students. One account for HR teams.
          </h1>
          <p style={{ marginTop: 14, maxWidth: 600, color: C.textMid, fontSize: 15, lineHeight: 1.7 }}>
            Register once, keep the role in the database, and show the right experience after login. Students only see the mental-health tools. HR users see the full dashboard and employee analytics.
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 14, marginTop: 26 }}>
            {[
              ["Student", "Check-in, AI wellness support, and personal analysis."],
              ["HR", "Dashboard, alerts, reports, and team-level trends."],
              ["Secure", "Token login with the role saved in the database."],
            ].map(([title, text]) => (
              <div key={title} style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 18, padding: 16 }}>
                <div style={{ fontFamily: "'Syne', sans-serif", color: C.text, fontWeight: 700, marginBottom: 6 }}>{title}</div>
                <div style={{ fontSize: 13, color: C.textDim, lineHeight: 1.55 }}>{text}</div>
              </div>
            ))}
          </div>
        </div>

        <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 24, padding: 24, boxShadow: "0 24px 80px rgba(0,0,0,0.3)" }}>
          <div style={{ display: "flex", gap: 10, marginBottom: 20 }}>
            {[
              ["login", "Login"],
              ["register", "Create account"],
            ].map(([value, label]) => (
              <button key={value} type="button" onClick={() => setMode(value)} style={{ flex: 1, padding: "11px 14px", borderRadius: 12, border: `1px solid ${mode === value ? C.green : C.border}`, background: mode === value ? "rgba(34,197,94,0.12)" : "transparent", color: mode === value ? C.green : C.textMid, fontWeight: 700, cursor: "pointer" }}>
                {label}
              </button>
            ))}
          </div>

          <form onSubmit={submit} style={{ display: "grid", gap: 16 }}>
            <Field label="Email address">
              <input value={email} onChange={e => setEmail(e.target.value)} type="email" placeholder="name@example.com" style={inputStyle} />
            </Field>

            <Field label="Password" hint={mode === "register" ? "8+ chars" : undefined}>
              <input value={password} onChange={e => setPassword(e.target.value)} type="password" placeholder="••••••••" style={inputStyle} />
            </Field>

            {mode === "register" ? (
              <>
                <Field label="Account type">
                  <select value={role} onChange={e => setRole(e.target.value)} style={inputStyle}>
                    <option value="student">Student</option>
                    <option value="hr">HR / Company admin</option>
                  </select>
                </Field>
                <Field label="Organization name" hint={role === "hr" ? "Required" : "Optional"}>
                  <input value={organizationName} onChange={e => setOrganizationName(e.target.value)} type="text" placeholder="Company or institution" style={inputStyle} />
                </Field>
              </>
            ) : null}

            {error ? (
              <div style={{ border: "1px solid rgba(248,113,113,0.3)", background: "rgba(248,113,113,0.08)", borderRadius: 12, padding: "10px 12px", color: "#fca5a5", fontSize: 13, lineHeight: 1.5 }}>
                {error}
              </div>
            ) : null}

            <button type="submit" disabled={loading} style={{ marginTop: 4, padding: "13px 16px", borderRadius: 14, border: "none", background: loading ? "rgba(34,197,94,0.55)" : C.green, color: "#052e16", fontWeight: 800, fontSize: 14, cursor: loading ? "not-allowed" : "pointer", boxShadow: "0 0 18px rgba(34,197,94,0.35)" }}>
              {loading ? "Please wait..." : mode === "login" ? "Login" : "Create account"}
            </button>
          </form>

          <div style={{ marginTop: 18, padding: 16, borderRadius: 16, background: "rgba(255,255,255,0.02)", border: `1px solid ${C.border}` }}>
            <div style={{ fontSize: 12, color: C.textMid, lineHeight: 1.65 }}>
              <strong style={{ color: C.text }}>Student:</strong> gets the wellness chat and personal intake.
              <br />
              <strong style={{ color: C.text }}>HR:</strong> gets the dashboard, BI report, alerts, and analytics views.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}