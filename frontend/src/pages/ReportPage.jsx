import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { getReport } from "../services/api.js";
import Report from "../components/Report.jsx";

export default function ReportPage() {
  const { id } = useParams();
  const { state } = useLocation();
  const [r, setR] = useState(state?.report || null);
  const [err, setErr] = useState("");
  useEffect(() => { if (!r) getReport(id).then(setR).catch((e) => setErr(e.message)); }, [id]);
  return (
    <main className="container page">
      <Link to="/" className="back">← Check another</Link>
      {err && <p className="error">{err}</p>}
      {!r && !err && <p className="muted">Loading report…</p>}
      {r && <Report r={r} />}
    </main>
  );
}
