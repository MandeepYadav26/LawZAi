import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Footer from "../components/Footer";
import { lowzaiApi } from "../services/api";

export default function IndianLawPage() {
  const [categories, setCategories] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState("");
  const [query, setQuery] = useState("");
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    lowzaiApi
      .getIndianLawCategories()
      .then(setCategories)
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    lowzaiApi
      .searchIndianLaws({
        module: "indian_law",
        category_slug: selectedSlug || undefined,
        q: query || undefined,
      })
      .then(setRecords)
      .catch((err) => setError(err.message));
  }, [selectedSlug, query]);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-obsidian-850 to-midnight-950 p-6 shadow-glow">
        <span className="text-xs font-semibold uppercase tracking-widest text-rosegold-300">
          Module B • 20 Legal Categories
        </span>
        <h1 className="mt-1.5 font-display text-2xl font-bold text-slate-100 sm:text-3xl">
          Complete <span className="text-gold-300">Indian Legal</span> Intelligence
        </h1>
        <p className="mt-1.5 text-sm text-slate-300">
          Central Indian legislation organized across 20 citizen-focused legal domains.
        </p>

        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search BNS, BNSS, Zero FIR, IT Act, RTI, Consumer Protection, Cheque Bounce..."
          className="mt-5 w-full rounded-xl border border-white/[0.1] bg-obsidian-950/90 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-400 focus:border-gold-400/60 focus:outline-none"
        />
      </div>

      {error && (
        <p className="rounded-xl border border-rosegold-500/40 bg-rosegold-600/15 p-3 text-sm text-rosegold-200">
          {error}
        </p>
      )}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {categories.map((cat) => {
          const active = selectedSlug === cat.slug;
          return (
            <button
              key={cat.slug}
              type="button"
              onClick={() => setSelectedSlug(active ? "" : cat.slug)}
              className={`rounded-2xl border p-4 text-left transition ${
                active
                  ? "border-gold-400/55 bg-midnight-900/90 shadow-glow"
                  : "border-white/[0.08] bg-obsidian-850/80 hover:border-rosegold-400/35"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className={`font-display text-sm font-bold ${active ? "text-gold-300" : "text-slate-100"}`}>
                  {cat.name}
                </span>
                <span className="rounded-full border border-white/[0.1] bg-obsidian-950 px-2.5 py-0.5 text-xs font-semibold text-rosegold-200">
                  {cat.record_count}
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">{cat.description}</p>
            </button>
          );
        })}
      </div>

      <div className="space-y-4">
        <h2 className="font-display text-lg font-bold text-gold-200">
          Indexed Provisions ({records.length})
        </h2>
        {records.length === 0 ? (
          <p className="rounded-2xl border border-dashed border-white/[0.1] bg-obsidian-900/60 p-6 text-sm text-slate-300">
            No indexed statutory records match this filter yet (central dataset expansion in progress).
          </p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {records.map((rec) => (
              <div
                key={rec.id}
                className="flex flex-col justify-between rounded-2xl border border-white/[0.08] bg-obsidian-850/90 p-5"
              >
                <div>
                  <span className="rounded-full border border-white/[0.08] bg-midnight-900 px-3 py-0.5 text-xs font-medium text-sky-300">
                    {rec.category}
                  </span>
                  <h3 className="mt-3 font-display text-lg font-bold text-slate-100">{rec.topic}</h3>
                  <p className="mt-0.5 text-xs font-medium text-gold-300">
                    {rec.act} — {rec.section}
                  </p>
                  <p className="mt-3 text-sm leading-relaxed text-slate-300">{rec.summary}</p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-white/[0.07] pt-3 text-xs">
                  <span className="text-slate-400">
                    {rec.jurisdiction} • Verified {rec.last_verified}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      navigate(`/?q=${encodeURIComponent(`Explain ${rec.act} ${rec.section}`)}`)
                    }
                    className="font-semibold text-gold-300 hover:text-rosegold-200"
                  >
                    Ask AI →
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <Footer />
    </div>
  );
}
