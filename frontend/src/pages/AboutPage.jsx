const OFFICIAL_SOURCES = [
  { name: "India Code", purpose: "Central Acts", url: "https://www.indiacode.nic.in/" },
  { name: "Ministry of Road Transport & Highways", purpose: "Traffic regulations", url: "https://morth.nic.in/" },
  { name: "e-Gazette of India", purpose: "Government notifications", url: "https://egazette.gov.in/" },
  { name: "Supreme Court of India", purpose: "Supreme Court judgments", url: "https://www.sci.gov.in/" },
  { name: "eCourts Services", purpose: "Court information", url: "https://ecourts.gov.in/" },
  { name: "National Cyber Crime Reporting Portal", purpose: "Cybercrime information", url: "https://cybercrime.gov.in/" },
  { name: "National Consumer Helpline", purpose: "Consumer rights", url: "https://consumerhelpline.gov.in/" },
];

export default function AboutPage() {
  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">About LowZAI</h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-700">
          LowZAI is an AI-powered Indian Legal Intelligence Platform built using
          Retrieval-Augmented Generation (RAG). Its goal is to make Indian laws, traffic
          penalties, citizen rights, and legal procedures accessible in plain English,
          with Hindi and Hinglish query support.
        </p>
      </section>

      <section className="rounded-xl border border-amber-200 bg-amber-50 p-6">
        <h2 className="text-lg font-bold text-amber-950">Legal Safety & Disclaimer</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-amber-900">
          <li>No fabricated legal sections or unsupported penalty amounts.</li>
          <li>Every grounded response displays jurisdiction, source links, and last-verified date.</li>
          <li>Out-of-scope queries trigger an explicit uncertainty message rather than guessing.</li>
          <li>
            LowZAI provides general legal information, <strong>not</strong> professional legal
            advice or representation.
          </li>
        </ul>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Official Data Sources</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {OFFICIAL_SOURCES.map((src) => (
            <a
              key={src.name}
              href={src.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-slate-200 p-3 hover:border-saffron-500"
            >
              <p className="text-sm font-semibold text-navy-900">{src.name} ↗</p>
              <p className="text-xs text-slate-500">{src.purpose}</p>
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}
