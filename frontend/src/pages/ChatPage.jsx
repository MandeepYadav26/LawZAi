import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import LegalAnswerCard from "../components/LegalAnswerCard";
import { lowzaiApi } from "../services/api";

const JURISDICTIONS = [
  "India",
  "Delhi",
  "Maharashtra",
  "Karnataka",
  "Uttar Pradesh",
  "Tamil Nadu",
  "Gujarat",
];

export default function ChatPage({ user }) {
  const [searchParams] = useSearchParams();
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [jurisdiction, setJurisdiction] = useState("India");
  const [messages, setMessages] = useState([]);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const initialQuery = searchParams.get("q");
    if (initialQuery) {
      setQuery(initialQuery);
      submitQuestion(initialQuery, jurisdiction);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!user) return;
    lowzaiApi
      .getChatHistory(15)
      .then(setHistory)
      .catch(() => {});
  }, [user]);

  async function submitQuestion(questionText, targetJurisdiction) {
    if (!questionText.trim()) return;
    setLoading(true);
    setError("");
    try {
      const response = await lowzaiApi.askQuestion({
        query: questionText.trim(),
        jurisdiction: targetJurisdiction === "India" ? null : targetJurisdiction,
        session_id: "web-session",
      });
      setMessages((prev) => [{ question: questionText.trim(), result: response }, ...prev]);
      setQuery("");
      if (user) {
        lowzaiApi.getChatHistory(15).then(setHistory).catch(() => {});
      }
    } catch (err) {
      setError(err.message || "Unable to reach LowZAI backend.");
    } finally {
      setLoading(false);
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault();
    submitQuestion(query, jurisdiction);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-4">
      <div className="space-y-4 lg:col-span-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h1 className="text-xl font-bold text-slate-900">AI Legal Assistant</h1>
          <p className="mt-1 text-xs text-slate-600">
            Supports English and Hindi/Hinglish queries (e.g., &ldquo;bina helmet challan&rdquo;,
            &ldquo;black film fine&rdquo;, &ldquo;Zero FIR under BNSS&rdquo;).
          </p>

          <form onSubmit={handleSubmit} className="mt-4 space-y-3">
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Describe your legal or traffic question..."
                className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-saffron-500 focus:outline-none"
              />
              <select
                value={jurisdiction}
                onChange={(e) => setJurisdiction(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-700"
              >
                {JURISDICTIONS.map((j) => (
                  <option key={j} value={j}>
                    {j}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                disabled={loading}
                className="rounded-lg bg-navy-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
              >
                {loading ? "Analyzing..." : "Ask"}
              </button>
            </div>
          </form>

          {error && (
            <p className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">
              {error}
            </p>
          )}
        </div>

        <div className="space-y-4">
          {messages.map((entry, idx) => (
            <div key={idx} className="space-y-2">
              <div className="rounded-lg bg-navy-950 px-4 py-2.5 text-sm font-medium text-white">
                Q: {entry.question}
              </div>
              <LegalAnswerCard result={entry.result} />
            </div>
          ))}
        </div>
      </div>

      <aside className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Saved Chat History</h2>
        {!user ? (
          <p className="mt-2 text-xs text-slate-500">
            Log in to automatically persist and revisit your past legal queries.
          </p>
        ) : history.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">No saved queries yet.</p>
        ) : (
          <ul className="mt-3 space-y-2">
            {history.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() =>
                    setMessages((prev) => [
                      { question: item.query_text, result: item.response },
                      ...prev,
                    ])
                  }
                  className="w-full rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-left text-xs hover:border-slate-300"
                >
                  <p className="font-medium text-slate-800 line-clamp-2">{item.query_text}</p>
                  <span className="mt-1 inline-block text-[11px] text-slate-500">
                    {item.detected_category || "Legal Query"}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </div>
  );
}
