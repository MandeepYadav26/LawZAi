import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

const SAMPLE_QUESTIONS = [
  "What is the fine for black film on car windows?",
  "Bina helmet bike chalane pe kitna challan hai?",
  "Can police refuse to file a Zero FIR?",
  "What is the punishment for cheque bounce under Section 138?",
  "How to file a complaint for online cyber scam or identity theft?",
];

export default function HomePage() {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  const handleSearch = (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    navigate(`/chat?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <div className="space-y-12">
      <section className="rounded-2xl bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 px-6 py-12 text-white shadow-lg sm:px-10">
        <div className="mx-auto max-w-3xl text-center">
          <span className="inline-block rounded-full bg-saffron-500/20 px-3 py-1 text-xs font-semibold text-orange-200">
            Retrieval-Augmented Generation • Grounded in Indian Statutes
          </span>
          <h1 className="mt-4 text-3xl font-bold tracking-tight sm:text-5xl">
            Understand Indian Laws & Traffic Rules in Plain Language
          </h1>
          <p className="mt-4 text-sm text-slate-200 sm:text-base">
            Ask LowZAI in simple English or Hindi/Hinglish. Get structured, source-cited
            answers covering Acts, Sections, Supreme Court rulings, penalties, exceptions,
            and official government portals.
          </p>

          <form onSubmit={handleSearch} className="mt-7 flex flex-col gap-2 sm:flex-row">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask a legal question (e.g., What is the fine for black film on car windows?)"
              className="flex-1 rounded-lg border border-white/20 bg-white px-4 py-3 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-saffron-500"
            />
            <button
              type="submit"
              className="rounded-lg bg-saffron-500 px-6 py-3 text-sm font-semibold text-white transition hover:bg-saffron-600"
            >
              Ask LowZAI
            </button>
          </form>

          <div className="mt-5 flex flex-wrap justify-center gap-2">
            {SAMPLE_QUESTIONS.map((sample) => (
              <button
                key={sample}
                type="button"
                onClick={() => navigate(`/chat?q=${encodeURIComponent(sample)}`)}
                className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-200 transition hover:bg-white/20"
              >
                {sample}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <span className="text-xs font-bold uppercase tracking-wider text-saffron-600">
            Module A
          </span>
          <h2 className="mt-1 text-xl font-bold text-slate-900">
            Comprehensive Traffic Law AI
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Explore 14 categories including Helmet & Safety, Black Film, HSRP Number Plates,
            Vehicle Modifications, Drunk Driving, Vehicle Documents, and Commercial Permits under
            the Motor Vehicles Act, 1988 & CMVR, 1989.
          </p>
          <Link
            to="/traffic"
            className="mt-4 inline-block text-sm font-semibold text-navy-900 hover:text-saffron-600"
          >
            Explore Traffic Laws →
          </Link>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <span className="text-xs font-bold uppercase tracking-wider text-navy-800">
            Module B
          </span>
          <h2 className="mt-1 text-xl font-bold text-slate-900">
            Complete Indian Legal AI (20 Categories)
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Covers Criminal Laws (BNS 2023), Police & Legal Procedures (BNSS 2023), Constitutional
            Rights, Cybercrime (IT Act 2000), Consumer Protection, Women's & Children's Rights,
            Banking, RTI, IP, and Environmental Laws.
          </p>
          <Link
            to="/laws"
            className="mt-4 inline-block text-sm font-semibold text-navy-900 hover:text-saffron-600"
          >
            Browse 20 Categories →
          </Link>
        </div>
      </section>
    </div>
  );
}
