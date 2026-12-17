import { useEffect, useState } from "react";
import { lowzaiApi } from "../services/api";

export default function IndianLawPage() {
  const [categories, setCategories] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState("");
  const [query, setQuery] = useState("");
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");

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
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <span className="text-xs font-bold uppercase tracking-wider text-navy-800">
          Module B
        </span>
        <h1 className="mt-1 text-2xl font-bold text-slate-900">
          Complete Indian Legal Intelligence (20 Categories)
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Central Indian legislation organized across 20 citizen-focused categories.
        </p>

        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search BNS, BNSS, Zero FIR, IT Act, RTI, Consumer Protection, Cheque Bounce..."
          className="mt-4 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm"
        />
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {categories.map((cat) => (
          <button
            key={cat.slug}
            type="button"
            onClick={() => setSelectedSlug(selectedSlug === cat.slug ? "" : cat.slug)}
            className={`rounded-xl border p-4 text-left transition ${
              selectedSlug === cat.slug
                ? "border-saffron-500 bg-orange-50/40 shadow-sm"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-slate-900">{cat.name}</span>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                {cat.record_count}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-500">{cat.description}</p>
          </button>
        ))}
      </div>

      <div className="space-y-4">
        <h2 className="text-lg font-bold text-slate-900">
          Indexed Provisions ({records.length})
        </h2>
        {records.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-500">
            No indexed statutory records match this filter yet (central dataset expansion in progress).
          </p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {records.map((rec) => (
              <div key={rec.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <span className="rounded bg-blue-50 px-2 py-0.5 text-xs font-semibold text-navy-900">
                  {rec.category}
                </span>
                <h3 className="mt-2 text-lg font-bold text-slate-900">{rec.topic}</h3>
                <p className="text-xs font-medium text-slate-600">
                  {rec.act} — {rec.section}
                </p>
                <p className="mt-2 text-sm text-slate-700">{rec.summary}</p>
                <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
                  <span>Jurisdiction: {rec.jurisdiction}</span>
                  <span>Verified: {rec.last_verified}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
