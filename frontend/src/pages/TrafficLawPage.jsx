import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Footer from "../components/Footer";
import { lowzaiApi } from "../services/api";

const VEHICLE_FILTERS = ["All", "Two-Wheeler", "Four-Wheeler", "Commercial"];

export default function TrafficLawPage() {
  const [categories, setCategories] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState("");
  const [vehicleType, setVehicleType] = useState("All");
  const [search, setSearch] = useState("");
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    lowzaiApi
      .getTrafficCategories()
      .then(setCategories)
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    lowzaiApi
      .getTrafficLaws({
        category_slug: selectedSlug || undefined,
        vehicle_type: vehicleType,
        q: search || undefined,
      })
      .then(setRecords)
      .catch((err) => setError(err.message));
  }, [selectedSlug, vehicleType, search]);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-obsidian-850 to-midnight-950 p-6 shadow-glow">
        <span className="text-xs font-semibold uppercase tracking-widest text-rosegold-300">
          Module A • Motor Vehicles Act & CMVR
        </span>
        <h1 className="mt-1.5 font-display text-2xl font-bold text-slate-100 sm:text-3xl">
          Comprehensive <span className="text-gold-300">Traffic Law</span> Explorer
        </h1>
        <p className="mt-1.5 text-sm text-slate-300">
          Filter Indian traffic provisions and fines by category and vehicle class.
        </p>

        <div className="mt-5 flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search helmet, black film, HSRP, drunk driving, insurance..."
            className="flex-1 rounded-xl border border-white/[0.1] bg-obsidian-950/90 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-400 focus:border-gold-400/60 focus:outline-none"
          />
          <select
            value={vehicleType}
            onChange={(e) => setVehicleType(e.target.value)}
            className="rounded-xl border border-white/[0.1] bg-obsidian-950 px-4 py-2.5 text-sm font-medium text-gold-200 focus:border-gold-400/60 focus:outline-none"
          >
            {VEHICLE_FILTERS.map((v) => (
              <option key={v} value={v}>
                Vehicle: {v}
              </option>
            ))}
          </select>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setSelectedSlug("")}
            className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
              selectedSlug === ""
                ? "bg-gradient-to-r from-gold-400 to-rosegold-400 font-semibold text-obsidian-950"
                : "border border-white/[0.08] bg-obsidian-900 text-slate-300 hover:border-gold-400/40"
            }`}
          >
            All 14 Categories
          </button>
          {categories.map((cat) => (
            <button
              key={cat.slug}
              type="button"
              onClick={() => setSelectedSlug(cat.slug)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                selectedSlug === cat.slug
                  ? "bg-gradient-to-r from-gold-400 to-rosegold-400 font-semibold text-obsidian-950"
                  : "border border-white/[0.08] bg-obsidian-900 text-slate-300 hover:border-rosegold-400/40 hover:text-rosegold-200"
              }`}
            >
              {cat.name} ({cat.record_count})
            </button>
          ))}
        </div>
      </div>

      {error && (
        <p className="rounded-xl border border-rosegold-500/40 bg-rosegold-600/15 p-3 text-sm text-rosegold-200">
          {error}
        </p>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {records.map((rec) => (
          <div
            key={rec.id}
            className="flex flex-col justify-between rounded-2xl border border-white/[0.08] bg-obsidian-850/90 p-5 transition hover:border-gold-400/35"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="rounded-full border border-gold-500/30 bg-gold-500/10 px-3 py-0.5 text-xs font-medium text-gold-300">
                  {rec.category}
                </span>
                <span className="text-xs font-medium text-rosegold-200">{rec.vehicle_type}</span>
              </div>
              <h3 className="mt-3 font-display text-lg font-bold text-slate-100">{rec.topic}</h3>
              <p className="mt-0.5 text-xs font-medium text-sky-300">
                {rec.act} — {rec.section}
              </p>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">{rec.summary}</p>
              {rec.penalties?.first_offense && (
                <p className="mt-3.5 rounded-xl border border-white/[0.07] bg-obsidian-950/80 p-3 text-[13px] leading-relaxed text-slate-200">
                  <strong className="text-gold-300">Penalty:</strong> {rec.penalties.first_offense}
                </p>
              )}
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-white/[0.07] pt-3 text-xs">
              <span className="text-slate-400">Verified: {rec.last_verified}</span>
              <div className="flex items-center gap-3.5">
                <a
                  href={rec.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-slate-300 hover:text-gold-300"
                >
                  Source ↗
                </a>
                <button
                  type="button"
                  onClick={() =>
                    navigate(`/?q=${encodeURIComponent(`Explain ${rec.topic} (${rec.section})`)}`)
                  }
                  className="font-semibold text-gold-300 hover:text-rosegold-200"
                >
                  Ask AI →
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      <Footer />
    </div>
  );
}
