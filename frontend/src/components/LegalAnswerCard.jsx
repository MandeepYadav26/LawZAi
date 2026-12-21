import { useState } from "react";

function renderInlineBold(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-gold-200">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return part;
  });
}

function FormattedProse({ text }) {
  if (!text) return null;
  const blocks = String(text)
    .split(/\n{2,}/)
    .map((b) => b.trim())
    .filter(Boolean);

  return (
    <div className="space-y-3.5 text-[15.5px] leading-[1.75] text-slate-200">
      {blocks.map((block, bIdx) => {
        const lines = block.split("\n").map((l) => l.trim()).filter(Boolean);
        const isList = lines.length > 0 && lines.every((l) => /^([-*]|\d+\.)\s+/.test(l));

        if (isList) {
          return (
            <ul key={bIdx} className="list-disc space-y-1.5 pl-5 text-[15px] leading-relaxed text-slate-200">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInlineBold(line.replace(/^([-*]|\d+\.)\s+/, ""))}</li>
              ))}
            </ul>
          );
        }

        return (
          <p key={bIdx} className="whitespace-pre-line">
            {renderInlineBold(block)}
          </p>
        );
      })}
    </div>
  );
}

export default function LegalAnswerCard({ result, onFollowUp }) {
  const [copied, setCopied] = useState(false);

  if (!result) return null;

  const handleCopy = () => {
    const lines = [
      result.answer_summary,
      ...(result.relevant_provisions?.length
        ? [`Provisions: ${result.relevant_provisions.join("; ")}`]
        : []),
      ...(result.applicable_penalties?.length
        ? [`Penalties: ${result.applicable_penalties.join("; ")}`]
        : []),
    ];
    navigator.clipboard?.writeText(lines.join("\n\n"));
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const isSuggestions = result.engine_mode === "topic_suggestions";

  return (
    <div className="rounded-2xl border border-white/[0.07] bg-obsidian-900/55 p-5 shadow-glow backdrop-blur-md sm:p-6">
      {/* Subtle Status Header */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2.5 pb-2">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
              result.grounded
                ? "border-gold-400/35 bg-gold-500/10 text-gold-300"
                : isSuggestions
                  ? "border-sky-300/35 bg-sky-500/10 text-sky-200"
                  : "border-rosegold-400/35 bg-rosegold-500/10 text-rosegold-300"
            }`}
          >
            <span className="h-1.5 w-1.5 rounded-full bg-current" />
            {result.grounded
              ? "Verified Indian Law"
              : isSuggestions
                ? "Suggested Questions"
                : "Outside Indexed Coverage"}
          </span>
          <span className="rounded-full border border-white/[0.08] bg-midnight-900/80 px-3 py-1 text-xs font-medium text-slate-200">
            {result.category}
          </span>
          <span className="rounded-full border border-rosegold-400/20 bg-rosegold-500/10 px-3 py-1 text-xs font-medium text-rosegold-200">
            {result.jurisdiction}
          </span>
        </div>

        <div className="flex items-center gap-3">
          {result.last_verified && (
            <span className="text-xs text-slate-400">
              Verified {result.last_verified}
            </span>
          )}
          <button
            type="button"
            onClick={handleCopy}
            className="rounded-lg border border-white/[0.09] bg-obsidian-900 px-2.5 py-1 text-xs font-medium text-slate-300 transition hover:border-gold-400/40 hover:text-gold-200"
          >
            {copied ? "Copied ✓" : "Copy"}
          </button>
        </div>
      </div>

      {/* Main Conversational Prose */}
      <FormattedProse text={result.answer_summary} />

      {/* Structured Legal Reference Grid */}
      {result.grounded && (
        <div className="mt-6 grid gap-3.5 sm:grid-cols-2">
          <InfoBlock title="Applicable Law" items={result.applicable_law} accent="gold" />
          <InfoBlock title="Relevant Sections & Rules" items={result.relevant_provisions} accent="blue" />
          <InfoBlock title="Applicable Penalties" items={result.applicable_penalties} accent="rose" />
          <InfoBlock title="Supreme Court Judgments" items={result.supreme_court_judgments} accent="gold" />
          <InfoBlock title="Exceptions" items={result.exceptions} accent="blue" />
          <InfoBlock title="State-Specific Notes" items={result.state_specific_rules} accent="rose" />
        </div>
      )}

      {/* Official Sources */}
      {result.official_sources?.length > 0 && (
        <div className="mt-5 flex flex-wrap items-center gap-2 pt-2">
          <span className="mr-1 text-xs font-medium text-slate-400">Sources:</span>
          {result.official_sources.map((src, idx) => (
            <a
              key={`${src.url}-${idx}`}
              href={src.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-gold-500/20 bg-obsidian-900 px-3 py-1 text-xs font-medium text-gold-300 transition hover:border-gold-400/50 hover:bg-midnight-900"
            >
              {src.source} ↗
            </a>
          ))}
        </div>
      )}

      {/* Suggested Follow-up Prompts */}
      {result.follow_up_suggestions?.length > 0 && onFollowUp && (
        <div className="mt-4 flex flex-wrap items-center gap-2 pt-1">
          <span className="mr-1 text-xs font-medium text-slate-400">
            {isSuggestions ? "Try asking:" : "Follow-up:"}
          </span>
          {result.follow_up_suggestions.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => onFollowUp(q)}
              className="rounded-full border border-rosegold-400/25 bg-midnight-900/60 px-3 py-1 text-xs font-medium text-rosegold-200 transition hover:border-gold-400/50 hover:text-gold-200"
            >
              {q} →
            </button>
          ))}
        </div>
      )}

      <p className="mt-4 text-xs leading-relaxed text-slate-500">
        {result.disclaimer}
      </p>
    </div>
  );
}

function InfoBlock({ title, items, accent }) {
  if (!items || items.length === 0) return null;

  const titleColors = {
    gold: "text-gold-300",
    rose: "text-rosegold-300",
    blue: "text-sky-300",
  };

  return (
    <div className="rounded-xl border border-white/[0.07] bg-obsidian-900/70 p-4">
      <h4 className={`text-xs font-semibold uppercase tracking-wider ${titleColors[accent]}`}>
        {title}
      </h4>
      <ul className="mt-2 list-disc space-y-1.5 pl-4 text-[13.5px] leading-relaxed text-slate-200">
        {items.map((item, idx) => (
          <li key={idx}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
