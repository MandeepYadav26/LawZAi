import Footer from "../components/Footer";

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
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <section className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-obsidian-850 to-midnight-950 p-6 shadow-glow">
        <h1 className="font-display text-2xl font-bold text-slate-100">
          About <span className="text-gold-300">LowZAI</span>
        </h1>
        <p className="mt-2.5 text-[15px] leading-relaxed text-slate-300">
          LowZAI is an AI-powered Indian Legal Intelligence Platform built using
          Retrieval-Augmented Generation (RAG). Its goal is to make Indian laws, traffic
          penalties, citizen rights, and legal procedures accessible in plain English,
          with Hindi and Hinglish query support.
        </p>
      </section>

      <section className="rounded-2xl border border-rosegold-400/25 bg-obsidian-900/90 p-6">
        <h2 className="font-display text-lg font-bold text-rosegold-200">
          Legal Safety & Disclaimer
        </h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-300">
          <li>No fabricated legal sections or unsupported penalty amounts.</li>
          <li>Every grounded response displays jurisdiction, source links, and last-verified date.</li>
          <li>Out-of-scope queries trigger an explicit uncertainty message rather than guessing.</li>
          <li>
            LowZAI provides general legal information,{" "}
            <strong className="text-gold-300">not</strong> professional legal advice or
            representation.
          </li>
        </ul>
      </section>

      <section className="rounded-2xl border border-white/[0.08] bg-obsidian-850/90 p-6">
        <h2 className="font-display text-lg font-bold text-gold-300">Official Data Sources</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {OFFICIAL_SOURCES.map((src) => (
            <a
              key={src.name}
              href={src.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-4 transition hover:border-gold-400/45"
            >
              <p className="text-sm font-semibold text-gold-200">{src.name} ↗</p>
              <p className="mt-0.5 text-xs text-slate-400">{src.purpose}</p>
            </a>
          ))}
        </div>
      </section>

      <Footer />
    </div>
  );
}
