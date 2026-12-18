export default function Footer() {
  return (
    <footer className="mt-12 border-t border-white/[0.07] bg-obsidian-900/50">
      <div className="mx-auto max-w-6xl px-4 py-5 sm:px-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <p className="text-xs font-semibold text-gold-300">
              LowZAI — AI-Powered Indian Legal Intelligence Platform
            </p>
            <p className="mt-1 text-xs text-slate-400">
              General legal information grounded in public Indian statutes — not professional
              legal advice or representation.
            </p>
          </div>
          <div className="flex flex-wrap gap-4 text-xs text-slate-400">
            <a href="https://www.indiacode.nic.in/" target="_blank" rel="noreferrer" className="hover:text-gold-300">
              India Code
            </a>
            <a href="https://morth.nic.in/" target="_blank" rel="noreferrer" className="hover:text-gold-300">
              MoRTH
            </a>
            <a href="https://www.sci.gov.in/" target="_blank" rel="noreferrer" className="hover:text-rosegold-200">
              Supreme Court
            </a>
            <a href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer" className="hover:text-rosegold-200">
              Cybercrime Portal
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
