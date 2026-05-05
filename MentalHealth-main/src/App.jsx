import { useState, useRef, useEffect, useCallback } from "react";
import { LineChart, Line, AreaChart, Area, BarChart, Bar, RadarChart, Radar, PolarGrid, PolarAngleAxis, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import ModelPredictionForm from "./PredictionForm.jsx";
import AuthPortal from "./AuthPortal.jsx";
import { clearAuthSession, fetchCurrentUser, loadAuthSession, logoutAccount, saveAuthSession } from "./authApi.js";

const POWER_BI_URL = import.meta.env.VITE_POWER_BI_URL || "";
const LAST_PAGE_STORAGE_KEY = "healthai_last_page_by_role";

function getAllowedPagesForRole(role) {
  return role === "student"
    ? ["ai", "form"]
    : ["dashboard", "ai", "form", "bi", "reports", "alerts", "settings"];
}

function getDefaultPageForRole(role) {
  return role === "student" ? "ai" : "dashboard";
}

function loadLastPageForRole(role) {
  try {
    const raw = localStorage.getItem(LAST_PAGE_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    const page = parsed?.[role];
    return typeof page === "string" ? page : null;
  } catch {
    return null;
  }
}

function saveLastPageForRole(role, page) {
  try {
    const raw = localStorage.getItem(LAST_PAGE_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    parsed[role] = page;
    localStorage.setItem(LAST_PAGE_STORAGE_KEY, JSON.stringify(parsed));
  } catch {
    // Ignore storage failures in private/incognito contexts.
  }
}

/* ═══════════════════════════════════════════════
   DESIGN TOKENS
═══════════════════════════════════════════════ */
const C = {
  bg: "#050e07",
  surface: "#0a1a0d",
  surfaceAlt: "#0d2010",
  border: "rgba(34,197,94,0.12)",
  borderMid: "rgba(34,197,94,0.2)",
  green: "#22c55e",
  greenDim: "#16a34a",
  greenGlow: "rgba(34,197,94,0.25)",
  greenPale: "rgba(34,197,94,0.07)",
  text: "#f0fdf4",
  textMid: "rgba(240,253,244,0.6)",
  textDim: "rgba(240,253,244,0.3)",
  yellow: "#fbbf24",
  red: "#f87171",
  blue: "#60a5fa",
  purple: "#a78bfa",
};

/* ═══════════════════════════════════════════════
   GLOBAL CSS
═══════════════════════════════════════════════ */
const GLOBAL_CSS = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Figtree:wght@300;400;500;600&display=swap');
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  html, body, #root { height: 100%; }
  body { background: ${C.bg}; font-family: 'Figtree', sans-serif; color: ${C.text}; overflow: hidden; }
  ::-webkit-scrollbar { width: 4px; height: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: rgba(34,197,94,0.25); border-radius: 99px; }
  input, textarea, select { font-family: 'Figtree', sans-serif; }
  input::placeholder, textarea::placeholder { color: ${C.textDim}; }
  button { font-family: 'Figtree', sans-serif; }
  @keyframes pulse-dot { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.45;transform:scale(.85)} }
  @keyframes fadeUp { from{opacity:0;transform:translateY(18px)} to{opacity:1;transform:translateY(0)} }
  @keyframes slideIn { from{opacity:0;transform:translateX(-12px)} to{opacity:1;transform:translateX(0)} }
  @keyframes shimmer { 0%{transform:translateX(-100%)} 100%{transform:translateX(200%)} }
  @keyframes glow-pulse { 0%,100%{box-shadow:0 0 12px rgba(34,197,94,0.3)} 50%{box-shadow:0 0 24px rgba(34,197,94,0.6)} }
  @keyframes spin { to { transform: rotate(360deg); } }
  .nav-link { transition: all 0.18s ease; }
  .nav-link:hover { background: rgba(34,197,94,0.08) !important; color: ${C.green} !important; }
  .card-hover { transition: transform 0.2s ease, border-color 0.2s ease; }
  .card-hover:hover { transform: translateY(-2px); border-color: rgba(34,197,94,0.28) !important; }
  .btn-primary:hover { background: #16a34a !important; box-shadow: 0 0 20px rgba(34,197,94,0.5) !important; }
  .btn-ghost:hover { background: rgba(34,197,94,0.1) !important; border-color: rgba(34,197,94,0.3) !important; }
  .form-input:focus { outline: none; border-color: rgba(34,197,94,0.5) !important; box-shadow: 0 0 0 3px rgba(34,197,94,0.08) !important; }
  .radio-opt:hover { border-color: rgba(34,197,94,0.4) !important; background: rgba(34,197,94,0.05) !important; }
  .range-input { -webkit-appearance: none; appearance: none; height: 4px; border-radius: 99px; outline: none; cursor: pointer; }
  .range-input::-webkit-slider-thumb { -webkit-appearance: none; width: 16px; height: 16px; border-radius: 50%; background: ${C.green}; cursor: pointer; box-shadow: 0 0 8px rgba(34,197,94,0.5); }
  .send-btn:hover { transform: scale(1.05); }
`;

/* ═══════════════════════════════════════════════
   ICON LIBRARY
═══════════════════════════════════════════════ */
const PATHS = {
  brain: <><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 1.98-3A2.5 2.5 0 0 1 9.5 2Z"/><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-1.98-3A2.5 2.5 0 0 0 14.5 2Z"/></>,
  layoutDash: <><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></>,
  chatBubble: <><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></>,
  clipboardForm: <><path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><rect x="9" y="3" width="6" height="4" rx="1"/><line x1="9" y1="12" x2="15" y2="12"/><line x1="9" y1="16" x2="13" y2="16"/></>,
  barChart: <><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></>,
  bell: <><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></>,
  settings: <><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></>,
  send: <><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></>,
  trending: <><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></>,
  users: <><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></>,
  shield: <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>,
  alert: <><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></>,
  check: <polyline points="20 6 9 17 4 12"/>,
  x: <><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></>,
  download: <><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></>,
  eye: <><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></>,
  lock: <><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></>,
  activity: <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>,
  zap: <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>,
  logOut: <><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></>,
  grad: <><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></>,
  refresh: <><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></>,
  chevRight: <polyline points="9 18 15 12 9 6"/>,
};
function Icon({ name, size = 18, color = "currentColor", sw = 1.6 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0 }}>
      {PATHS[name]}
    </svg>
  );
}

/* ═══════════════════════════════════════════════
   SHARED COMPONENTS
═══════════════════════════════════════════════ */
function Card({ children, style, className = "card-hover" }) {
  return (
    <div className={className} style={{
      background: C.surface, border: `1px solid ${C.border}`,
      borderRadius: 16, ...style,
    }}>
      {children}
    </div>
  );
}

function Badge({ children, color = "green", style }) {
  const colors = {
    green: { bg: "rgba(34,197,94,0.12)", text: C.green, border: "rgba(34,197,94,0.25)" },
    red: { bg: "rgba(248,113,113,0.12)", text: C.red, border: "rgba(248,113,113,0.25)" },
    yellow: { bg: "rgba(251,191,36,0.12)", text: C.yellow, border: "rgba(251,191,36,0.25)" },
    blue: { bg: "rgba(96,165,250,0.12)", text: C.blue, border: "rgba(96,165,250,0.25)" },
    gray: { bg: "rgba(255,255,255,0.06)", text: C.textMid, border: "rgba(255,255,255,0.12)" },
  };
  const c = colors[color];
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 5, background: c.bg, border: `1px solid ${c.border}`, borderRadius: 99, padding: "3px 10px", fontSize: 10, fontWeight: 700, color: c.text, letterSpacing: "0.08em", fontFamily: "'JetBrains Mono', monospace", ...style }}>
      {children}
    </span>
  );
}

function LiveDot() {
  return <div style={{ width: 7, height: 7, borderRadius: "50%", background: C.green, animation: "pulse-dot 2s infinite", flexShrink: 0 }} />;
}

function StatCard({ label, value, sub, icon, color = C.green, trend, sparkData, delay = 0 }) {
  const [shown, setShown] = useState(false);
  useEffect(() => { const t = setTimeout(() => setShown(true), delay); return () => clearTimeout(t); }, [delay]);

  return (
    <Card style={{ padding: "22px 24px", animation: `fadeUp 0.5s ease ${delay}ms both`, overflow: "hidden", position: "relative" }}>
      <div style={{ position: "absolute", top: 0, right: 0, width: 100, height: 100, background: `radial-gradient(circle at 80% 20%, ${color}18 0%, transparent 60%)`, pointerEvents: "none" }} />
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
        <div style={{ width: 40, height: 40, borderRadius: 12, background: `${color}18`, display: "flex", alignItems: "center", justifyContent: "center", color }}>
          <Icon name={icon} size={19} color={color} />
        </div>
        {sparkData && (
          <svg width={80} height={32} viewBox={`0 0 80 32`}>
            <polyline points={sparkData.map((v, i) => `${(i / (sparkData.length - 1)) * 80},${32 - (v / Math.max(...sparkData)) * 28}`).join(" ")}
              fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" opacity="0.8" />
          </svg>
        )}
      </div>
      <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 30, color: C.text, letterSpacing: "-0.03em", lineHeight: 1 }}>{value}</div>
      <div style={{ marginTop: 6, fontSize: 12, color: C.textDim, fontWeight: 300 }}>{label}</div>
      {sub && <div style={{ marginTop: 5, fontSize: 11, color: trend === "up" ? C.red : C.green, fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>{sub}</div>}
    </Card>
  );
}

function ProgressBar({ label, value, color, subLabel, delay = 0 }) {
  const [w, setW] = useState(0);
  useEffect(() => { const t = setTimeout(() => setW(value), delay + 300); return () => clearTimeout(t); }, [value, delay]);
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 7 }}>
        <span style={{ fontSize: 13, color: C.textMid, fontWeight: 500 }}>{label}</span>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          {subLabel && <span style={{ fontSize: 11, color: C.textDim }}>{subLabel}</span>}
          <span style={{ fontSize: 12, color, fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>{value}%</span>
        </div>
      </div>
      <div style={{ height: 5, background: "rgba(255,255,255,0.06)", borderRadius: 99 }}>
        <div style={{ height: "100%", width: `${w}%`, background: color, borderRadius: 99, transition: "width 1.2s cubic-bezier(.4,0,.2,1)", boxShadow: `0 0 8px ${color}66` }} />
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   DATA
═══════════════════════════════════════════════ */
const burnoutTrend = [
  { month: "Aug", burnout: 42, stress: 55, engagement: 68 },
  { month: "Sep", burnout: 38, stress: 52, engagement: 71 },
  { month: "Oct", burnout: 45, stress: 58, engagement: 65 },
  { month: "Nov", burnout: 50, stress: 63, engagement: 60 },
  { month: "Dec", burnout: 48, stress: 60, engagement: 62 },
  { month: "Jan", burnout: 44, stress: 56, engagement: 67 },
  { month: "Feb", burnout: 34, stress: 47, engagement: 74 },
];

const deptRisk = [
  { dept: "Engineering", risk: 84, change: "+18%", color: C.red, count: 42 },
  { dept: "Nursing & Health", risk: 62, change: "+5%", color: C.yellow, count: 38 },
  { dept: "Architecture", risk: 45, change: "-2%", color: "#60a5fa", count: 29 },
  { dept: "Marketing", risk: 38, change: "+1%", color: C.yellow, count: 24 },
  { dept: "Finance", risk: 30, change: "-8%", color: C.green, count: 51 },
  { dept: "HR", risk: 22, change: "-12%", color: C.green, count: 17 },
];

const radarData = [
  { subject: "Workload", A: 82 }, { subject: "Social", A: 55 },
  { subject: "Autonomy", A: 68 }, { subject: "Recognition", A: 40 },
  { subject: "Sleep", A: 45 }, { subject: "Balance", A: 38 },
];

const alertsData = [
  { id: 1, severity: "critical", dept: "Engineering", msg: "3 members crossed critical threshold (>80% burnout score)", time: "2h ago", read: false },
  { id: 2, severity: "high", dept: "Nursing & Health", msg: "Overtime hours increased 34% this week — intervention recommended", time: "4h ago", read: false },
  { id: 3, severity: "medium", dept: "Architecture", msg: "Student ETU-0047 missed 3 check-ins consecutively", time: "1d ago", read: true },
  { id: 4, severity: "low", dept: "Finance", msg: "Weekly check-in completion: 94% — above target", time: "2d ago", read: true },
  { id: 5, severity: "critical", dept: "Students", msg: "Academic performance drop detected for 12 students in CS faculty", time: "3d ago", read: false },
];

const studentData = [
  { name: "ETU-0047", faculty: "Computer Science L3", risk: "Critical", score: 91, absences: 8, gpa: 2.1, color: C.red },
  { name: "ETU-0129", faculty: "Economics M1", risk: "High", score: 74, absences: 5, gpa: 2.6, color: C.yellow },
  { name: "ETU-0231", faculty: "Psychology L2", risk: "High", score: 68, absences: 4, gpa: 2.8, color: C.yellow },
  { name: "ETU-0388", faculty: "Law M2", risk: "Medium", score: 51, absences: 2, gpa: 3.2, color: "#60a5fa" },
  { name: "ETU-0512", faculty: "Medicine L4", risk: "Low", score: 28, absences: 1, gpa: 3.8, color: C.green },
];

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

function downloadBlob(filename, blob) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function downloadTextFile(filename, content, mimeType = "text/plain;charset=utf-8") {
  const blob = new Blob([content], { type: mimeType });
  downloadBlob(filename, blob);
}

/* ═══════════════════════════════════════════════
   PAGE: DASHBOARD
═══════════════════════════════════════════════ */
function Dashboard() {
  const [exportStatus, setExportStatus] = useState("");

  const handleExportDashboard = () => {
    const snapshot = {
      exported_at: new Date().toISOString(),
      kpis: {
        employees_monitored: 1284,
        avg_burnout_score_percent: 34,
        students_at_risk: 47,
        interventions_success_percent: 89,
      },
      burnout_trend: burnoutTrend,
      department_risk: deptRisk,
      student_risk_table: studentData,
    };
    const stamp = new Date().toISOString().slice(0, 19).replace(/[T:]/g, "-");
    downloadTextFile(
      `dashboard_snapshot_${stamp}.json`,
      JSON.stringify(snapshot, null, 2),
      "application/json;charset=utf-8"
    );
    setExportStatus("Dashboard snapshot downloaded.");
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24, animation: "fadeUp 0.4s ease" }}>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <LiveDot />
            <span style={{ fontSize: 11, color: C.green, fontWeight: 700, letterSpacing: "0.1em", fontFamily: "'JetBrains Mono', monospace" }}>LIVE PREDICTIVE ANALYSIS</span>
          </div>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 28, color: C.text, letterSpacing: "-0.03em" }}>
            Wellbeing Intelligence Dashboard
          </h1>
          <p style={{ color: C.textDim, fontSize: 13, marginTop: 4, fontWeight: 300 }}>
            Real-time burnout prediction & mental health monitoring across departments
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button className="btn-ghost" style={{ display: "flex", alignItems: "center", gap: 7, background: "transparent", border: `1px solid ${C.border}`, borderRadius: 10, padding: "9px 16px", cursor: "pointer", fontSize: 13, color: C.textMid, transition: "all 0.15s" }}>
            <Icon name="refresh" size={14} color={C.textMid} /> Refresh
          </button>
          <button
            onClick={handleExportDashboard}
            className="btn-ghost"
            style={{ display: "flex", alignItems: "center", gap: 7, background: "transparent", border: `1px solid ${C.border}`, borderRadius: 10, padding: "9px 16px", cursor: "pointer", fontSize: 13, color: C.textMid, transition: "all 0.15s" }}
          >
            <Icon name="download" size={14} color={C.textMid} /> Export
          </button>
        </div>
      </div>

      {exportStatus ? (
        <Card style={{ padding: "10px 14px", borderColor: C.borderMid }}>
          <div style={{ fontSize: 12, color: C.textMid }}>{exportStatus}</div>
        </Card>
      ) : null}

      {/* KPI Row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
        <StatCard label="Employees Monitored" value="1,284" sub="↑ 47 this month" icon="users" color={C.green} sparkData={[60, 70, 65, 80, 75, 88, 92]} delay={0} />
        <StatCard label="Avg. Burnout Score" value="34%" sub="↓ 8% vs last month" icon="activity" color={C.yellow} sparkData={[45, 42, 40, 44, 50, 42, 34]} delay={60} trend="down" />
        <StatCard label="Students at Risk" value="47" sub="↑ 3 new this week" icon="alert" color={C.red} sparkData={[30, 38, 42, 50, 55, 49, 47]} delay={120} trend="up" />
        <StatCard label="Interventions Successful" value="89%" sub="↑ 4% vs target" icon="zap" color={C.blue} sparkData={[70, 74, 78, 80, 83, 86, 89]} delay={180} />
      </div>

      {/* Main charts row */}
      <div style={{ display: "grid", gridTemplateColumns: "1.5fr 1fr", gap: 20 }}>
        {/* Trend Chart */}
        <Card style={{ padding: "24px", animation: "fadeUp 0.5s ease 200ms both" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
            <div>
              <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text }}>Wellbeing Trends</div>
              <div style={{ fontSize: 11, color: C.textDim, marginTop: 2 }}>7-month rolling average</div>
            </div>
            <div style={{ display: "flex", gap: 16 }}>
              {[{ label: "Burnout", color: C.red }, { label: "Stress", color: C.yellow }, { label: "Engagement", color: C.green }].map(l => (
                <div key={l.label} style={{ display: "flex", alignItems: "center", gap: 5 }}>
                  <div style={{ width: 20, height: 2, background: l.color, borderRadius: 99 }} />
                  <span style={{ fontSize: 11, color: C.textDim }}>{l.label}</span>
                </div>
              ))}
            </div>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={burnoutTrend} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
              <defs>
                <linearGradient id="gBurn" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={C.red} stopOpacity={0.15} /><stop offset="95%" stopColor={C.red} stopOpacity={0} />
                </linearGradient>
                <linearGradient id="gEng" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={C.green} stopOpacity={0.12} /><stop offset="95%" stopColor={C.green} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
              <XAxis dataKey="month" tick={{ fill: C.textDim, fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: C.textDim, fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: "#0d2010", border: `1px solid ${C.borderMid}`, borderRadius: 10, fontSize: 12, color: C.text }} />
              <Area type="monotone" dataKey="burnout" stroke={C.red} strokeWidth={2} fill="url(#gBurn)" dot={false} />
              <Area type="monotone" dataKey="stress" stroke={C.yellow} strokeWidth={2} fill="none" dot={false} strokeDasharray="4 2" />
              <Area type="monotone" dataKey="engagement" stroke={C.green} strokeWidth={2} fill="url(#gEng)" dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        {/* Radar chart */}
        <Card style={{ padding: "24px", animation: "fadeUp 0.5s ease 240ms both" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text, marginBottom: 4 }}>Burnout Dimensions</div>
          <div style={{ fontSize: 11, color: C.textDim, marginBottom: 16 }}>Engineering dept — high-risk profile</div>
          <ResponsiveContainer width="100%" height={200}>
            <RadarChart data={radarData} margin={{ top: 0, right: 10, bottom: 0, left: 10 }}>
              <PolarGrid stroke="rgba(255,255,255,0.06)" />
              <PolarAngleAxis dataKey="subject" tick={{ fill: C.textDim, fontSize: 10 }} />
              <Radar name="Score" dataKey="A" stroke={C.red} fill={C.red} fillOpacity={0.15} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Department risk + Student table */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1.4fr", gap: 20 }}>
        {/* Dept Risk */}
        <Card style={{ padding: "24px", animation: "fadeUp 0.5s ease 280ms both" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text, marginBottom: 18 }}>Department Risk Index</div>
          {deptRisk.map((d, i) => (
            <ProgressBar key={d.dept} label={d.dept} value={d.risk} color={d.color} subLabel={`${d.count} staff · ${d.change}`} delay={i * 60} />
          ))}
        </Card>

        {/* Students at Risk */}
        <Card style={{ padding: "24px", animation: "fadeUp 0.5s ease 300ms both" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18 }}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text }}>Students at Risk</div>
            <Badge color="red">47 Active Alerts</Badge>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1.5fr 1.2fr 0.7fr 0.7fr auto", gap: "0 8px", marginBottom: 10, padding: "0 0 8px", borderBottom: `1px solid ${C.border}` }}>
            {["ID / Faculty", "Risk Level", "Score", "Absences", "GPA"].map(h => (
              <span key={h} style={{ fontSize: 10, color: C.textDim, fontWeight: 700, letterSpacing: "0.06em", fontFamily: "'JetBrains Mono', monospace" }}>{h}</span>
            ))}
          </div>
          {studentData.map((s, i) => (
            <div key={s.name} style={{ display: "grid", gridTemplateColumns: "1.5fr 1.2fr 0.7fr 0.7fr auto", gap: "0 8px", alignItems: "center", padding: "11px 0", borderBottom: i < studentData.length - 1 ? `1px solid rgba(255,255,255,0.04)` : "none" }}>
              <div>
                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 12, color: C.text }}>{s.name}</div>
                <div style={{ fontSize: 11, color: C.textDim, marginTop: 1 }}>{s.faculty}</div>
              </div>
              <Badge color={s.risk === "Critical" ? "red" : s.risk === "High" ? "yellow" : s.risk === "Medium" ? "blue" : "green"}>{s.risk}</Badge>
              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 12, color: s.color, fontWeight: 700 }}>{s.score}%</span>
              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 12, color: C.textMid }}>{s.absences}</span>
              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 12, color: s.gpa < 2.5 ? C.red : s.gpa < 3.0 ? C.yellow : C.green }}>{s.gpa}</span>
            </div>
          ))}
        </Card>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   PAGE: AI ASSISTANT
═══════════════════════════════════════════════ */
function AIAssistant() {
  const readLatestAssessment = () => {
    try {
      const raw = localStorage.getItem("latest_mental_prediction");
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (!parsed?.result?.risk_level) return null;
      return parsed;
    } catch {
      return null;
    }
  };

  const [messages, setMessages] = useState([
    { role: "assistant", text: "Hello! I'm your AI Wellness Analyst. I'm currently monitoring burnout indicators across **12 departments** and tracking **1,284 employees**.\n\nI can help you:\n• Analyze department risk scores\n• Identify at-risk employees or students\n• Generate intervention recommendations\n• Explain prediction model outputs\n• Draft wellness reports\n\nHow can I assist you today?" },
  ]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [chatError, setChatError] = useState("");
  const [chatLanguage, setChatLanguage] = useState("en");
  const [crisisBannerVisible, setCrisisBannerVisible] = useState(false);
  const [history, setHistory] = useState([]);
  const [latestAssessment, setLatestAssessment] = useState(readLatestAssessment);
  const [providerUsed, setProviderUsed] = useState("huggingface");
  const [preferredLLM] = useState("huggingface");
  const bottomRef = useRef();
  const inputRef = useRef();

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, typing]);

  useEffect(() => {
    const refreshAssessment = () => setLatestAssessment(readLatestAssessment());
    window.addEventListener("focus", refreshAssessment);
    return () => window.removeEventListener("focus", refreshAssessment);
  }, []);

  const detectLanguage = (text) => {
    const lower = ` ${String(text || "").toLowerCase()} `;
    const frenchHints = [
      " bonjour ", " merci ", " je ", " me ", " moi ", " avec ", " pour ", " parce ",
      " stress ", " angoiss", " anxieux", " triste", " travail ", " etude", " étude", " aider",
    ];
    const score = frenchHints.reduce((acc, token) => acc + (lower.includes(token) ? 1 : 0), 0);
    return score >= 2 ? "fr" : "en";
  };

  const detectCrisisIntent = (text) => {
    const lower = String(text || "").toLowerCase();
    const terms = [
      "suicide", "kill myself", "end my life", "self harm", "self-harm", "hurt myself", "want to die",
      "i can't go on", "no reason to live", "je veux mourir", "me suicider", "suicidaire",
      "je vais en finir", "me faire du mal", "plus envie de vivre", "je ne peux plus",
    ];
    return terms.some(term => lower.includes(term));
  };

  const getCrisisResources = () => {
    const locale = String((typeof navigator !== "undefined" ? navigator.language : "en") || "en").toLowerCase();

    if (locale.startsWith("fr")) {
      return {
        region: "France / Francophone",
        resources: [
          { label: "Urgences europe", detail: "112", href: "tel:112" },
          { label: "Suicide Ecoute (France)", detail: "3114", href: "tel:3114" },
          { label: "SOS Amitie", detail: "sos-amitie.com", href: "https://www.sos-amitie.com/" },
          { label: "Trouver une ligne locale", detail: "findahelpline.com", href: "https://findahelpline.com/" },
        ],
      };
    }

    if (locale === "en-us" || locale.startsWith("en-us")) {
      return {
        region: "United States",
        resources: [
          { label: "Emergency", detail: "911", href: "tel:911" },
          { label: "988 Suicide and Crisis Lifeline", detail: "Call or text 988", href: "tel:988" },
          { label: "988 Chat", detail: "988lifeline.org/chat", href: "https://988lifeline.org/chat/" },
          { label: "Find local support", detail: "findahelpline.com", href: "https://findahelpline.com/" },
        ],
      };
    }

    if (locale === "en-gb" || locale.startsWith("en-gb")) {
      return {
        region: "United Kingdom",
        resources: [
          { label: "Emergency", detail: "999", href: "tel:999" },
          { label: "Samaritans", detail: "116 123", href: "tel:116123" },
          { label: "NHS urgent mental health help", detail: "nhs.uk", href: "https://www.nhs.uk/nhs-services/mental-health-services/where-to-get-urgent-help-for-mental-health/" },
          { label: "Find local support", detail: "findahelpline.com", href: "https://findahelpline.com/" },
        ],
      };
    }

    return {
      region: "International",
      resources: [
        { label: "Emergency", detail: "112", href: "tel:112" },
        { label: "Find local crisis line", detail: "findahelpline.com", href: "https://findahelpline.com/" },
        { label: "Befrienders Worldwide", detail: "befrienders.org", href: "https://www.befrienders.org/" },
      ],
    };
  };

  const send = async (presetText) => {
    const text = (presetText ?? input).trim();
    if (!text) return;
    if (typing) return;

    setChatError("");
    setInput("");
    const userMsg = { role: "user", text };
    setMessages(m => [...m, userMsg]);
    const preferredLanguage = detectLanguage(text);
    const localCrisisDetected = detectCrisisIntent(text);
    setChatLanguage(preferredLanguage);
    if (localCrisisDetected) {
      setCrisisBannerVisible(true);
    }
    const newHistory = [...history, { role: "user", content: text }];
    setHistory(newHistory);
    setTyping(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          history: newHistory,
          preferred_language: preferredLanguage,
          preferred_llm: preferredLLM,
        }),
      });
      if (!res.ok) throw new Error("Chat request failed");
      const data = await res.json();
      const reply = data.reply || "I'm analyzing the data now. Please try again.";
      if (data.language === "fr" || data.language === "en") {
        setChatLanguage(data.language);
      }
      if (data.crisis_detected) {
        setCrisisBannerVisible(true);
      }
      if (data.provider_used) {
        setProviderUsed(data.provider_used);
      }
      setMessages(m => [...m, { role: "assistant", text: reply }]);
      setHistory(h => [...h, { role: "assistant", content: reply }]);
    } catch {
      setChatError("Chat service unavailable. Check backend at /api/chat.");
      setMessages(m => [...m, { role: "assistant", text: "Connection error. Please check your network and try again." }]);
    } finally { setTyping(false); }
  };

  const crisisResources = getCrisisResources();

  const askWithAssessmentContext = () => {
    if (!latestAssessment?.result) return;
    const r = latestAssessment.result;
    const payload = latestAssessment.payload || {};
    const prompt = [
      "Use this latest user risk assessment and propose a concise intervention plan.",
      `Risk level: ${r.risk_level}`,
      `Risk score: ${r.risk_score}`,
      `Stress level: ${payload.stress_level}`,
      `Sleep hours: ${payload.sleep_hours}`,
      `Physical activity days: ${payload.physical_activity_days}`,
      "Please provide: immediate actions, this-week actions, and what to monitor for 2 weeks.",
    ].join("\n");
    send(prompt);
  };

  const getRiskBadgeColor = (riskLevel) => {
    const normalized = String(riskLevel || "").toLowerCase();
    if (normalized.includes("critical") || normalized.includes("high")) return "red";
    if (normalized.includes("medium")) return "yellow";
    if (normalized.includes("low")) return "green";
    return "gray";
  };

  const getRecommendationCards = () => {
    if (!latestAssessment?.result) return [];

    const riskLevel = String(latestAssessment.result.risk_level || "").toLowerCase();
    const payload = latestAssessment.payload || {};
    const stressLevel = Number(payload.stress_level || 0);
    const sleepHours = Number(payload.sleep_hours || 0);

    if (riskLevel.includes("high") || riskLevel.includes("critical")) {
      return [
        {
          title: "Immediate check-in",
          text: "Schedule a same-day human follow-up and confirm immediate support options.",
          color: C.red,
        },
        {
          title: "Reduce exposure",
          text: `Temporarily reduce workload and monitor stress above ${Math.max(7, stressLevel)} until the next review.`,
          color: C.yellow,
        },
        {
          title: "Escalate care",
          text: "Encourage professional support and document a 2-week monitoring plan.",
          color: C.blue,
        },
      ];
    }

    if (riskLevel.includes("medium")) {
      return [
        {
          title: "Weekly review",
          text: "Keep a 7-day follow-up cadence and compare stress, sleep, and engagement trends.",
          color: C.yellow,
        },
        {
          title: "Protect recovery time",
          text: `Protect sleep hygiene and recovery routines, especially if sleep drops below ${Math.max(6, sleepHours)} hours.`,
          color: C.blue,
        },
        {
          title: "Reinforce support",
          text: "Maintain current support and encourage the user to keep using available resources.",
          color: C.green,
        },
      ];
    }

    return [
      {
        title: "Maintain baseline",
        text: "Continue current habits and repeat the assessment at the next scheduled checkpoint.",
        color: C.green,
      },
      {
        title: "Positive reinforcement",
        text: "Acknowledge protective behaviors such as stable sleep, activity, and support usage.",
        color: C.blue,
      },
      {
        title: "Light monitoring",
        text: "Monitor for changes in sleep, workload, or stress that could shift the risk profile.",
        color: C.yellow,
      },
    ];
  };

  const sendPromptFromCard = (cardTitle) => {
    const assessment = latestAssessment?.result;
    if (!assessment) return;

    const prompt = [
      `Please expand this intervention item into a short action plan: ${cardTitle}.`,
      `Current risk level: ${assessment.risk_level}`,
      `Current risk score: ${assessment.risk_score}`,
      "Keep the answer concise and practical.",
      "Include: what to do today, what to do this week, and how to monitor progress.",
    ].join("\n");

    send(prompt);
  };

  const quickPrompts = [
    "Which departments need immediate intervention?",
    "Summarize Engineering dept burnout risk",
    "What caused the November burnout spike?",
    "Generate a manager report for this week",
    "Show me students with declining GPA",
  ];

  const renderMsg = (text) => {
    return text.split("\n").map((line, i) => (
      <span key={i} style={{ display: "block", lineHeight: 1.65 }}>
        {line.replace(/\*\*(.*?)\*\*/g, (_, t) => t).split(/\*\*(.*?)\*\*/).map((part, j) =>
          j % 2 === 1 ? <strong key={j} style={{ color: C.green }}>{part}</strong> : part
        )}
      </span>
    ));
  };

  return (
    <div style={{ display: "flex", height: "100%", gap: 20, animation: "fadeUp 0.4s ease" }}>
      {/* Chat main */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        {/* Header */}
        <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 12, flexShrink: 0 }}>
          <div style={{ width: 48, height: 48, borderRadius: 14, background: "linear-gradient(135deg, #166534, #22c55e)", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 20px rgba(34,197,94,0.35)", animation: "glow-pulse 3s infinite" }}>
            <Icon name="brain" size={22} color="#fff" />
          </div>
          <div style={{ flex: 1 }}>
            <h2 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 20, color: C.text, letterSpacing: "-0.02em" }}>AI Wellness Analyst</h2>
            <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 2, flexWrap: "wrap" }}>
              <LiveDot />
              <span style={{ fontSize: 11, color: C.green, fontWeight: 700, letterSpacing: "0.08em", fontFamily: "'JetBrains Mono', monospace" }}>LIVE — 12 DEPTS MONITORED</span>
              <Badge color="blue" style={{ marginLeft: 6 }}>AUTO {chatLanguage.toUpperCase()}</Badge>
              <Badge color="gray" style={{ marginLeft: 0 }}>{providerUsed.toUpperCase()}</Badge>
            </div>
          </div>
          {/* LLM Provider Selector (locked by backend/env) */}
          <select
            value={preferredLLM}
            disabled
            style={{
              background: C.surfaceAlt,
              border: `1px solid ${C.borderMid}`,
              borderRadius: 8,
              color: C.textMid,
              padding: "6px 10px",
              fontSize: 11,
              fontWeight: 600,
              cursor: "not-allowed",
              opacity: 0.75,
              fontFamily: "'JetBrains Mono', monospace",
              outline: "none",
            }}
            title="Provider locked to Hugging Face"
          >
            <option value="huggingface">Hugging Face (Free-tier)</option>
          </select>
        </div>

        {crisisBannerVisible ? (
          <Card style={{ padding: "12px 14px", marginBottom: 14, borderColor: "rgba(248,113,113,0.4)", background: "rgba(248,113,113,0.1)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
              <div>
                <div style={{ fontSize: 12, color: C.red, fontWeight: 800, marginBottom: 6 }}>
                  {chatLanguage === "fr" ? "Support immédiat recommandé" : "Immediate support recommended"}
                </div>
                <div style={{ fontSize: 12, color: C.textMid, lineHeight: 1.6 }}>
                  {chatLanguage === "fr"
                    ? "Si vous êtes en danger immédiat, appelez les urgences locales (112/15) et contactez une personne de confiance maintenant. Ne restez pas seul si possible."
                    : "If there is immediate danger, call local emergency services now (911/112) and contact a trusted person right away. Try not to stay alone."}
                </div>
                <div style={{ marginTop: 10, fontSize: 10, color: C.textDim, fontFamily: "'JetBrains Mono', monospace" }}>
                  {chatLanguage === "fr" ? "Ressources detectees" : "Detected resources"}: {crisisResources.region}
                </div>
                <div style={{ display: "grid", gap: 6, marginTop: 8 }}>
                  {crisisResources.resources.map((resource) => (
                    <a
                      key={resource.label}
                      href={resource.href}
                      target="_blank"
                      rel="noreferrer"
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 10,
                        background: "rgba(255,255,255,0.03)",
                        border: `1px solid ${C.border}`,
                        borderRadius: 10,
                        padding: "7px 10px",
                        color: C.textMid,
                        textDecoration: "none",
                        fontSize: 11,
                      }}
                    >
                      <span>{resource.label}</span>
                      <span style={{ color: C.green, fontFamily: "'JetBrains Mono', monospace" }}>{resource.detail}</span>
                    </a>
                  ))}
                </div>
              </div>
              <button
                onClick={() => setCrisisBannerVisible(false)}
                style={{ background: "transparent", border: `1px solid ${C.border}`, borderRadius: 8, color: C.textDim, fontSize: 11, padding: "4px 8px", cursor: "pointer", flexShrink: 0 }}
              >
                {chatLanguage === "fr" ? "Masquer" : "Dismiss"}
              </button>
            </div>
          </Card>
        ) : null}

        {/* Messages */}
        <Card style={{ flex: 1, padding: "12px 16px", overflowY: "auto", marginBottom: 12, display: "flex", flexDirection: "column", gap: 4, borderRadius: 20 }} className="">
          {messages.map((msg, i) => (
            <div key={i} style={{ display: "flex", flexDirection: msg.role === "user" ? "row-reverse" : "row", gap: 10, marginBottom: 8, alignItems: "flex-start" }}>
              {msg.role === "assistant" && (
                <div style={{ width: 32, height: 32, borderRadius: 10, background: "linear-gradient(135deg,#166534,#22c55e)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                  <Icon name="brain" size={15} color="#fff" />
                </div>
              )}
              <div style={{
                maxWidth: "72%", padding: "12px 16px", fontSize: 13, lineHeight: 1.65,
                borderRadius: msg.role === "user" ? "16px 4px 16px 16px" : "4px 16px 16px 16px",
                background: msg.role === "user" ? C.green : C.surfaceAlt,
                color: msg.role === "user" ? "#052e16" : C.textMid,
                fontWeight: msg.role === "user" ? 500 : 400,
                border: msg.role === "assistant" ? `1px solid ${C.border}` : "none",
              }}>
                {msg.role === "assistant" ? renderMsg(msg.text) : msg.text}
              </div>
            </div>
          ))}
          {typing && (
            <div style={{ display: "flex", gap: 10, alignItems: "flex-start", marginBottom: 12 }}>
              <div style={{ width: 32, height: 32, borderRadius: 10, background: "linear-gradient(135deg,#166534,#22c55e)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                <Icon name="brain" size={15} color="#fff" />
              </div>
              <div style={{ background: C.surfaceAlt, border: `1px solid ${C.border}`, borderRadius: "4px 16px 16px 16px", padding: "12px 16px", display: "flex", gap: 5, alignItems: "center" }}>
                {[0, 0.2, 0.4].map((d, i) => <div key={i} style={{ width: 7, height: 7, borderRadius: "50%", background: C.green, animation: `pulse-dot 1.2s ${d}s infinite` }} />)}
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </Card>

        {chatError ? (
          <Card style={{ padding: "10px 14px", marginBottom: 12, borderColor: "rgba(248,113,113,0.3)", background: "rgba(248,113,113,0.08)" }}>
            <div style={{ fontSize: 12, color: C.red }}>{chatError}</div>
          </Card>
        ) : null}

        {/* Input area */}
        <div style={{ flexShrink: 0 }}>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 8 }}>
            {quickPrompts.map(p => (
              <button key={p} onClick={() => { setInput(p); inputRef.current?.focus(); }}
                style={{ background: C.greenPale, border: `1px solid ${C.borderMid}`, borderRadius: 99, padding: "5px 12px", cursor: "pointer", fontSize: 11, color: C.green, fontWeight: 600, transition: "all 0.15s" }}
                className="btn-ghost">
                {p}
              </button>
            ))}
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            <div style={{ flex: 1, display: "flex", alignItems: "center", background: C.surface, border: `1px solid ${C.borderMid}`, borderRadius: 14, padding: "0 16px", transition: "border-color 0.2s" }}
              onClick={() => inputRef.current?.focus()}>
              <input ref={inputRef} value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
                placeholder="Ask about burnout scores, department risks, student wellbeing..."
                style={{ flex: 1, background: "none", border: "none", outline: "none", padding: "14px 0", fontSize: 14, color: C.text, fontFamily: "'Figtree', sans-serif" }}
              />
            </div>
            <button className="send-btn btn-primary" onClick={() => send()}
              disabled={typing}
              style={{ width: 50, height: 50, borderRadius: 14, background: typing ? "rgba(34,197,94,0.45)" : C.green, border: "none", cursor: typing ? "not-allowed" : "pointer", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 16px rgba(34,197,94,0.4)", transition: "all 0.2s", flexShrink: 0 }}>
              {typing ? <Icon name="refresh" size={18} color="#052e16" sw={2.5} /> : <Icon name="send" size={18} color="#052e16" sw={2.5} />}
            </button>
          </div>
          <div style={{ display: "flex", justifyContent: "center", marginTop: 10 }}>
            <span style={{ fontSize: 10, color: C.textDim, display: "flex", alignItems: "center", gap: 5 }}>
              <Icon name="shield" size={11} color={C.textDim} /> All data anonymized & encrypted · GDPR compliant
            </span>
          </div>
        </div>
      </div>

      {/* Right panel: Context & Stats */}
      <div style={{ width: 280, display: "flex", flexDirection: "column", gap: 16, flexShrink: 0 }}>
        <Card style={{ padding: "20px", borderColor: C.borderMid }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 13, color: C.text }}>Latest Assessment</div>
            <button
              onClick={() => setLatestAssessment(readLatestAssessment())}
              style={{ background: "transparent", border: `1px solid ${C.border}`, borderRadius: 8, padding: "4px 8px", color: C.textDim, fontSize: 10, cursor: "pointer" }}
            >
              Refresh
            </button>
          </div>
          {latestAssessment?.result ? (
            <>
              <div style={{ display: "grid", gap: 7, marginBottom: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 12, color: C.textDim }}>Risk level</span>
                  <Badge color={getRiskBadgeColor(latestAssessment.result.risk_level)} style={{ padding: "2px 8px" }}>{latestAssessment.result.risk_level}</Badge>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 12, color: C.textDim }}>Risk score</span>
                  <span style={{ fontSize: 12, color: C.textMid, fontFamily: "'JetBrains Mono', monospace" }}>{latestAssessment.result.risk_score}</span>
                </div>
                {latestAssessment.result.latency_ms != null ? (
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span style={{ fontSize: 12, color: C.textDim }}>Latency</span>
                    <span style={{ fontSize: 12, color: C.textMid, fontFamily: "'JetBrains Mono', monospace" }}>{latestAssessment.result.latency_ms} ms</span>
                  </div>
                ) : null}
              </div>
              <button
                onClick={askWithAssessmentContext}
                style={{ width: "100%", background: C.greenPale, border: `1px solid ${C.borderMid}`, borderRadius: 10, padding: "8px 10px", color: C.green, fontSize: 12, fontWeight: 700, cursor: "pointer" }}
              >
                Ask personalized plan
              </button>
              <div style={{ marginTop: 14, display: "grid", gap: 10 }}>
                {getRecommendationCards().map((item, index) => (
                  <div key={item.title} style={{ background: C.surfaceAlt, border: `1px solid ${C.border}`, borderLeft: `3px solid ${item.color}`, borderRadius: 12, padding: "10px 12px" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 5 }}>
                      <div style={{ fontSize: 12, color: C.text, fontWeight: 700 }}>{index + 1}. {item.title}</div>
                      <div style={{ width: 8, height: 8, borderRadius: "50%", background: item.color, flexShrink: 0 }} />
                    </div>
                    <div style={{ fontSize: 11, color: C.textDim, lineHeight: 1.5 }}>{item.text}</div>
                    <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
                      <button
                        onClick={() => sendPromptFromCard(item.title)}
                        style={{ background: item.color + "18", border: `1px solid ${item.color}40`, borderRadius: 99, padding: "5px 10px", cursor: "pointer", color: item.color, fontSize: 10, fontWeight: 700 }}
                      >
                        Explain this plan
                      </button>
                      <button
                        onClick={() => sendPromptFromCard(`Draft a manager message for: ${item.title}`)}
                        style={{ background: "transparent", border: `1px solid ${C.borderMid}`, borderRadius: 99, padding: "5px 10px", cursor: "pointer", color: C.textMid, fontSize: 10, fontWeight: 700 }}
                      >
                        Draft manager note
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div style={{ fontSize: 12, color: C.textDim, lineHeight: 1.5 }}>
              No recent mental-health prediction found. Run the model form first to personalize chatbot advice.
            </div>
          )}
        </Card>

        <Card style={{ padding: "20px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 13, color: C.text, marginBottom: 14 }}>Live Context</div>
          {[
            { label: "High-risk depts", value: "2 / 12", color: C.red },
            { label: "Pending interventions", value: "8", color: C.yellow },
            { label: "Students flagged today", value: "3", color: C.yellow },
            { label: "Form completions (week)", value: "94%", color: C.green },
            { label: "Model confidence", value: "92%", color: C.green },
          ].map(s => (
            <div key={s.label} style={{ display: "flex", justifyContent: "space-between", padding: "9px 0", borderBottom: `1px solid rgba(255,255,255,0.04)` }}>
              <span style={{ fontSize: 12, color: C.textDim }}>{s.label}</span>
              <span style={{ fontSize: 12, color: s.color, fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>{s.value}</span>
            </div>
          ))}
        </Card>

        <Card style={{ padding: "20px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 13, color: C.text, marginBottom: 14 }}>Recent Actions</div>
          {[
            { action: "Report sent to Eng. manager", time: "1h ago" },
            { action: "ETU-0047 counseling alert triggered", time: "2h ago" },
            { action: "Weekly form batch analyzed", time: "4h ago" },
            { action: "Model retrained w/ new data", time: "1d ago" },
          ].map((a, i) => (
            <div key={i} style={{ display: "flex", gap: 10, padding: "9px 0", borderBottom: i < 3 ? `1px solid rgba(255,255,255,0.04)` : "none" }}>
              <div style={{ width: 6, height: 6, borderRadius: "50%", background: C.green, flexShrink: 0, marginTop: 5 }} />
              <div>
                <div style={{ fontSize: 12, color: C.textMid, lineHeight: 1.4 }}>{a.action}</div>
                <div style={{ fontSize: 10, color: C.textDim, marginTop: 2 }}>{a.time}</div>
              </div>
            </div>
          ))}
        </Card>

        <Card style={{ padding: "20px", background: "linear-gradient(135deg, rgba(34,197,94,0.08), rgba(22,163,74,0.04))", border: `1px solid ${C.borderMid}` }}>
          <div style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
            <Icon name="zap" size={18} color={C.green} />
            <div>
              <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 13, color: C.green, marginBottom: 6 }}>AI Recommendation</div>
              <div style={{ fontSize: 12, color: C.textMid, lineHeight: 1.6 }}>Engineering team shows 84% burnout risk. Recommend a 1-on-1 check-in program this week and a 20% deadline extension review.</div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   PAGE: DATA COLLECTION FORM
═══════════════════════════════════════════════ */
function DataForm() {
  const [step, setStep] = useState(0);
  const [formType, setFormType] = useState("employee");
  const [submitted, setSubmitted] = useState(false);
  const [answers, setAnswers] = useState({
    workload: 5, overtime: "", sleepQuality: 5, energyLevel: 5,
    recognition: "", socialConnection: 5, stressSource: [],
    openFeedback: "", mood: "", academicStress: 5, attendanceDropped: "",
    counselingUsed: "", supportNeeded: [],
  });

  const toggle = (field, val) => {
    setAnswers(a => ({
      ...a,
      [field]: a[field].includes(val) ? a[field].filter(x => x !== val) : [...a[field], val],
    }));
  };

  const steps = formType === "employee"
    ? ["Identity & Context", "Workload & Stress", "Wellbeing & Energy", "Open Feedback"]
    : ["Academic Profile", "Stress & Performance", "Resources & Support", "Open Feedback"];

  const InputLabel = ({ children }) => (
    <label style={{ display: "block", fontSize: 12, fontWeight: 700, color: C.textMid, letterSpacing: "0.05em", marginBottom: 8, textTransform: "uppercase", fontFamily: "'JetBrains Mono', monospace" }}>
      {children}
    </label>
  );

  const Select = ({ value, onChange, options, placeholder }) => (
    <select value={value} onChange={e => onChange(e.target.value)} className="form-input"
      style={{ width: "100%", background: C.surfaceAlt, border: `1px solid ${C.border}`, borderRadius: 10, padding: "11px 14px", fontSize: 13, color: value ? C.text : C.textDim, outline: "none", cursor: "pointer", transition: "all 0.2s" }}>
      <option value="" disabled>{placeholder}</option>
      {options.map(o => <option key={o} value={o} style={{ background: "#0d2010" }}>{o}</option>)}
    </select>
  );

  const RangeField = ({ label, field, min = 1, max = 10, lowLabel, highLabel }) => (
    <div style={{ marginBottom: 24 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
        <InputLabel>{label}</InputLabel>
        <span style={{ fontSize: 18, fontWeight: 800, color: C.green, fontFamily: "'Syne', sans-serif" }}>{answers[field]}</span>
      </div>
      <input type="range" min={min} max={max} value={answers[field]} onChange={e => setAnswers(a => ({ ...a, [field]: +e.target.value }))}
        className="range-input" style={{ width: "100%", background: `linear-gradient(to right, ${C.green} 0%, ${C.green} ${(answers[field] - min) / (max - min) * 100}%, rgba(255,255,255,0.1) ${(answers[field] - min) / (max - min) * 100}%, rgba(255,255,255,0.1) 100%)` }} />
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6 }}>
        <span style={{ fontSize: 10, color: C.textDim }}>{lowLabel}</span>
        <span style={{ fontSize: 10, color: C.textDim }}>{highLabel}</span>
      </div>
    </div>
  );

  const RadioGroup = ({ label, field, options }) => (
    <div style={{ marginBottom: 24 }}>
      <InputLabel>{label}</InputLabel>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(120px,1fr))", gap: 8 }}>
        {options.map(o => (
          <button key={o} onClick={() => setAnswers(a => ({ ...a, [field]: o }))} className="radio-opt"
            style={{ padding: "10px 12px", background: answers[field] === o ? C.greenPale : "transparent", border: `1px solid ${answers[field] === o ? C.green : C.border}`, borderRadius: 10, cursor: "pointer", fontSize: 12, color: answers[field] === o ? C.green : C.textMid, fontWeight: answers[field] === o ? 600 : 400, transition: "all 0.15s", textAlign: "center" }}>
            {o}
          </button>
        ))}
      </div>
    </div>
  );

  const CheckGroup = ({ label, field, options }) => (
    <div style={{ marginBottom: 24 }}>
      <InputLabel>{label}</InputLabel>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
        {options.map(o => (
          <button key={o} onClick={() => toggle(field, o)} className="radio-opt"
            style={{ padding: "8px 14px", background: answers[field].includes(o) ? C.greenPale : "transparent", border: `1px solid ${answers[field].includes(o) ? C.green : C.border}`, borderRadius: 99, cursor: "pointer", fontSize: 12, color: answers[field].includes(o) ? C.green : C.textMid, fontWeight: 600, transition: "all 0.15s", display: "flex", alignItems: "center", gap: 6 }}>
            {answers[field].includes(o) && <Icon name="check" size={11} color={C.green} />}
            {o}
          </button>
        ))}
      </div>
    </div>
  );

  if (submitted) {
    return (
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", animation: "fadeUp 0.5s ease" }}>
        <div style={{ textAlign: "center", maxWidth: 480 }}>
          <div style={{ width: 80, height: 80, borderRadius: "50%", background: "rgba(34,197,94,0.12)", border: `2px solid ${C.green}`, display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 24px", animation: "glow-pulse 2s infinite" }}>
            <Icon name="check" size={36} color={C.green} sw={2.5} />
          </div>
          <h2 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 28, color: C.text, marginBottom: 12 }}>Response Recorded</h2>
          <p style={{ color: C.textMid, fontSize: 14, lineHeight: 1.7, marginBottom: 28 }}>
            Thank you for completing the wellbeing check-in. Your responses are fully anonymized and encrypted. The AI model will process your data within the next sync cycle.
          </p>
          <div style={{ display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
            {[
              { icon: "shield", label: "Anonymized" }, { icon: "lock", label: "Encrypted" }, { icon: "eye", label: "GDPR Compliant" },
            ].map(b => (
              <div key={b.label} style={{ display: "flex", alignItems: "center", gap: 7, background: C.greenPale, border: `1px solid ${C.borderMid}`, borderRadius: 99, padding: "7px 16px" }}>
                <Icon name={b.icon} size={13} color={C.green} />
                <span style={{ fontSize: 12, color: C.green, fontWeight: 600 }}>{b.label}</span>
              </div>
            ))}
          </div>
          <button className="btn-ghost" onClick={() => { setSubmitted(false); setStep(0); setAnswers({ workload: 5, overtime: "", sleepQuality: 5, energyLevel: 5, recognition: "", socialConnection: 5, stressSource: [], openFeedback: "", mood: "", academicStress: 5, attendanceDropped: "", counselingUsed: "", supportNeeded: [] }); }}
            style={{ marginTop: 32, background: "transparent", border: `1px solid ${C.border}`, borderRadius: 12, padding: "11px 24px", cursor: "pointer", color: C.textMid, fontSize: 13, transition: "all 0.15s" }}>
            Submit Another Response
          </button>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", height: "100%", gap: 24, animation: "fadeUp 0.4s ease" }}>
      {/* Left: Form */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        {/* Header */}
        <div style={{ marginBottom: 24, flexShrink: 0 }}>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 26, color: C.text, letterSpacing: "-0.02em" }}>Wellbeing Check-in</h1>
          <p style={{ color: C.textDim, fontSize: 13, marginTop: 4, fontWeight: 300 }}>Anonymous · Encrypted · GDPR Compliant</p>
        </div>

        {/* Type toggle */}
        <div style={{ display: "flex", gap: 8, marginBottom: 24, flexShrink: 0 }}>
          {["employee", "student"].map(t => (
            <button key={t} onClick={() => { setFormType(t); setStep(0); }}
              style={{ padding: "9px 20px", borderRadius: 10, border: `1px solid ${formType === t ? C.green : C.border}`, background: formType === t ? C.greenPale : "transparent", color: formType === t ? C.green : C.textMid, fontSize: 13, fontWeight: 600, cursor: "pointer", textTransform: "capitalize", transition: "all 0.15s" }}>
              {t === "employee" ? "👔 Employee" : "🎓 Student"}
            </button>
          ))}
        </div>

        {/* Progress */}
        <div style={{ display: "flex", gap: 8, marginBottom: 28, flexShrink: 0 }}>
          {steps.map((s, i) => (
            <div key={s} style={{ flex: 1, display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ height: 4, borderRadius: 99, background: i <= step ? C.green : "rgba(255,255,255,0.08)", transition: "background 0.3s ease" }} />
              <span style={{ fontSize: 10, color: i === step ? C.green : C.textDim, fontWeight: i === step ? 700 : 400, letterSpacing: "0.03em" }}>{s}</span>
            </div>
          ))}
        </div>

        {/* Form content */}
        <Card style={{ flex: 1, padding: "28px", overflowY: "auto", borderRadius: 20 }} className="">
          {formType === "employee" && step === 0 && (
            <div>
              <RadioGroup label="How would you describe your current mood?" field="mood" options={["😊 Great", "🙂 Good", "😐 Neutral", "😔 Low", "😰 Overwhelmed"]} />
              <RadioGroup label="How would you rate the recognition you receive at work?" field="recognition" options={["Excellent", "Good", "Fair", "Poor", "None"]} />
              <RadioGroup label="Did you work overtime this week?" field="overtime" options={["No overtime", "1–5 extra hrs", "5–10 extra hrs", "10+ extra hrs"]} />
            </div>
          )}
          {formType === "employee" && step === 1 && (
            <div>
              <RangeField label="Current Workload Intensity (1–10)" field="workload" lowLabel="Very light" highLabel="Overwhelming" />
              <RangeField label="Energy & Motivation Level (1–10)" field="energyLevel" lowLabel="Depleted" highLabel="Fully energized" />
              <CheckGroup label="Main sources of stress (select all that apply)" field="stressSource"
                options={["Deadlines", "Team conflict", "Unclear goals", "Manager pressure", "Workload volume", "Personal issues", "Lack of resources"]} />
            </div>
          )}
          {formType === "employee" && step === 2 && (
            <div>
              <RangeField label="Sleep Quality (1–10)" field="sleepQuality" lowLabel="Very poor" highLabel="Excellent" />
              <RangeField label="Sense of Social Connection with Colleagues (1–10)" field="socialConnection" lowLabel="Isolated" highLabel="Strongly connected" />
            </div>
          )}
          {(step === 3 || (formType === "student" && step === 3)) && (
            <div>
              <InputLabel>Any additional comments or requests for support?</InputLabel>
              <textarea value={answers.openFeedback} onChange={e => setAnswers(a => ({ ...a, openFeedback: e.target.value }))}
                className="form-input" placeholder="Share anything on your mind — all responses are fully confidential and anonymized..."
                style={{ width: "100%", background: C.surfaceAlt, border: `1px solid ${C.border}`, borderRadius: 12, padding: "14px 16px", fontSize: 13, color: C.text, outline: "none", resize: "vertical", minHeight: 140, lineHeight: 1.6, transition: "all 0.2s" }} />
            </div>
          )}
          {formType === "student" && step === 0 && (
            <div>
              <RadioGroup label="How would you describe your current academic state?" field="mood" options={["Thriving", "Managing", "Struggling", "Crisis mode"]} />
              <RadioGroup label="Has your attendance dropped recently?" field="attendanceDropped" options={["No change", "Slightly down", "Significantly down", "Barely attending"]} />
              <RangeField label="Academic Stress Level (1–10)" field="academicStress" lowLabel="None" highLabel="Extreme" />
            </div>
          )}
          {formType === "student" && step === 1 && (
            <div>
              <RangeField label="Energy & Motivation Level (1–10)" field="energyLevel" lowLabel="Exhausted" highLabel="Energized" />
              <RangeField label="Sleep Quality (1–10)" field="sleepQuality" lowLabel="Very poor" highLabel="Excellent" />
              <CheckGroup label="What's contributing most to your stress?" field="stressSource"
                options={["Exams", "GPA pressure", "Family issues", "Financial stress", "Social isolation", "Housing", "Career anxiety"]} />
            </div>
          )}
          {formType === "student" && step === 2 && (
            <div>
              <RadioGroup label="Have you used any campus mental health resources?" field="counselingUsed" options={["Yes, counseling", "Yes, tutoring", "Yes, sports", "No, unaware", "No, barriers"]} />
              <CheckGroup label="What support would you find most helpful?" field="supportNeeded"
                options={["1:1 Counseling", "Study groups", "Peer mentoring", "Financial aid", "Mental health app", "Academic extensions", "Anonymous chat"]} />
            </div>
          )}
        </Card>

        {/* Navigation */}
        <div style={{ display: "flex", justifyContent: "space-between", marginTop: 16, flexShrink: 0 }}>
          <button onClick={() => setStep(s => Math.max(0, s - 1))} disabled={step === 0}
            style={{ padding: "11px 24px", background: "transparent", border: `1px solid ${C.border}`, borderRadius: 12, cursor: step === 0 ? "not-allowed" : "pointer", color: step === 0 ? C.textDim : C.textMid, fontSize: 13, opacity: step === 0 ? 0.4 : 1, transition: "all 0.15s" }}>
            ← Back
          </button>
          {step < steps.length - 1
            ? <button className="btn-primary" onClick={() => setStep(s => s + 1)}
              style={{ padding: "11px 28px", background: C.green, border: "none", borderRadius: 12, cursor: "pointer", color: "#052e16", fontSize: 13, fontWeight: 700, boxShadow: "0 0 14px rgba(34,197,94,0.3)", transition: "all 0.2s" }}>
              Continue →
            </button>
            : <button className="btn-primary" onClick={() => setSubmitted(true)}
              style={{ padding: "11px 28px", background: C.green, border: "none", borderRadius: 12, cursor: "pointer", color: "#052e16", fontSize: 13, fontWeight: 700, boxShadow: "0 0 14px rgba(34,197,94,0.3)", transition: "all 0.2s" }}>
              Submit Anonymously ✓
            </button>
          }
        </div>
      </div>

      {/* Right sidebar info */}
      <div style={{ width: 260, flexShrink: 0, display: "flex", flexDirection: "column", gap: 16 }}>
        <Card style={{ padding: "20px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 13, color: C.text, marginBottom: 14 }}>Data Privacy</div>
          {[
            { icon: "shield", label: "Fully anonymized", desc: "No names, IDs, or location stored" },
            { icon: "lock", label: "AES-256 encrypted", desc: "End-to-end encryption in transit" },
            { icon: "eye", label: "GDPR compliant", desc: "Right to erasure guaranteed" },
          ].map(p => (
            <div key={p.label} style={{ display: "flex", gap: 12, padding: "10px 0", borderBottom: `1px solid rgba(255,255,255,0.04)` }}>
              <Icon name={p.icon} size={16} color={C.green} />
              <div>
                <div style={{ fontSize: 12, color: C.text, fontWeight: 600 }}>{p.label}</div>
                <div style={{ fontSize: 11, color: C.textDim, marginTop: 2 }}>{p.desc}</div>
              </div>
            </div>
          ))}
        </Card>
        <Card style={{ padding: "20px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 13, color: C.text, marginBottom: 12 }}>This Week's Responses</div>
          {[{ label: "Employees", val: "847 / 900", pct: 94 }, { label: "Students", val: "2,110 / 2,400", pct: 88 }].map(s => (
            <div key={s.label} style={{ marginBottom: 14 }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                <span style={{ fontSize: 12, color: C.textMid }}>{s.label}</span>
                <span style={{ fontSize: 11, color: C.green, fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>{s.val}</span>
              </div>
              <div style={{ height: 4, background: "rgba(255,255,255,0.06)", borderRadius: 99 }}>
                <div style={{ height: "100%", width: `${s.pct}%`, background: C.green, borderRadius: 99 }} />
              </div>
            </div>
          ))}
        </Card>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   PAGE: ALERTS
═══════════════════════════════════════════════ */
function Alerts() {
  const [alerts, setAlerts] = useState(alertsData);
  const [filter, setFilter] = useState("all");
  const [intervenedIds, setIntervenedIds] = useState([]);
  const [actionStatus, setActionStatus] = useState("");

  const severityColor = { critical: C.red, high: C.yellow, medium: C.blue, low: C.green };
  const filtered = filter === "all" ? alerts : alerts.filter(a => a.severity === filter);

  const handleIntervene = (alertItem) => {
    setAlerts(prev => prev.map(x => x.id === alertItem.id ? { ...x, read: true } : x));
    setIntervenedIds(prev => prev.includes(alertItem.id) ? prev : [...prev, alertItem.id]);

    const plan = [
      "Intervention Plan",
      `Generated: ${new Date().toISOString()}`,
      `Alert ID: ${alertItem.id}`,
      `Severity: ${alertItem.severity}`,
      `Department: ${alertItem.dept}`,
      "",
      "Trigger:",
      alertItem.msg,
      "",
      "Recommended actions:",
      "1. Manager/advisor check-in within 24 hours.",
      "2. Workload/academic load rebalancing review.",
      "3. Follow-up pulse check in 7 days.",
    ].join("\n");
    downloadTextFile(`intervention_alert_${alertItem.id}.txt`, plan);
    setActionStatus(`Intervention started for ${alertItem.dept}; plan downloaded.`);
  };

  return (
    <div style={{ animation: "fadeUp 0.4s ease" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 26, color: C.text, letterSpacing: "-0.02em" }}>Risk Alerts</h1>
          <p style={{ color: C.textDim, fontSize: 13, marginTop: 4 }}>AI-generated alerts requiring your attention</p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          {["all", "critical", "high", "medium", "low"].map(f => (
            <button key={f} onClick={() => setFilter(f)}
              style={{ padding: "7px 14px", borderRadius: 99, border: `1px solid ${filter === f ? (severityColor[f] || C.green) : C.border}`, background: filter === f ? `${(severityColor[f] || C.green)}18` : "transparent", color: filter === f ? (severityColor[f] || C.green) : C.textDim, fontSize: 11, fontWeight: 700, cursor: "pointer", textTransform: "capitalize", transition: "all 0.15s" }}>
              {f}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {actionStatus ? (
          <Card style={{ padding: "10px 14px", borderColor: C.borderMid }}>
            <div style={{ fontSize: 12, color: C.textMid }}>{actionStatus}</div>
          </Card>
        ) : null}
        {filtered.map(a => (
          <Card key={a.id} style={{ padding: "18px 22px", borderLeft: `3px solid ${severityColor[a.severity]}`, borderRadius: "0 16px 16px 0", opacity: a.read ? 0.6 : 1, transition: "opacity 0.2s" }} className="">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
              <div style={{ display: "flex", gap: 14, alignItems: "flex-start" }}>
                <div style={{ width: 36, height: 36, borderRadius: 10, background: `${severityColor[a.severity]}18`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                  <Icon name="alert" size={17} color={severityColor[a.severity]} />
                </div>
                <div>
                  <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 6 }}>
                    <Badge color={a.severity === "critical" ? "red" : a.severity === "high" ? "yellow" : a.severity === "medium" ? "blue" : "green"}>{a.severity.toUpperCase()}</Badge>
                    <span style={{ fontSize: 12, color: C.textDim, fontFamily: "'JetBrains Mono', monospace" }}>{a.dept}</span>
                    <span style={{ fontSize: 11, color: C.textDim }}>· {a.time}</span>
                    {!a.read && <Badge color="green">NEW</Badge>}
                  </div>
                  <div style={{ fontSize: 14, color: C.text, lineHeight: 1.5 }}>{a.msg}</div>
                </div>
              </div>
              <div style={{ display: "flex", gap: 8, flexShrink: 0 }}>
                <button onClick={() => setAlerts(prev => prev.map(x => x.id === a.id ? { ...x, read: true } : x))}
                  style={{ padding: "7px 14px", background: "transparent", border: `1px solid ${C.border}`, borderRadius: 8, cursor: "pointer", fontSize: 12, color: C.textMid, transition: "all 0.15s" }}>
                  Mark read
                </button>
                <button
                  onClick={() => handleIntervene(a)}
                  disabled={intervenedIds.includes(a.id)}
                  className="btn-primary"
                  style={{ padding: "7px 14px", background: intervenedIds.includes(a.id) ? C.greenDim : C.green, border: "none", borderRadius: 8, cursor: intervenedIds.includes(a.id) ? "not-allowed" : "pointer", fontSize: 12, color: "#052e16", fontWeight: 700, transition: "all 0.2s", opacity: intervenedIds.includes(a.id) ? 0.7 : 1 }}>
                  {intervenedIds.includes(a.id) ? "Intervened" : "Intervene"}
                </button>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   PAGE: REPORTS
═══════════════════════════════════════════════ */
function Reports() {
  const [reports, setReports] = useState([
    { title: "Weekly Burnout Summary", dept: "All Departments", date: "Feb 21, 2026", status: "Ready", icon: "barChart", color: C.green },
    { title: "Engineering Dept — Critical Risk Report", dept: "Engineering", date: "Feb 20, 2026", status: "Ready", icon: "alert", color: C.red },
    { title: "Student Wellbeing Monthly Report", dept: "University", date: "Feb 18, 2026", status: "Ready", icon: "grad", color: C.blue },
    { title: "Intervention Effectiveness Analysis", dept: "HR & Management", date: "Feb 15, 2026", status: "Ready", icon: "activity", color: C.yellow },
    { title: "GDPR Data Audit Log", dept: "Compliance", date: "Feb 10, 2026", status: "Processing", icon: "shield", color: C.textDim },
  ]);
  const [generationStatus, setGenerationStatus] = useState("");

  const buildReportBody = (title, dept) => {
    return [
      `# ${title}`,
      "",
      `Generated at: ${new Date().toISOString()}`,
      `Scope: ${dept}`,
      "",
      "## Key metrics",
      "- Employees monitored: 1,284",
      "- Avg burnout score: 34%",
      "- Students at risk: 47",
      "- Intervention success: 89%",
      "",
      "## Recommended actions",
      "1. Prioritize critical departments for manager check-ins.",
      "2. Track intervention outcomes weekly.",
      "3. Reassess resource allocation for high-risk groups.",
    ].join("\n");
  };

  const handleGenerateReport = () => {
    const title = `Auto Report ${new Date().toLocaleDateString("en-US")}`;
    const dept = "All Departments";
    const date = new Date().toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
    const newReport = { title, dept, date, status: "Ready", icon: "barChart", color: C.green };
    setReports(prev => [newReport, ...prev]);
    downloadTextFile(`${title.replace(/\s+/g, "_").toLowerCase()}.md`, buildReportBody(title, dept), "text/markdown;charset=utf-8");
    setGenerationStatus("New report generated and downloaded.");
  };

  const handleDownloadReport = (report) => {
    const content = buildReportBody(report.title, report.dept);
    const safeName = report.title.replace(/\s+/g, "_").toLowerCase();
    downloadTextFile(`${safeName}.md`, content, "text/markdown;charset=utf-8");
  };

  return (
    <div style={{ animation: "fadeUp 0.4s ease" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 26, color: C.text, letterSpacing: "-0.02em" }}>Reports & Analytics</h1>
          <p style={{ color: C.textDim, fontSize: 13, marginTop: 4 }}>AI-generated reports for managers and advisors</p>
        </div>
        <button onClick={handleGenerateReport} className="btn-primary" style={{ padding: "10px 20px", background: C.green, border: "none", borderRadius: 12, cursor: "pointer", color: "#052e16", fontSize: 13, fontWeight: 700, display: "flex", alignItems: "center", gap: 7, boxShadow: "0 0 14px rgba(34,197,94,0.3)", transition: "all 0.2s" }}>
          <Icon name="zap" size={15} color="#052e16" /> Generate New Report
        </button>
      </div>

      {generationStatus ? (
        <Card style={{ padding: "10px 14px", borderColor: C.borderMid, marginBottom: 16 }}>
          <div style={{ fontSize: 12, color: C.textMid }}>{generationStatus}</div>
        </Card>
      ) : null}

      {/* Stats row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 14, marginBottom: 24 }}>
        {[
          { label: "Reports this month", val: String(reports.length), color: C.green },
          { label: "Avg. processing time", val: "1.4s", color: C.blue },
          { label: "Manager recipients", val: "38", color: C.yellow },
          { label: "Data sources used", val: "5", color: C.textMid },
        ].map(s => (
          <Card key={s.label} style={{ padding: "18px 20px" }}>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 26, color: s.color, letterSpacing: "-0.02em" }}>{s.val}</div>
            <div style={{ fontSize: 12, color: C.textDim, marginTop: 4 }}>{s.label}</div>
          </Card>
        ))}
      </div>

      {/* Report list */}
      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {reports.map((r, i) => (
          <Card key={r.title} style={{ padding: "20px 24px", animation: `fadeUp 0.4s ease ${i * 60}ms both` }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
                <div style={{ width: 42, height: 42, borderRadius: 12, background: `${r.color}18`, display: "flex", alignItems: "center", justifyContent: "center" }}>
                  <Icon name={r.icon} size={20} color={r.color} />
                </div>
                <div>
                  <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 14, color: C.text, marginBottom: 4 }}>{r.title}</div>
                  <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
                    <Badge color="gray">{r.dept}</Badge>
                    <span style={{ fontSize: 11, color: C.textDim }}>{r.date}</span>
                  </div>
                </div>
              </div>
              <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                <Badge color={r.status === "Ready" ? "green" : "yellow"}>{r.status === "Processing" && <span style={{ animation: "spin 1s linear infinite", display: "inline-block", marginRight: 4 }}>↻</span>}{r.status}</Badge>
                {r.status === "Ready" && (
                  <button onClick={() => handleDownloadReport(r)} className="btn-ghost" style={{ display: "flex", alignItems: "center", gap: 6, padding: "8px 16px", background: "transparent", border: `1px solid ${C.border}`, borderRadius: 10, cursor: "pointer", fontSize: 12, color: C.textMid, transition: "all 0.15s" }}>
                    <Icon name="download" size={14} color={C.textMid} /> Download
                  </button>
                )}
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   PAGE: BI DASHBOARD
═══════════════════════════════════════════════ */
function BIDashboard() {
  const [embed, setEmbed] = useState(true);
  const [uploadStatus, setUploadStatus] = useState("");
  const [uploading, setUploading] = useState(false);
  const hasUrl = Boolean(POWER_BI_URL && POWER_BI_URL.trim());

  const handleUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    setUploading(true);
    setUploadStatus("");
    try {
      const res = await fetch(`${API_BASE}/api/upload/dataset`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setUploadStatus(`Uploaded ${data.filename} (${data.rows} rows)`);
    } catch (err) {
      setUploadStatus(err.message || "Upload failed");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const handleExport = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/export/predictions`);
      if (!res.ok) throw new Error("Export failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "predictions_export.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      setUploadStatus("Could not export predictions right now.");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18, animation: "fadeUp 0.35s ease", minHeight: "100%" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 16 }}>
        <div>
          <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 26, color: C.text, letterSpacing: "-0.02em" }}>BI Dashboard</h1>
          <p style={{ color: C.textDim, fontSize: 13, marginTop: 4 }}>Power BI is managed by your BI teammate. Use this page to open or embed the published report.</p>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <label
            className="btn-ghost"
            style={{ padding: "9px 14px", borderRadius: 10, border: `1px solid ${C.border}`, background: "transparent", color: C.textMid, cursor: uploading ? "not-allowed" : "pointer", fontSize: 12, fontWeight: 600, opacity: uploading ? 0.7 : 1 }}
          >
            {uploading ? "Uploading..." : "Upload CSV"}
            <input type="file" accept=".csv" onChange={handleUpload} disabled={uploading} style={{ display: "none" }} />
          </label>
          <button
            onClick={handleExport}
            className="btn-ghost"
            style={{ padding: "9px 14px", borderRadius: 10, border: `1px solid ${C.border}`, background: "transparent", color: C.textMid, cursor: "pointer", fontSize: 12, fontWeight: 600 }}
          >
            Export Predictions
          </button>
          <button
            onClick={() => setEmbed(v => !v)}
            className="btn-ghost"
            style={{ padding: "9px 14px", borderRadius: 10, border: `1px solid ${C.border}`, background: "transparent", color: C.textMid, cursor: "pointer", fontSize: 12, fontWeight: 600 }}
          >
            {embed ? "Switch to Link View" : "Switch to Embed View"}
          </button>
          <button
            onClick={() => window.open(POWER_BI_URL, "_blank", "noopener,noreferrer")}
            disabled={!hasUrl}
            className="btn-primary"
            style={{ padding: "9px 14px", borderRadius: 10, border: "none", background: hasUrl ? C.green : C.greenDim, color: "#052e16", cursor: hasUrl ? "pointer" : "not-allowed", fontSize: 12, fontWeight: 700 }}
          >
            Open Power BI
          </button>
        </div>
      </div>

      {uploadStatus ? (
        <Card style={{ padding: 14, borderColor: C.borderMid }}>
          <div style={{ color: C.textMid, fontSize: 12 }}>{uploadStatus}</div>
        </Card>
      ) : null}

      {!hasUrl ? (
        <Card style={{ padding: 22, borderColor: "rgba(251,191,36,0.25)", background: "rgba(251,191,36,0.06)" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontSize: 16, fontWeight: 700, color: C.yellow, marginBottom: 8 }}>Power BI URL not configured yet</div>
          <div style={{ color: C.textMid, fontSize: 13, lineHeight: 1.7 }}>
            Add your teammate's report link as <span style={{ fontFamily: "'JetBrains Mono', monospace", color: C.green }}>VITE_POWER_BI_URL</span> in your frontend environment, then restart Vite.
          </div>
        </Card>
      ) : null}

      {hasUrl && embed ? (
        <Card style={{ padding: 8, borderRadius: 18, overflow: "hidden", minHeight: "70vh" }}>
          <iframe
            src={POWER_BI_URL}
            title="Power BI Dashboard"
            style={{ width: "100%", height: "70vh", border: "none", borderRadius: 12, background: "#fff" }}
            loading="lazy"
            referrerPolicy="strict-origin-when-cross-origin"
          />
        </Card>
      ) : null}

      {hasUrl && !embed ? (
        <Card style={{ padding: 20 }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontSize: 16, fontWeight: 700, color: C.text, marginBottom: 10 }}>Power BI Report Link</div>
          <div style={{ wordBreak: "break-all", color: C.textMid, fontFamily: "'JetBrains Mono', monospace", fontSize: 12 }}>{POWER_BI_URL}</div>
        </Card>
      ) : null}
    </div>
  );
}

/* ═══════════════════════════════════════════════
   PAGE: SETTINGS
═══════════════════════════════════════════════ */
function Settings() {
  const [notifications, setNotifications] = useState({ critical: true, high: true, medium: false, weekly: true, modelUpdates: false });
  const [privacy, setPrivacy] = useState({ kAnon: true, differential: false, auditLog: true });

  const Toggle = ({ checked, onChange }) => (
    <div onClick={() => onChange(!checked)} style={{ width: 44, height: 24, borderRadius: 99, background: checked ? C.green : "rgba(255,255,255,0.12)", cursor: "pointer", position: "relative", transition: "background 0.2s", flexShrink: 0 }}>
      <div style={{ position: "absolute", top: 2, left: checked ? 22 : 2, width: 20, height: 20, borderRadius: "50%", background: "#fff", transition: "left 0.2s", boxShadow: "0 1px 4px rgba(0,0,0,0.3)" }} />
    </div>
  );

  const SettingRow = ({ label, desc, checked, onChange }) => (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "16px 0", borderBottom: `1px solid rgba(255,255,255,0.04)` }}>
      <div>
        <div style={{ fontSize: 13, color: C.text, fontWeight: 500 }}>{label}</div>
        {desc && <div style={{ fontSize: 12, color: C.textDim, marginTop: 3 }}>{desc}</div>}
      </div>
      <Toggle checked={checked} onChange={onChange} />
    </div>
  );

  return (
    <div style={{ animation: "fadeUp 0.4s ease", maxWidth: 800 }}>
      <h1 style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 26, color: C.text, letterSpacing: "-0.02em", marginBottom: 4 }}>Settings</h1>
      <p style={{ color: C.textDim, fontSize: 13, marginBottom: 28 }}>Configure notifications, privacy, and compliance options</p>

      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <Card style={{ padding: "24px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text, marginBottom: 4 }}>Notification Preferences</div>
          <div style={{ fontSize: 12, color: C.textDim, marginBottom: 16 }}>Choose which alerts you receive</div>
          <SettingRow label="Critical risk alerts" desc="Immediate notification for departments exceeding 80% burnout threshold" checked={notifications.critical} onChange={v => setNotifications(n => ({ ...n, critical: v }))} />
          <SettingRow label="High risk alerts" desc="Alerts when risk score exceeds 60%" checked={notifications.high} onChange={v => setNotifications(n => ({ ...n, high: v }))} />
          <SettingRow label="Medium risk alerts" desc="Weekly digest of medium-risk cases" checked={notifications.medium} onChange={v => setNotifications(n => ({ ...n, medium: v }))} />
          <SettingRow label="Weekly summary report" desc="Auto-generated PDF sent every Monday at 8 AM" checked={notifications.weekly} onChange={v => setNotifications(n => ({ ...n, weekly: v }))} />
          <SettingRow label="Model update notifications" desc="Alert when AI model is retrained with new data" checked={notifications.modelUpdates} onChange={v => setNotifications(n => ({ ...n, modelUpdates: v }))} />
        </Card>

        <Card style={{ padding: "24px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text, marginBottom: 4 }}>Privacy & Compliance</div>
          <div style={{ fontSize: 12, color: C.textDim, marginBottom: 16 }}>GDPR, anonymization, and audit controls</div>
          <SettingRow label="k-Anonymity enforcement" desc="Ensure all reports contain groups of ≥5 individuals before publishing" checked={privacy.kAnon} onChange={v => setPrivacy(p => ({ ...p, kAnon: v }))} />
          <SettingRow label="Differential privacy noise" desc="Add calibrated statistical noise to individual-level exports" checked={privacy.differential} onChange={v => setPrivacy(p => ({ ...p, differential: v }))} />
          <SettingRow label="Full audit logging" desc="Record every data access event with timestamp and user ID" checked={privacy.auditLog} onChange={v => setPrivacy(p => ({ ...p, auditLog: v }))} />
        </Card>

        <Card style={{ padding: "24px" }}>
          <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 15, color: C.text, marginBottom: 16 }}>AI Model Configuration</div>
          {[
            { label: "Active Prediction Models", val: "Random Forest, XGBoost, Neural Network" },
            { label: "NLP Engine", val: "HuggingFace BERT (multilingual)" },
            { label: "Retraining Frequency", val: "Weekly (Sundays, 2 AM)" },
            { label: "Data Sources", val: "Forms, HR absences, Academic records" },
            { label: "Model Confidence Threshold", val: "≥ 70% before alert triggered" },
          ].map(s => (
            <div key={s.label} style={{ display: "flex", justifyContent: "space-between", padding: "12px 0", borderBottom: `1px solid rgba(255,255,255,0.04)` }}>
              <span style={{ fontSize: 13, color: C.textMid }}>{s.label}</span>
              <span style={{ fontSize: 12, color: C.text, fontFamily: "'JetBrains Mono', monospace", textAlign: "right", maxWidth: 280 }}>{s.val}</span>
            </div>
          ))}
        </Card>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   SIDEBAR
═══════════════════════════════════════════════ */
const NAV = [
  { id: "dashboard", label: "Dashboard", icon: "layoutDash", roles: ["hr"] },
  { id: "ai", label: "AI Assistant", icon: "chatBubble", roles: ["hr", "student"] },
  { id: "form", label: "Data Collection", icon: "clipboardForm", roles: ["hr", "student"] },
  { id: "bi", label: "BI Dashboard", icon: "barChart", roles: ["hr"] },
  { id: "reports", label: "Reports", icon: "barChart", roles: ["hr"] },
  { id: "alerts", label: "Alerts", icon: "bell", badge: 3, roles: ["hr"] },
  { id: "settings", label: "Settings", icon: "settings", roles: ["hr"] },
];

function Sidebar({ page, setPage, role, account, onLogout }) {
  const visibleNav = NAV.filter(item => item.roles.includes(role));
  return (
    <aside style={{ width: 220, background: C.surface, borderRight: `1px solid ${C.border}`, display: "flex", flexDirection: "column", flexShrink: 0 }}>
      {/* Logo */}
      <div style={{ padding: "22px 20px 18px", borderBottom: `1px solid ${C.border}` }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div style={{ width: 36, height: 36, borderRadius: 11, background: "linear-gradient(135deg,#166534,#22c55e)", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 14px rgba(34,197,94,0.35)" }}>
            <Icon name="brain" size={18} color="#fff" />
          </div>
          <div>
            <div style={{ fontFamily: "'Syne', sans-serif", fontWeight: 800, fontSize: 14, color: C.text, letterSpacing: "-0.02em" }}>HealthAI <span style={{ color: C.green }}>BI</span></div>
            <div style={{ fontSize: 9, color: C.textDim, fontFamily: "'JetBrains Mono', monospace", marginTop: 1 }}>v2.1 · LIVE</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex: 1, padding: "16px 12px", display: "flex", flexDirection: "column", gap: 2 }}>
        <div style={{ fontSize: 9, fontWeight: 700, color: C.textDim, letterSpacing: "0.12em", padding: "0 10px", marginBottom: 8, fontFamily: "'JetBrains Mono', monospace" }}>MAIN MENU</div>
        {visibleNav.map(item => (
          <button key={item.id} onClick={() => setPage(item.id)} className="nav-link"
            style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, padding: "10px 12px", borderRadius: 10, border: "none", cursor: "pointer", textAlign: "left", background: page === item.id ? C.greenPale : "transparent", color: page === item.id ? C.green : C.textMid, fontWeight: page === item.id ? 600 : 400, fontSize: 13, borderLeft: `2px solid ${page === item.id ? C.green : "transparent"}`, transition: "all 0.15s" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
              <Icon name={item.icon} size={16} color={page === item.id ? C.green : C.textDim} />
              {item.label}
            </div>
            {item.badge && <Badge color="red">{item.badge}</Badge>}
          </button>
        ))}
      </nav>

      {/* User */}
      <div style={{ padding: "16px", borderTop: `1px solid ${C.border}` }}>
        <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 12 }}>
          <div style={{ width: 36, height: 36, borderRadius: "50%", background: "linear-gradient(135deg,#166534,#4ade80)", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "'Syne',sans-serif", fontWeight: 800, fontSize: 14, color: "#052e16" }}>A</div>
          <div>
            <div style={{ fontSize: 13, fontWeight: 600, color: C.text }}>{account?.email || "Signed in user"}</div>
            <div style={{ fontSize: 10, color: C.textDim }}>{role === "hr" ? "HR / Company admin" : "Student / Personal wellness"}</div>
          </div>
        </div>
        <div style={{ padding: "10px", background: C.greenPale, borderRadius: 10, border: `1px solid ${C.borderMid}` }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
            <LiveDot />
            <span style={{ fontSize: 10, color: C.green, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>{role === "hr" ? "HR MODE" : "STUDENT MODE"}</span>
          </div>
          <div style={{ fontSize: 10, color: C.textDim }}>{role === "hr" ? "1,284 emp · 3,421 students" : "Private wellness access"}<br />Last sync: 3 min ago</div>
        </div>
        {onLogout ? (
          <button onClick={onLogout} style={{ marginTop: 10, width: "100%", background: "transparent", border: `1px solid ${C.border}`, borderRadius: 10, padding: "9px 12px", color: C.textMid, fontSize: 12, cursor: "pointer" }}>
            Log out
          </button>
        ) : null}
      </div>
    </aside>
  );
}

/* ═══════════════════════════════════════════════
   TOPBAR
═══════════════════════════════════════════════ */
function Topbar({ page, role }) {
  const pageNames = { dashboard: "Dashboard", ai: "AI Assistant", form: "Data Collection", bi: "BI Dashboard", reports: "Reports", alerts: "Risk Alerts", settings: "Settings" };
  return (
    <div style={{ height: 60, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 28px", borderBottom: `1px solid ${C.border}`, background: `${C.surface}CC`, backdropFilter: "blur(12px)", flexShrink: 0 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span style={{ fontSize: 11, color: C.textDim }}>HealthAI BI</span>
        <Icon name="chevRight" size={13} color={C.textDim} />
        <span style={{ fontFamily: "'Syne', sans-serif", fontWeight: 700, fontSize: 14, color: C.text }}>{pageNames[page]}</span>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 7, background: C.greenPale, border: `1px solid ${C.borderMid}`, borderRadius: 99, padding: "5px 14px" }}>
          <LiveDot />
          <span style={{ fontSize: 11, color: C.green, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>{role === "hr" ? "LIVE PREDICTIVE ANALYSIS" : "PERSONAL WELLNESS MODE"}</span>
        </div>
        <div style={{ fontSize: 12, color: C.textDim, fontFamily: "'JetBrains Mono', monospace" }}>
          {new Date().toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric" })}
        </div>
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════
   APP ROOT
═══════════════════════════════════════════════ */
export default function App() {
  const [auth, setAuth] = useState(() => loadAuthSession());
  const [authReady, setAuthReady] = useState(false);
  const [page, setPage] = useState("dashboard");

  const pages = { dashboard: <Dashboard />, ai: <AIAssistant />, form: <ModelPredictionForm />, bi: <BIDashboard />, reports: <Reports />, alerts: <Alerts />, settings: <Settings /> };

  useEffect(() => {
    const bootstrap = async () => {
      const session = loadAuthSession();
      if (!session?.token) {
        setAuth(null);
        setAuthReady(true);
        return;
      }

      try {
        const user = await fetchCurrentUser(session.token);
        const merged = { ...session, user };
        saveAuthSession(merged);
        setAuth(merged);
      } catch {
        clearAuthSession();
        setAuth(null);
      } finally {
        setAuthReady(true);
      }
    };

    bootstrap();
  }, []);

  useEffect(() => {
    if (!auth?.user?.role) return;
    const allowedPages = getAllowedPagesForRole(auth.user.role);
    const savedPage = loadLastPageForRole(auth.user.role);
    setPage(allowedPages.includes(savedPage) ? savedPage : getDefaultPageForRole(auth.user.role));
  }, [auth?.user?.role]);

  useEffect(() => {
    if (!auth?.user?.role) return;
    const allowedPages = getAllowedPagesForRole(auth.user.role);
    if (allowedPages.includes(page)) {
      saveLastPageForRole(auth.user.role, page);
    }
  }, [auth?.user?.role, page]);

  const handleAuth = session => {
    saveAuthSession(session);
    setAuth(session);
    const role = session?.user?.role;
    const allowedPages = getAllowedPagesForRole(role);
    const savedPage = loadLastPageForRole(role);
    setPage(allowedPages.includes(savedPage) ? savedPage : getDefaultPageForRole(role));
  };

  const handleLogout = async () => {
    try {
      if (auth?.token) {
        await logoutAccount(auth.token);
      }
    } finally {
      clearAuthSession();
      setAuth(null);
      setPage("dashboard");
    }
  };

  const role = auth?.user?.role || "student";
  const allowedPages = getAllowedPagesForRole(role);
  const activePage = allowedPages.includes(page) ? page : getDefaultPageForRole(role);

  if (!authReady) {
    return (
      <>
        <style>{GLOBAL_CSS}</style>
        <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", background: C.bg, color: C.text }}>Loading session...</div>
      </>
    );
  }

  if (!auth) {
    return (
      <>
        <style>{GLOBAL_CSS}</style>
        <AuthPortal onAuth={handleAuth} />
      </>
    );
  }

  return (
    <>
      <style>{GLOBAL_CSS}</style>
      {/* Ambient glow */}
      <div style={{ position: "fixed", inset: 0, background: "radial-gradient(ellipse at 15% 50%, rgba(34,197,94,0.05) 0%, transparent 50%), radial-gradient(ellipse at 85% 20%, rgba(34,197,94,0.04) 0%, transparent 40%)", pointerEvents: "none", zIndex: 0 }} />
      <div style={{ position: "fixed", inset: 0, display: "flex", zIndex: 1 }}>
        <Sidebar page={activePage} setPage={setPage} role={role} account={auth.user} onLogout={handleLogout} />
        <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
          <Topbar page={activePage} role={role} />
          <main style={{ flex: 1, overflowY: "auto", padding: activePage === "ai" ? "24px 28px" : "28px 32px", display: "flex", flexDirection: "column" }}>
            <div style={{ flex: 1, ...(activePage === "ai" ? { display: "flex", flexDirection: "column" } : {}) }}>
              {pages[activePage]}
            </div>
          </main>
        </div>
      </div>
    </>
  );
}
