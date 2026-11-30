import { Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import Home from "./pages/Home.jsx";
import About from "./pages/About.jsx";
import HowItWorks from "./pages/HowItWorks.jsx";
import History from "./pages/History.jsx";
import ReportPage from "./pages/ReportPage.jsx";

export default function App() {
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/about" element={<About />} />
        <Route path="/how-it-works" element={<HowItWorks />} />
        <Route path="/history" element={<History />} />
        <Route path="/report/:id" element={<ReportPage />} />
        <Route path="*" element={<main className="container page"><h1>Page not found</h1></main>} />
      </Routes>
      <footer className="foot">Factora · Know What’s Real. Verify Before You Share.</footer>
    </>
  );
}
