export default function LegalAnswerCard({ result }) {
  if (!result) return null;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              result.grounded
                ? "bg-emerald-50 text-emerald-700"
                : "bg-amber-50 text-amber-800"
            }`}
          >
            {result.grounded ? "Verified Source Grounded" : "Outside Indexed Coverage"}
          </span>
          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
            {result.category}
          </span>
          <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700">
            Jurisdiction: {result.jurisdiction}
          </span>
        </div>
        {result.last_verified && (
          <span className="text-xs text-slate-500">
            Last verified: {result.last_verified}
          </span>
        )}
      </div>

      <p className="text-sm leading-relaxed text-slate-800">{result.answer_summary}</p>

      {result.grounded && (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <InfoBlock title="Applicable Law & Regulations" items={result.applicable_law} />
          <InfoBlock title="Relevant Legal Provisions" items={result.relevant_provisions} />
          <InfoBlock title="Applicable Penalties" items={result.applicable_penalties} />
          <InfoBlock title="Supreme Court Judgments" items={result.supreme_court_judgments} />
          <InfoBlock title="Exceptions" items={result.exceptions} />
          <InfoBlock title="State-Specific Rules" items={result.state_specific_rules} />
        </div>
      )}

      {result.official_sources?.length > 0 && (
        <div className="mt-4 border-t border-slate-100 pt-3">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Official Government Sources
          </p>
          <div className="mt-1.5 flex flex-wrap gap-2">
            {result.official_sources.map((src, idx) => (
              <a
                key={`${src.url}-${idx}`}
                href={src.url}
                target="_blank"
                rel="noreferrer"
                className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-navy-900 hover:bg-slate-200"
              >
                {src.source} ↗
              </a>
            ))}
          </div>
        </div>
      )}

      <p className="mt-4 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600">
        {result.disclaimer}
      </p>
    </div>
  );
}

function InfoBlock({ title, items }) {
  if (!items || items.length === 0) return null;
  return (
    <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
        {title}
      </h4>
      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-slate-800">
        {items.map((item, idx) => (
          <li key={idx}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
