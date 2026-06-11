import { useState } from "react";
import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const initialResult = null;

function getScoreTone(score) {
  if (score >= 80) {
    return "good";
  }
  if (score >= 60) {
    return "medium";
  }
  return "low";
}

function StatCard({ label, value, accent }) {
  return (
    <div className="stat-card">
      <span className="stat-label">{label}</span>
      <strong className="stat-value" style={{ color: accent }}>
        {value}
      </strong>
    </div>
  );
}

function ScoreBar({ item }) {
  const tone = getScoreTone(item.score);

  return (
    <article className={`score-bar-card tone-${tone}`}>
      <div className="score-bar-header">
        <div>
          <h3>{item.label}</h3>
          <p>{item.summary}</p>
        </div>
        <strong>{item.score}%</strong>
      </div>
      <div className="score-track" aria-hidden="true">
        <div className="score-fill" style={{ width: `${item.score}%` }} />
      </div>
    </article>
  );
}

function FeedbackCard({ item }) {
  return (
    <article className="feedback-card">
      <div className="feedback-header">
        <h3>{item.category}</h3>
        <span>{item.score}%</span>
      </div>
      <p>{item.summary}</p>
      <ul>
        {item.details.map((detail) => (
          <li key={detail}>{detail}</li>
        ))}
      </ul>
    </article>
  );
}

export default function App() {
  const [file, setFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(initialResult);

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!file) {
      setError("Please upload a resume in PDF, DOCX, or TXT format.");
      return;
    }

    setLoading(true);
    setError("");

    const formData = new FormData();
    formData.append("resume", file);
    formData.append("job_description", jobDescription);

    try {
      const response = await axios.post(`${API_BASE_URL}/api/analyze`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      setResult(response.data);
    } catch (requestError) {
      const message =
        requestError.response?.data?.detail ||
        "Something went wrong while analyzing the resume.";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const weakestArea = result?.score_breakdown
    ?.slice()
    .sort((left, right) => left.score - right.score)?.[0];

  return (
    <div className="page-shell">
      <div className="hero-glow hero-glow-left" />
      <div className="hero-glow hero-glow-right" />

      <main className="layout">
        <section className="hero">
          <p className="eyebrow">Python + NLP + React</p>
          <h1>AI Resume Analyzer with ATS scoring that feels useful, not generic.</h1>
          <p className="hero-copy">
            Upload a resume, paste a job description, and get ATS-style keyword
            matching, formatting validation, readability scoring, and clear
            improvement tips in seconds.
          </p>
        </section>

        <section className="panel input-panel">
          <form onSubmit={handleSubmit}>
            <label className="field">
              <span>Resume Upload</span>
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                onChange={(event) => setFile(event.target.files?.[0] || null)}
              />
            </label>

            <label className="field">
              <span>Target Job Description</span>
              <textarea
                rows="8"
                placeholder="Paste the job description here to compare keyword relevance and ATS compatibility."
                value={jobDescription}
                onChange={(event) => setJobDescription(event.target.value)}
              />
            </label>

            <button type="submit" className="primary-button" disabled={loading}>
              {loading ? "Analyzing..." : "Analyze Resume"}
            </button>
          </form>

          {error ? <div className="error-banner">{error}</div> : null}
        </section>

        <section className="panel output-panel">
          {result ? (
            <>
              <div className="stats-grid">
                <StatCard label="Overall Score" value={`${result.overall_score}%`} accent="#0f766e" />
                <StatCard label="ATS Compatibility" value={`${result.ats_compatibility}%`} accent="#b45309" />
                <StatCard label="Readability" value={`${result.readability_score}%`} accent="#7c3aed" />
                <StatCard label="Extraction Confidence" value={`${result.extraction_confidence}%`} accent="#1d4ed8" />
              </div>

              <div className="panel spotlight-panel">
                <div>
                  <p className="eyebrow">Analysis Snapshot</p>
                  <h2>Where this resume is strongest and where ATS score can still grow.</h2>
                </div>
                <div className="spotlight-copy">
                  <p>
                    {result.matched_keywords.length
                      ? `Strongest keyword alignment detected around ${result.matched_keywords.slice(0, 4).join(", ")}.`
                      : "No strong keyword alignment was detected from the provided job description yet."}
                  </p>
                  <p>
                    {weakestArea
                      ? `Lowest scoring area: ${weakestArea.label}. Focus there first for the fastest score lift.`
                      : "Upload a resume and job description to unlock the detailed score breakdown."}
                  </p>
                </div>
              </div>

              <div className="breakdown-grid">
                {result.score_breakdown.map((item) => (
                  <ScoreBar key={item.label} item={item} />
                ))}
              </div>

              <div className="keyword-grid">
                <div>
                  <h2>Matched Keywords</h2>
                  <div className="chip-wrap">
                    {result.matched_keywords.length ? (
                      result.matched_keywords.map((keyword) => (
                        <span key={keyword} className="chip chip-positive">
                          {keyword}
                        </span>
                      ))
                    ) : (
                      <p className="muted">No strong matches detected yet.</p>
                    )}
                  </div>
                </div>

                <div>
                  <h2>Missing Keywords</h2>
                  <div className="chip-wrap">
                    {result.missing_keywords.length ? (
                      result.missing_keywords.map((keyword) => (
                        <span key={keyword} className="chip chip-warning">
                          {keyword}
                        </span>
                      ))
                    ) : (
                      <p className="muted">No major keyword gaps found.</p>
                    )}
                  </div>
                </div>
              </div>

              <div className="section-row">
                <div>
                  <h2>Detected Sections</h2>
                  <p>{result.detected_sections.join(", ") || "No standard sections detected."}</p>
                </div>
                <div>
                  <h2>Word Count</h2>
                  <p>{result.word_count}</p>
                </div>
              </div>

              <div className="feedback-grid">
                {result.feedback.map((item) => (
                  <FeedbackCard key={item.category} item={item} />
                ))}
              </div>

              <div className="suggestions-panel">
                <h2>Actionable Suggestions</h2>
                <ul>
                  {result.suggestions.map((suggestion) => (
                    <li key={suggestion}>{suggestion}</li>
                  ))}
                </ul>
              </div>

              <div className="preview-panel">
                <h2>Resume Text Preview</h2>
                <pre>{result.preview_text}</pre>
              </div>
            </>
          ) : (
            <div className="empty-state">
              <h2>Results will appear here</h2>
              <p>
                The analyzer returns an overall ATS score, keyword insights,
                readability metrics, section detection, and improvement guidance.
              </p>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
