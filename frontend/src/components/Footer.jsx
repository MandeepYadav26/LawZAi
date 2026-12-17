export default function Footer() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              LowZAI — AI-Powered Indian Legal Intelligence Platform
            </p>
            <p className="mt-1 text-xs text-slate-600">
              Disclaimer: LowZAI provides general legal information sourced from public Indian
              statutes and official notifications, not professional legal representation.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 text-xs text-slate-500">
            <a href="https://www.indiacode.nic.in/" target="_blank" rel="noreferrer" className="hover:text-saffron-600">
              India Code
            </a>
            <a href="https://morth.nic.in/" target="_blank" rel="noreferrer" className="hover:text-saffron-600">
              MoRTH
            </a>
            <a href="https://www.sci.gov.in/" target="_blank" rel="noreferrer" className="hover:text-saffron-600">
              Supreme Court
            </a>
            <a href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer" className="hover:text-saffron-600">
              Cybercrime Portal
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
