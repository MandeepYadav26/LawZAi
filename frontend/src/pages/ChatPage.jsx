import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import LegalAnswerCard from "../components/LegalAnswerCard";
import { SidebarToggleIcon } from "../components/Sidebar";
import { SnowCap } from "../components/SnowOverlay";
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

const MODULES = [
  { value: "", label: "Auto Detect" },
  { value: "traffic_law", label: "Module A: Traffic Law" },
  { value: "indian_law", label: "Module B: Indian Law" },
];

const STARTER_PROMPTS = [
  {
    tag: "Traffic • Glass & Visibility",
    prompt: "What is the fine for black film on car windows?",
  },
  {
    tag: "Hinglish • Helmet Rules",
    prompt: "Bina helmet bike chalane pe kitna challan hai?",
  },
  {
    tag: "BNSS 2023 • Police Procedure",
    prompt: "Can police refuse to register a Zero FIR?",
  },
  {
    tag: "Banking • Section 138",
    prompt: "What is the punishment for cheque bounce under Section 138?",
  },
];

export default function ChatPage({
  messages,
  setMessages,
  onRecordExchange,
  sidebarOpen = true,
  onToggleSidebar,
  onNewChat,
  snowEnabled = true,
  onToggleSnow,
}) {
  const [searchParams] = useSearchParams();
  const [query, setQuery] = useState("");
  const [jurisdiction, setJurisdiction] = useState("India");
  const [moduleFilter, setModuleFilter] = useState("");
  const [pendingQuestion, setPendingQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const threadEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    const initialQuery = searchParams.get("q");
    if (initialQuery) {
      submitQuestion(initialQuery, jurisdiction, moduleFilter);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    threadEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, pendingQuestion]);

  async function submitQuestion(questionText, targetJurisdiction, targetModule) {
    const trimmed = questionText.trim();
    if (!trimmed || loading) return;

    setLoading(true);
    setError("");
    setPendingQuestion(trimmed);
    setQuery("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }

    try {
      const historyContext = messages.slice(-3).map((m) => ({
        query: m.question,
        summary: m.result?.answer_summary?.slice(0, 350) || "",
      }));
      const response = await lowzaiApi.askQuestion({
        query: trimmed,
        jurisdiction: targetJurisdiction === "India" ? null : targetJurisdiction,
        module: targetModule || null,
        session_id: "web-session",
        conversation_history: historyContext,
      });
      setMessages((prev) => [...prev, { question: trimmed, result: response }]);
      onRecordExchange?.(trimmed, response);
    } catch (err) {
      setError(err.message || "Unable to reach LowZAI backend.");
    } finally {
      setPendingQuestion("");
      setLoading(false);
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault();
    submitQuestion(query, jurisdiction, moduleFilter);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submitQuestion(query, jurisdiction, moduleFilter);
    }
  };

  const handleTextareaChange = (e) => {
    setQuery(e.target.value);
    e.target.style.height = "auto";
    e.target.style.height = `${Math.min(e.target.scrollHeight, 160)}px`;
  };

  return (
    <div className="flex h-full flex-col">
      {/* Minimalist AI Model Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-transparent px-4 py-3 sm:px-6">
        <div className="flex items-center gap-2.5">
          {!sidebarOpen && onToggleSidebar && (
            <div className="hidden items-center gap-1.5 lg:flex">
              <button
                type="button"
                onClick={onToggleSidebar}
                title="Open sidebar (Ctrl+B)"
                aria-label="Open sidebar"
                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-white/[0.1] bg-obsidian-900 text-slate-300 transition hover:border-gold-400/50 hover:text-gold-300"
              >
                <SidebarToggleIcon className="h-4 w-4" />
              </button>
              {onNewChat && (
                <button
                  type="button"
                  onClick={onNewChat}
                  title="New chat"
                  className="inline-flex h-8 items-center gap-1 rounded-lg border border-gold-500/25 bg-midnight-900/80 px-2.5 text-xs font-semibold text-gold-200 transition hover:border-gold-400/60"
                >
                  <span>+</span>
                  <span>New</span>
                </button>
              )}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {onToggleSnow && (
            <button
              type="button"
              onClick={onToggleSnow}
              title="Toggle ambient snowfall"
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition ${
                snowEnabled
                  ? "border-sky-300/30 bg-midnight-900/70 text-sky-200 hover:border-gold-400/40"
                  : "border-white/[0.1] bg-obsidian-900/70 text-slate-400 hover:text-slate-200"
              }`}
            >
              <span aria-hidden="true">❄</span>
              <span>{snowEnabled ? "Snow On" : "Snow Off"}</span>
            </button>
          )}
        </div>
      </div>

      {/* Scrollable Conversation Canvas */}
      <div className="flex-1 overflow-y-auto px-4 py-7 sm:px-6">
        <div className="mx-auto max-w-3xl space-y-8">
          {messages.length === 0 && !loading ? (
            <div className="flex min-h-[56vh] flex-col items-center justify-center text-center">
              <h1 className="font-display bg-gradient-to-r from-gold-200 via-rosegold-200 to-gold-300 bg-clip-text text-3xl font-bold tracking-tight text-transparent sm:text-4xl">
                How can LowZAI help you today?
              </h1>

              <div className="mt-8 grid w-full gap-4 text-left sm:grid-cols-2">
                {STARTER_PROMPTS.map((item, idx) => (
                  <button
                    key={item.prompt}
                    type="button"
                    onClick={() => submitQuestion(item.prompt, jurisdiction, moduleFilter)}
                    className={`group relative rounded-2xl border bg-obsidian-850/90 p-4 pt-5 transition hover:border-gold-400/45 hover:bg-midnight-900/70 hover:shadow-glow ${
                      snowEnabled ? "border-sky-200/20" : "border-white/[0.08]"
                    }`}
                  >
                    {snowEnabled && <SnowCap variant={idx} />}
                    <span className="text-xs font-semibold text-rosegold-300">
                      {item.tag}
                    </span>
                    <p className="mt-1.5 text-sm font-medium leading-snug text-slate-100 group-hover:text-gold-200">
                      {item.prompt}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {messages.map((entry, idx) => (
                <div key={idx} className="space-y-5">
                  {/* User Prompt Bubble */}
                  <div className="flex justify-end">
                    <div className="flex max-w-[84%] items-start gap-3">
                      <div className="rounded-2xl rounded-br-sm border border-rosegold-400/25 bg-midnight-900/90 px-4 py-3 text-[15px] leading-relaxed text-slate-100 shadow-rose">
                        {entry.question}
                      </div>
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-rosegold-400/35 bg-obsidian-850 text-xs font-semibold text-rosegold-200">
                        You
                      </div>
                    </div>
                  </div>

                  {/* AI Assistant Response */}
                  <div className="flex items-start gap-3.5">
                    <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-gold-400 via-rosegold-400 to-gold-600 text-xs font-extrabold text-obsidian-950 shadow-glow">
                      LZ
                    </div>
                    <div className="min-w-0 flex-1">
                      <LegalAnswerCard
                        result={entry.result}
                        onFollowUp={(followUpText) =>
                          submitQuestion(followUpText, jurisdiction, moduleFilter)
                        }
                      />
                    </div>
                  </div>
                </div>
              ))}

              {loading && (
                <div className="space-y-5">
                  <div className="flex justify-end">
                    <div className="flex max-w-[84%] items-start gap-3">
                      <div className="rounded-2xl rounded-br-sm border border-rosegold-400/25 bg-midnight-900/90 px-4 py-3 text-[15px] leading-relaxed text-slate-100">
                        {pendingQuestion}
                      </div>
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-rosegold-400/35 bg-obsidian-850 text-xs font-semibold text-rosegold-200">
                        You
                      </div>
                    </div>
                  </div>

                  <div className="flex items-start gap-3.5">
                    <div className="mt-1 flex h-8 w-8 shrink-0 animate-pulse items-center justify-center rounded-full bg-gradient-to-br from-gold-400 via-rosegold-400 to-gold-600 text-xs font-extrabold text-obsidian-950">
                      LZ
                    </div>
                    <div className="flex-1 rounded-2xl border border-gold-500/20 bg-obsidian-850/90 px-5 py-4 text-sm text-gold-200">
                      Searching verified Indian statutes, rules, and Supreme Court citations...
                    </div>
                  </div>
                </div>
              )}
            </>
          )}

          {error && (
            <div className="rounded-xl border border-rosegold-500/40 bg-rosegold-600/15 px-4 py-3 text-sm text-rosegold-200">
              {error}
            </div>
          )}

          <div ref={threadEndRef} />
        </div>
      </div>

      {/* Bottom Pinned AI Prompt Composer */}
      <div className="bg-gradient-to-t from-[#020306] via-[#020306]/85 to-transparent px-4 pb-4 pt-5 sm:px-6">
        <form onSubmit={handleSubmit} className="mx-auto max-w-3xl">
          <div
            className={`relative rounded-2xl border bg-[#070b14]/90 p-3.5 pt-4 shadow-glow backdrop-blur-md transition focus-within:border-gold-400/60 ${
              snowEnabled ? "border-sky-200/25" : "border-gold-500/25"
            }`}
          >
            {snowEnabled && <SnowCap variant={1} />}
            <textarea
              ref={textareaRef}
              rows={1}
              value={query}
              onChange={handleTextareaChange}
              onKeyDown={handleKeyDown}
              placeholder="Ask LowZAI anything about Indian laws or traffic fines..."
              className="max-h-40 w-full resize-none bg-transparent px-1 py-1 text-[15px] leading-relaxed text-slate-100 placeholder-slate-400 focus:outline-none"
            />

            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 pt-2">
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={moduleFilter}
                  onChange={(e) => setModuleFilter(e.target.value)}
                  aria-label="Legal module selector"
                  className="rounded-lg border border-white/[0.1] bg-obsidian-900/90 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:border-gold-400/40 focus:border-gold-400/60 focus:outline-none"
                >
                  {MODULES.map((m) => (
                    <option key={m.value} value={m.value}>
                      {m.label}
                    </option>
                  ))}
                </select>

                <select
                  value={jurisdiction}
                  onChange={(e) => setJurisdiction(e.target.value)}
                  aria-label="Jurisdiction selector"
                  className="rounded-lg border border-white/[0.1] bg-obsidian-900/90 px-2.5 py-1.5 text-xs font-medium text-rosegold-200 transition hover:border-rosegold-400/40 focus:border-rosegold-400/60 focus:outline-none"
                >
                  {JURISDICTIONS.map((j) => (
                    <option key={j} value={j}>
                      Jurisdiction: {j}
                    </option>
                  ))}
                </select>

                <span className="hidden text-xs text-slate-500 md:inline">
                  Press <kbd className="rounded bg-obsidian-950 px-1.5 py-0.5 text-slate-300">Enter</kbd> to send
                </span>
              </div>

              <button
                type="submit"
                disabled={loading || !query.trim()}
                aria-label="Send message"
                className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-r from-gold-400 via-rosegold-400 to-gold-500 text-obsidian-950 shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                  className="h-4 w-4"
                >
                  <path
                    fillRule="evenodd"
                    d="M10 17a.75.75 0 01-.75-.75V5.612L5.29 9.77a.75.75 0 01-1.08-1.04l5.25-5.5a.75.75 0 011.08 0l5.25 5.5a.75.75 0 11-1.08 1.04l-3.96-4.158V16.25A.75.75 0 0110 17z"
                    clipRule="evenodd"
                  />
                </svg>
              </button>
            </div>
          </div>

          <p className="mt-2 text-center text-xs text-slate-500">
            LowZAI provides general legal information grounded in Indian statutes, not professional legal advice.
          </p>
        </form>
      </div>
    </div>
  );
}
