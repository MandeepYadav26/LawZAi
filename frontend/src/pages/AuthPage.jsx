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
      navigate("/chat");
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  if (user) {
    return (
      <div className="mx-auto max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-xl font-bold text-slate-900">Your Profile</h1>
        <dl className="mt-4 space-y-2 text-sm">
          <div>
            <dt className="text-xs text-slate-500">Full Name</dt>
            <dd className="font-medium text-slate-900">{user.full_name}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Email</dt>
            <dd className="font-medium text-slate-900">{user.email}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Preferred Language</dt>
            <dd className="font-medium text-slate-900">{user.preferred_language}</dd>
          </div>
        </dl>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-xl font-bold text-slate-900">
        {isSignup ? "Create LowZAI Account" : "Sign In to LowZAI"}
      </h1>
      <p className="mt-1 text-xs text-slate-600">
        Save your legal Q&A sessions and track jurisdiction-specific guidance.
      </p>

      <form onSubmit={handleSubmit} className="mt-5 space-y-3">
        {isSignup && (
          <div>
            <label className="block text-xs font-medium text-slate-700">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        )}
        <div>
          <label className="block text-xs font-medium text-slate-700">Email</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-700">Password</label>
          <input
            type="password"
            required
            minLength={6}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        {isSignup && (
          <div>
            <label className="block text-xs font-medium text-slate-700">
              Preferred Query Language
            </label>
            <select
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="en">Simple English</option>
              <option value="hinglish">Hindi / Hinglish</option>
            </select>
          </div>
        )}

        {error && (
          <p className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-navy-900 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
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
        className="mt-4 w-full text-center text-xs font-medium text-saffron-600 hover:underline"
      >
        {isSignup ? "Already have an account? Sign in" : "Need an account? Sign up"}
      </button>
    </div>
  );
}
