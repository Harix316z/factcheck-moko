const steps = [
  ["Google Fact Check", "Searches reviews already published by fact-checking organisations. Only close matches count toward the verdict."],
  ["GDELT news search", "Finds related articles from many publishers so you can compare coverage. Coverage is context, not proof."],
  ["Writing-style model", "A local machine-learning model trained on a public dataset looks at how the text is written. It is a weak hint and never decides the verdict alone."],
  ["FEVER evidence check", "Planned: research-grade claim-vs-evidence checking (Supported / Refuted / Not enough info). Not enabled in this version."],
];
export default function HowItWorks() {
  return (
    <main className="container page prose">
      <h1>How it works</h1>
      <p>Each engine runs independently. If one fails, the others still report.</p>
      <ol className="steps">{steps.map(([t, d]) => <li key={t}><b>{t}</b><p>{d}</p></li>)}</ol>
      <h3>The four results</h3>
      <p><b className="t green">Authentic</b> – credible fact-checks support it. <b className="t red">Fake</b> – fact-checkers contradict it. <b className="t orange">Misleading</b> – partly true, context missing. <b className="t amber">Unverified</b> – not enough reliable evidence.</p>
    </main>
  );
}
