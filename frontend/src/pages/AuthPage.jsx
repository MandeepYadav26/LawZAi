import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { lowzaiApi, saveAuthSession } from "../services/api";

export default function AuthPage({ user, onAuthSuccess }) {
  const [isSignup, setIsSignup] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("en");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = isSignup
        ? await lowzaiApi.signup({
            full_name: fullName,
            email,
            password,
            preferred_language: preferredLanguage,
          })
        : await lowzaiApi.login({ email, password });

      saveAuthSession(data);
      onAuthSuccess(data.user);
      navigate("/");
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  if (user) {
    return (
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="w-full max-w-md rounded-2xl border border-white/[0.1] bg-obsidian-850 p-6 shadow-glow">
          <h1 className="font-display text-xl font-bold text-gold-200">
            Your Profile
          </h1>
          <dl className="mt-4 space-y-3 text-sm">
            <div>
              <dt className="text-xs text-slate-400">Full Name</dt>
              <dd className="mt-0.5 font-medium text-slate-100">{user.full_name}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-400">Email</dt>
              <dd className="mt-0.5 font-medium text-slate-100">{user.email}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-400">Preferred Language</dt>
              <dd className="mt-0.5 font-medium text-rosegold-200">{user.preferred_language}</dd>
            </div>
          </dl>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-full items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl border border-white/[0.1] bg-gradient-to-b from-obsidian-850 to-midnight-950 p-7 shadow-glow">
        <div className="mb-4 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-gold-400 via-rosegold-400 to-gold-600 text-xs font-extrabold text-obsidian-950">
            LZ
          </div>
          <div>
            <h1 className="font-display text-xl font-bold text-slate-100">
              {isSignup ? "Create LowZAI Account" : "Sign In to LowZAI"}
            </h1>
            <p className="text-xs text-slate-400">
              Sync and revisit your legal Q&A sessions anytime.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {isSignup && (
            <div>
              <label className="block text-xs font-medium text-slate-300">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-white/[0.1] bg-obsidian-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-gold-400/60 focus:outline-none"
              />
            </div>
          )}
          <div>
            <label className="block text-xs font-medium text-slate-300">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-white/[0.1] bg-obsidian-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-gold-400/60 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300">Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-white/[0.1] bg-obsidian-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-gold-400/60 focus:outline-none"
            />
          </div>
          {isSignup && (
            <div>
              <label className="block text-xs font-medium text-slate-300">
                Preferred Query Language
              </label>
              <select
                value={preferredLanguage}
                onChange={(e) => setPreferredLanguage(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-white/[0.1] bg-obsidian-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-gold-400/60 focus:outline-none"
              >
                <option value="en">Simple English</option>
                <option value="hinglish">Hindi / Hinglish</option>
              </select>
            </div>
          )}

          {error && (
            <p className="rounded-xl border border-rosegold-500/40 bg-rosegold-600/15 p-3 text-xs text-rosegold-200">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-gradient-to-r from-gold-400 via-rosegold-400 to-gold-500 py-2.5 text-sm font-bold text-obsidian-950 shadow-glow transition hover:brightness-110 disabled:opacity-60"
          >
            {loading ? "Please wait..." : isSignup ? "Sign Up" : "Log In"}
          </button>
        </form>

        <button
          type="button"
          onClick={() => {
            setIsSignup(!isSignup);
            setError("");
          }}
          className="mt-4 w-full text-center text-xs font-medium text-rosegold-200 hover:text-gold-300 hover:underline"
        >
          {isSignup ? "Already have an account? Sign in" : "Need an account? Sign up"}
        </button>
      </div>
    </div>
  );
}
