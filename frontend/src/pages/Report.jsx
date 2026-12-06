import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../services/api";
import Navbar from "../components/Navbar";
import "../components/report/report.css";
import branding from "../config/branding";

const show = (value, suffix = "") => value == null ? "Unavailable" : `${value}${suffix}`;
const duration = (seconds) => seconds == null ? "In progress" : `${Math.floor(seconds / 60)}m ${seconds % 60}s`;

function Metric({ label, value, tone = "default" }) {
  return <article className={`ir-metric ir-${tone}`}><span>{label}</span><strong>{value}</strong></article>;
}

function Report() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState(null);
  const [coach, setCoach] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [reportResult, coachResult, historyResult] = await Promise.all([
        api.get(`/interview/${sessionId}/report`),
        api.get(`/interview/${sessionId}/ai-hiring-analysis`).catch(() => ({ data: null })),
        api.get("/interview/history").catch(() => ({ data: { assessments: [] } })),
      ]);
      setReport(reportResult.data); setCoach(coachResult.data); setHistory(historyResult.data.assessments || []);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "The assessment report could not be loaded.");
    } finally { setLoading(false); }
  }, [sessionId]);
  useEffect(() => { load(); }, [load]);

  const distribution = useMemo(() => {
    if (!report) return "#e2e8f0";
    const total = report.total_configured_questions || 1;
    const correct = report.correct_answers / total * 100;
    const incorrect = report.incorrect_answers / total * 100;
    const unanswered = report.unanswered_questions / total * 100;
    return `conic-gradient(#16a34a 0 ${correct}%,#dc2626 ${correct}% ${correct + incorrect}%,#94a3b8 ${correct + incorrect}% ${correct + incorrect + unanswered}%,#d97706 ${correct + incorrect + unanswered}% 100%)`;
  }, [report]);

  if (loading) return <div className="report-page"><Navbar /><main className="ir-shell"><div className="ir-state"><div className="assessment-loader" /><h2>Building your assessment report…</h2><p>Calculating verified metrics from submitted answers.</p></div></main></div>;
  if (error) return <div className="report-page"><Navbar /><main className="ir-shell"><div className="ir-state ir-error"><h2>Report unavailable</h2><p>{error}</p><button onClick={load}>Retry</button></div></main></div>;
  if (!report) return null;
  const scoreDegrees = (report.assessment_score || 0) * 3.6;

  return <div className="report-page"><Navbar /><main className="ir-shell">
    <header className="ir-header"><div><span className="ir-eyebrow">{branding.name} · Assessment Report</span><h1>{report.role}</h1><p>{report.difficulty} difficulty · Assessment #{report.assessment_id} · {report.completed_at ? new Date(report.completed_at).toLocaleString() : "Not completed"}</p></div><div className="ir-actions"><button className="ir-secondary" onClick={() => navigate("/dashboard")}>Dashboard</button><button onClick={() => window.print()}>Download PDF</button></div></header>
    <section className="ir-overview ir-card"><div className="ir-score" style={{ "--score": `${scoreDegrees}deg` }}><div><strong>{show(report.assessment_score, "%")}</strong><span>Assessment score</span></div></div><div className="ir-score-copy"><span className={`ir-badge ir-${report.evaluation_status}`}>{report.evaluation_status}</span><h2>{report.performance_classification}</h2><p>Technical performance is calculated independently from proctoring signals.</p></div><div className="ir-overview-grid"><Metric label="Average answer" value={show(report.average_answer_score, "/10")} /><Metric label="Accuracy" value={show(report.accuracy, "%")} /><Metric label="Completion" value={`${report.completion_percentage}%`} /><Metric label="Time taken" value={duration(report.total_time_seconds)} /></div></section>
    <section className="ir-metrics"><Metric label="Configured" value={report.total_configured_questions} /><Metric label="Attempted" value={report.attempted_questions} tone="blue" /><Metric label="Correct" value={report.correct_answers} tone="success" /><Metric label="Incorrect" value={report.incorrect_answers} tone="danger" /><Metric label="Unanswered" value={report.unanswered_questions} /><Metric label="Pending" value={report.pending_evaluations} tone="warning" /></section>
    <div className="ir-two-column">
      <section className="ir-card"><span className="ir-eyebrow">Answer distribution</span><h2>Outcome breakdown</h2><div className="ir-donut-wrap"><div className="ir-donut" style={{ background: distribution }}><span>{report.attempted_questions}/{report.total_configured_questions}</span></div><div className="ir-legend"><span><i className="green" />Correct · {report.correct_answers}</span><span><i className="red" />Incorrect · {report.incorrect_answers}</span><span><i className="gray" />Unanswered · {report.unanswered_questions}</span><span><i className="amber" />Pending · {report.pending_evaluations}</span></div></div></section>
      <section className="ir-card"><span className="ir-eyebrow">Technical skills</span><h2>Topic performance</h2>{report.topic_performance.length ? <div className="ir-topics">{report.topic_performance.map(topic => <div key={topic.topic}><div><strong>{topic.topic}</strong><span>{topic.correct}/{topic.questions} correct</span></div><div className="ir-bar"><i style={{ width: `${topic.topic_score || 0}%` }} /></div><b>{show(topic.topic_score, "%")}</b></div>)}</div> : <p className="ir-muted">No topic analytics are available.</p>}</section>
    </div>
    <section className="ir-card"><div className="ir-section-head"><div><span className="ir-eyebrow">Question review</span><h2>Answer-by-answer analysis</h2></div><span>{report.question_review.length} questions</span></div><div className="ir-reviews">{report.question_review.map(item => <details key={item.question_id}><summary><span>Q{item.question_number}</span><strong>{item.question_text}</strong><em className={`ir-result ir-${item.result}`}>{item.result}</em></summary><div className="ir-review-body"><div className="ir-tags"><span>{item.topic}</span><span>{item.difficulty}</span><span>{show(item.marks, " marks")}</span></div>{item.options?.map((option,index) => <div key={option} className={`ir-option ${index === item.candidate_option_index ? "selected" : ""} ${index === item.correct_option_index ? "correct" : ""}`}><b>{String.fromCharCode(65 + index)}</b><span>{option}</span>{index === item.candidate_option_index && <small>Your answer</small>}{index === item.correct_option_index && <small>Correct</small>}</div>)}{!item.options && <p><b>Your answer:</b> {item.candidate_answer || "Not answered"}</p>}{item.explanation && <div className="ir-explanation"><b>Explanation</b><p>{item.explanation}</p></div>}</div></details>)}</div></section>
    <div className="ir-two-column">
      <section className="ir-card"><span className="ir-eyebrow">Performance coach</span><h2>Evidence-based next steps</h2>{coach ? <><p>{coach.overall_performance_summary}</p><h3>Recommended topics</h3><div className="ir-tags">{coach.recommended_topics.map(item => <span key={item}>{item}</span>)}</div><h3>Practical exercises</h3><ul>{coach.practical_exercises.map(item => <li key={item}>{item}</li>)}</ul><small className="ir-muted">Source: {coach.source === "groq" ? "AI-generated from assessment metrics" : "Rule-based fallback"}</small></> : <p className="ir-muted">Coaching is currently unavailable.</p>}</section>
      <section className="ir-card"><span className="ir-eyebrow">Proctoring audit</span><h2>{report.integrity_status}</h2><p>Monitoring signals are review indicators, not confirmed misconduct.</p><div className="ir-mini-grid"><Metric label="Total events" value={report.proctoring.total_events} /><Metric label="High severity" value={report.proctoring.high_severity_events} tone="danger" /><Metric label="Medium severity" value={report.proctoring.medium_severity_events} tone="warning" /></div><div className="ir-event-list">{report.proctoring.events.map(event => <div key={event.id}><b>{event.type}</b><span>{event.description || "Monitoring signal recorded"}</span><time>{new Date(event.timestamp).toLocaleString()}</time></div>)}</div></section>
    </div>
    {coach?.preparation_roadmap?.length > 0 && <section className="ir-card"><span className="ir-eyebrow">7-day improvement roadmap</span><h2>Focused preparation plan</h2><div className="ir-roadmap">{coach.preparation_roadmap.map(day => <article key={day.day}><span>Day {day.day}</span><strong>{day.focus}</strong><p>{day.action}</p></article>)}</div></section>}
    <section className="ir-card"><span className="ir-eyebrow">Performance history</span><h2>Completed assessments</h2>{history.length ? <div className="ir-history">{history.slice(0,8).map(item => <div key={item.assessment_id}><time>{item.date ? new Date(item.date).toLocaleDateString() : "—"}</time><strong>{item.role}</strong><span>{item.difficulty}</span><b>{show(item.assessment_score, "%")}{item.improvement_vs_comparable != null && <small className={item.improvement_vs_comparable >= 0 ? "trend-up" : "trend-down"}>{item.improvement_vs_comparable >= 0 ? "+" : ""}{item.improvement_vs_comparable}%</small>}</b></div>)}</div> : <p className="ir-muted">No previous completed assessments are available.</p>}</section>
    <footer className="ir-footer-actions"><button className="ir-secondary" onClick={() => navigate("/dashboard")}>Back to Dashboard</button>{report.drive_id == null && <button onClick={() => navigate("/interview")}>Retake Assessment</button>}<button className="ir-secondary" onClick={() => document.querySelector(".ir-history")?.scrollIntoView({behavior:"smooth"})}>View History</button></footer>
  </main></div>;
}

export default Report;
