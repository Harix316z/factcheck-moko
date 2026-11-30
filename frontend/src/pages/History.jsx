import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getHistory, clearHistory } from "../services/api.js";
import { VERDICTS } from "../components/verdict.js";

export default function History() {
  const [items, setItems] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { getHistory().then(setItems).catch((e) => setErr(e.message)); }, []);
  const clear = async () => {
    if (!confirm("Delete all your saved reports?")) return;
    try { await clearHistory(); setItems([]); } catch (e) { setErr(e.message); }
  };
  return (
    <main className="container page">
      <div className="row"><h1>Your history</h1>{items?.length > 0 && <button className="btn ghost danger" onClick={clear}>Clear history</button>}</div>
      {err && <p className="error">{err}</p>}
      {!items && !err && <p className="muted">Loading…</p>}
      {items?.length === 0 && <div className="card"><p>No checks yet. <Link to="/">Verify your first news item.</Link></p></div>}
      <ul className="hist">
        {items?.map((i) => (
          <li key={i.id}><Link className="card hist-item" to={`/report/${i.id}`}>
            <span className={`dot ${VERDICTS[i.verdict].color}`}>{VERDICTS[i.verdict].label}</span>
            <span className="h">{i.headline}</span><small>{new Date(i.created_at).toLocaleString()}</small></Link></li>))}
      </ul>
    </main>
  );
}
