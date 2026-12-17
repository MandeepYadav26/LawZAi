import { useEffect, useState } from "react";
import { lowzaiApi } from "../services/api";

const VEHICLE_FILTERS = ["All", "Two-Wheeler", "Four-Wheeler", "Commercial"];

export default function TrafficLawPage() {
  const [categories, setCategories] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState("");
  const [vehicleType, setVehicleType] = useState("All");
  const [search, setSearch] = useState("");
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");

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
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <span className="text-xs font-bold uppercase tracking-wider text-saffron-600">
          Module A
        </span>
        <h1 className="mt-1 text-2xl font-bold text-slate-900">
          Comprehensive Traffic Law Explorer
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Filter Motor Vehicles Act, 1988 & CMVR provisions by category and vehicle class.
        </p>

        <div className="mt-4 flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search helmet, black film, HSRP, drunk driving, insurance..."
            className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2 text-sm"
          />
          <select
            value={vehicleType}
            onChange={(e) => setVehicleType(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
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
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              selectedSlug === ""
                ? "bg-navy-900 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            All 14 Categories
          </button>
          {categories.map((cat) => (
            <button
              key={cat.slug}
              type="button"
              onClick={() => setSelectedSlug(cat.slug)}
              className={`rounded-full px-3 py-1 text-xs font-medium ${
                selectedSlug === cat.slug
                  ? "bg-saffron-500 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {cat.name} ({cat.record_count})
            </button>
          ))}
        </div>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <div className="grid gap-4 md:grid-cols-2">
        {records.map((rec) => (
          <div key={rec.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="rounded bg-orange-50 px-2 py-0.5 text-xs font-semibold text-saffron-600">
                {rec.category}
              </span>
              <span className="text-xs text-slate-500">{rec.vehicle_type}</span>
            </div>
            <h3 className="mt-2 text-lg font-bold text-slate-900">{rec.topic}</h3>
            <p className="text-xs font-medium text-navy-800">
              {rec.act} — {rec.section}
            </p>
            <p className="mt-2 text-sm text-slate-700">{rec.summary}</p>
            {rec.penalties?.first_offense && (
              <p className="mt-3 rounded bg-slate-50 p-2 text-xs text-slate-800">
                <strong>Penalty:</strong> {rec.penalties.first_offense}
              </p>
            )}
            <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
              <span>Verified: {rec.last_verified}</span>
              <a href={rec.source_url} target="_blank" rel="noreferrer" className="text-navy-900 hover:underline">
                Official Source ↗
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
