import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { UserPlus } from "lucide-react";
import stadiumNightImg from "../assets/images/stadium-night.jpg";
import { useAuth } from "../contexts/AuthContext";

export function SignupPage() {
  const { signup } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await signup(name, email, password);
      navigate("/profile");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Signup failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-[75vh] items-center justify-center px-4 py-12">
      <img
        src={stadiumNightImg}
        alt="Cricket stadium under floodlights"
        className="absolute inset-0 h-full w-full object-cover opacity-20"
      />
      <div className="absolute inset-0 bg-[#0d1411]/82" />

      <div className="relative w-full max-w-md rounded-2xl border border-[#d4af63]/25 bg-[#141c18]/95 p-8 shadow-2xl">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
          <UserPlus className="h-3.5 w-3.5" /> Join the Match Centre
        </div>
        <h1 className="mt-2 font-[var(--font-display)] text-3xl font-bold text-[#f5f0e6]">
          Create Your Fan Account
        </h1>
        <p className="mt-1 text-sm text-[#948f82]">
          All public registrations receive the <code className="text-[#d4af63]">fan</code> role
          enforced server-side.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="signup-name" className="block text-xs font-medium text-[#c9c2b2]">
              Full Name
            </label>
            <input
              id="signup-name"
              type="text"
              required
              autoComplete="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-[#d4af63]/25 bg-[#0d1411] px-3.5 py-2.5 text-sm text-[#f5f0e6]"
            />
          </div>
          <div>
            <label htmlFor="signup-email" className="block text-xs font-medium text-[#c9c2b2]">
              Email
            </label>
            <input
              id="signup-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-[#d4af63]/25 bg-[#0d1411] px-3.5 py-2.5 text-sm text-[#f5f0e6]"
            />
          </div>
          <div>
            <label htmlFor="signup-password" className="block text-xs font-medium text-[#c9c2b2]">
              Password (min 6 characters)
            </label>
            <input
              id="signup-password"
              type="password"
              required
              minLength={6}
              autoComplete="new-password"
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
            {submitting ? "Creating account…" : "Sign Up"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-[#948f82]">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-[#d4af63] hover:underline">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
