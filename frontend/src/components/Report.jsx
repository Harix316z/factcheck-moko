import { useState } from "react";
import { VERDICTS } from "./verdict.js";

const ENGINE_NAMES = { google_factcheck: "Google Fact Check", gdelt: "GDELT news coverage", ml: "Local writing-style model", fever: "FEVER evidence check" };
const STATUS = { ok: "Worked", no_match: "No match", skipped: "Skipped", unavailable: "Unavailable", not_configured: "Not configured", not_implemented: "Not enabled yet" };

function FactCheck({ f }) {
  return (
    <li className="item">
      <p className="claim">“{f.claim}”</p>
      <p className="meta"><b>{f.publisher || "Unknown publisher"}</b> rated it <span className="chip">{f.rating || "no rating"}</span>{f.date && <> · {f.date}</>}</p>
      {f.url && <a href={f.url} target="_blank" rel="noopener noreferrer">Read the fact-check ↗</a>}
    </li>
  );
}

export default function Report({ r }) {
  const [copied, setCopied] = useState(false);
  const v = VERDICTS[r.verdict];
  const gd = r.engines.gdelt;
  const widelyReported = r.verdict === "UNVERIFIED" && r.fact_checks.length === 0 && gd?.status === "ok" && gd.domains >= 3;

  const copy = async () => {
    const lines = [`Factora report: ${v.label}`, r.headline, "", r.summary, ...r.reasons.map((x) => `- ${x}`), "",
      ...r.fact_checks.map((f) => `${f.publisher}: ${f.rating} - ${f.url}`)];
    try { await navigator.clipboard.writeText(lines.join("\n")); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { alert("Could not copy automatically."); }
  };

  return (
    <article className="report">
      <div className={`verdict ${v.color}`}>
        <span className="vicon">{v.icon}</span>
        <div><small>Verification result</small><h2>{v.label}</h2></div>
        <button className="btn ghost" onClick={copy}>{copied ? "Copied ✓" : "Copy report"}</button>
      </div>

      <section className="card">
        <h3>What was checked</h3>
        <p className="headline">{r.headline}</p>
        {r.source_url && <a href={r.source_url} target="_blank" rel="noopener noreferrer">Open original article ↗</a>}
        <h3>In simple words</h3>
        <p>{r.summary}</p>
        {widelyReported && (
          <p><span className="pill">Widely reported, but not fact-checked</span>{" "}
            <span className="muted">Related articles were found from {gd.domains} different publishers, so this story is not isolated. Coverage alone does not prove it is true, so please confirm it with a source you trust.</span></p>
        )}
        {r.reasons.length > 0 && <ul className="reasons">{r.reasons.map((x, i) => <li key={i}>{x}</li>)}</ul>}
      </section>

      <div className="two">
        <section className="card">
          <h3>Supporting evidence</h3>
          {r.supporting.length ? <ul className="list">{r.supporting.map((f, i) => <FactCheck key={i} f={f} />)}</ul> : <p className="muted">No supporting fact-checks found.</p>}
        </section>
        <section className="card">
          <h3>Contradicting evidence</h3>
          {r.contradicting.length ? <ul className="list">{r.contradicting.map((f, i) => <FactCheck key={i} f={f} />)}</ul> : <p className="muted">No contradicting fact-checks found.</p>}
        </section>
      </div>

      {r.other_fact_checks.length > 0 && (
        <section className="card"><h3>Loosely related fact-checks</h3><p className="muted">These cover a similar topic but do not closely match your claim, so they were not used for the verdict.</p>
          <ul className="list">{r.other_fact_checks.map((f, i) => <FactCheck key={i} f={f} />)}</ul></section>
      )}

      <section className="card">
        <h3>Related news coverage</h3>
        <p className="muted">Many articles about a story do not prove it is true. Use them to compare publishers.</p>
        {r.related_articles.length ? (
          <ul className="list">{r.related_articles.slice(0, 10).map((a, i) => (
            <li className="item" key={i}><a href={a.url} target="_blank" rel="noopener noreferrer">{a.title || a.url}</a>
              <p className="meta">{a.domain}{a.date && <> · {a.date}</>}{a.language && <> · {a.language}</>}</p></li>))}</ul>
        ) : <p className="muted">No related articles available.</p>}
      </section>

      <section className="card">
        <h3>How each engine did</h3>
        <ul className="engines">
          {Object.entries(r.engines).map(([k, e]) => (
            <li key={k}><div><b>{ENGINE_NAMES[k]}</b><span className={`pill ${e.status}`}>{STATUS[e.status] || e.status}</span></div>
              <p className="muted">{e.detail}</p>
              {k === "ml" && e.status === "ok" && <p className="muted">Model said “{e.label}” (raw score {e.model_score}; accuracy on its own test set: {e.held_out_accuracy}). That accuracy does not apply to news about new events.</p>}
            </li>))}
        </ul>
        {r.unavailable_services.length > 0 && <p className="warn">Some services were unavailable, so this result may be less complete.</p>}
      </section>
    </article>
  );
}
