import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { verify } from "../services/api.js";

export default function Home() {
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    if (!text.trim() && !url.trim()) return setErr("Please paste some news text or enter an article link.");
    if (url.trim() && !/^https?:\/\/\S+\.\S+/.test(url.trim())) return setErr("That link doesn't look right. It should start with http:// or https://");
    setLoading(true);
    try {
      const report = await verify(url.trim() ? { url: url.trim() } : { text: text.trim() });
      nav(`/report/${report.id}`, { state: { report } });
    } catch (ex) { setErr(ex.message); setLoading(false); }
  };

  return (
    <main className="container hero">
      <h1>Don’t Believe Everything You Read.</h1>
      <p className="lead">Factora helps you examine news and verify claims by checking existing fact-checks, comparing news coverage and analysing the writing itself.</p>
      <form className="card form" onSubmit={submit}>
        <label htmlFor="text">Paste a headline or news text</label>
        <textarea id="text" rows="6" value={text} onChange={(e) => setText(e.target.value)} disabled={loading || !!url.trim()} placeholder="e.g. Government announces all schools will close next week…" maxLength={10000} />
        <div className="or"><span>or</span></div>
        <label htmlFor="url">Enter a news article link</label>
        <input id="url" type="url" value={url} onChange={(e) => setUrl(e.target.value)} disabled={loading} placeholder="https://example.com/news/article" />
        {err && <p className="error" role="alert">{err}</p>}
        <button className="btn primary big" disabled={loading}>{loading ? <><span className="spinner" /> Checking sources… this can take up to 30 seconds</> : "Verify News"}</button>
        <p className="privacy">🔒 Privacy: what you submit is sent to our server and to fact-check and news search services to be analysed. Reports are saved against an anonymous ID in your browser so you can see your history; you can clear it any time.</p>
      </form>
    </main>
  );
}
