import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LogIn } from "lucide-react";
import stadiumDuskImg from "../assets/images/stadium-dusk.jpg";
import { useAuth } from "../contexts/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(email, password);
      navigate("/profile");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-[75vh] items-center justify-center px-4 py-12">
      <img
        src={stadiumDuskImg}
        alt="Cricket stadium at sunset"
        className="absolute inset-0 h-full w-full object-cover opacity-20"
      />
      <div className="absolute inset-0 bg-[#0d1411]/82" />

      <div className="relative w-full max-w-md rounded-2xl border border-[#d4af63]/25 bg-[#141c18]/95 p-8 shadow-2xl">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
          <LogIn className="h-3.5 w-3.5" /> Welcome Back
        </div>
        <h1 className="mt-2 font-[var(--font-display)] text-3xl font-bold text-[#f5f0e6]">
          Sign In to Krikbuzz Live
        </h1>
        <p className="mt-1 text-sm text-[#948f82]">
          Predict overs, join live chat, and track your leaderboard rank.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="login-email" className="block text-xs font-medium text-[#c9c2b2]">
              Email
            </label>
            <input
              id="login-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-[#d4af63]/25 bg-[#0d1411] px-3.5 py-2.5 text-sm text-[#f5f0e6]"
            />
          </div>
          <div>
            <label htmlFor="login-password" className="block text-xs font-medium text-[#c9c2b2]">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-[#d4af63]/25 bg-[#0d1411] px-3.5 py-2.5 text-sm text-[#f5f0e6]"
            />
          </div>

          {error && (
            <p
              role="alert"
              className="rounded-md border border-red-400/40 bg-red-950/50 px-3 py-2 text-xs text-red-200"
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg border border-[#d4af63]/60 bg-[#11382a] py-2.5 text-sm font-semibold text-[#f5f0e6] hover:bg-[#1a4d3a] disabled:opacity-50"
          >
            {submitting ? "Signing in…" : "Log In"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-[#948f82]">
          New to Krikbuzz Live?{" "}
          <Link to="/signup" className="font-semibold text-[#d4af63] hover:underline">
            Create a fan account
          </Link>
        </p>
      </div>
    </div>
  );
}
