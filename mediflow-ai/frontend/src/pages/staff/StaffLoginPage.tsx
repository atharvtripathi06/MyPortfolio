import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CalendarDays,
  ChevronLeft,
  Eye,
  EyeOff,
  Lock,
  Mail,
  MessagesSquare,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { Logo, LogoMark } from "@/components/brand/Logo";
import { DemoBadge } from "@/components/brand/DemoBadge";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Field";
import { useAuth } from "@/features/auth/AuthContext";
import { ApiError } from "@/services/api";

const DEMO_EMAIL = "reception@mediflow.demo";
const DEMO_PASSWORD = "MediFlow#2026";

export function StaffLoginPage() {
  const { staff, loading, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/staff";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-mist">
        <LogoMark className="h-11 w-11 animate-pulse" />
      </div>
    );
  }

  if (staff) {
    return <Navigate to="/staff" replace />;
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate(from, { replace: true });
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "Unable to sign in. Check that the backend is running.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-mist lg:grid-cols-[1.05fr_0.95fr]">
      <div className="relative hidden overflow-hidden bg-navy-900 p-10 lg:flex lg:flex-col lg:justify-between">
        <div className="absolute inset-0 bg-hero-grid opacity-[0.12]" aria-hidden />
        <div
          className="absolute -right-24 top-1/4 h-80 w-80 rounded-full bg-teal-500/20 blur-3xl"
          aria-hidden
        />
        <div
          className="absolute -bottom-24 -left-16 h-72 w-72 rounded-full bg-teal-400/10 blur-3xl"
          aria-hidden
        />

        <div className="relative">
          <Logo tone="dark" />
          <div className="mt-14 max-w-md">
            <DemoBadge className="border-white/10 bg-white/10 text-amber-200" />
            <h1 className="mt-4 font-display text-4xl font-extrabold leading-tight tracking-tight text-white">
              The front desk,
              <br />
              <span className="text-teal-300">with a safety net.</span>
            </h1>
            <p className="mt-4 text-sm leading-relaxed text-white/60">
              MediFlow handles routine booking conversations in three languages and routes anything
              urgent to your team. This workspace is the human side of that handoff.
            </p>
          </div>
        </div>

        <div className="relative grid gap-3 sm:grid-cols-2">
          {[
            {
              icon: CalendarDays,
              title: "Live appointments",
              body: "Search, filter, reschedule and cancel real bookings.",
            },
            {
              icon: ShieldAlert,
              title: "Priority escalations",
              body: "Red-flag conversations land in a dedicated queue.",
            },
            {
              icon: MessagesSquare,
              title: "Conversation review",
              body: "Read transcripts with intent, language and provider.",
            },
            {
              icon: ShieldCheck,
              title: "Deterministic safety",
              body: "The LLM never overrides the red-flag rules.",
            },
          ].map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur"
            >
              <item.icon className="h-4 w-4 text-teal-300" aria-hidden />
              <p className="mt-2 text-xs font-bold text-white">{item.title}</p>
              <p className="mt-1 text-[11px] leading-relaxed text-white/50">{item.body}</p>
            </div>
          ))}
        </div>

        <p className="relative text-[10px] leading-relaxed text-white/35">
          Demo environment · all doctors, patients, appointments and conversations are synthetic.
        </p>
      </div>

      <div className="flex flex-col justify-center px-4 py-10 sm:px-8 lg:px-12">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8 flex items-center justify-between lg:hidden">
            <Logo />
            <DemoBadge />
          </div>

          <Link
            to="/"
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 transition hover:text-teal-700"
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden />
            Back to patient view
          </Link>

          <h2 className="mt-5 font-display text-2xl font-extrabold tracking-tight text-ink">
            Staff sign in
          </h2>
          <p className="mt-1.5 text-sm text-slate-500">
            Protected workspace for hospital reception and care coordinators.
          </p>

          <form onSubmit={submit} className="mt-6 space-y-4">
            <Field label="Email address" required>
              <div className="relative">
                <Mail
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                  aria-hidden
                />
                <Input
                  type="email"
                  autoComplete="username"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@hospital.org"
                  className="pl-9"
                  required
                />
              </div>
            </Field>

            <Field label="Password" required>
              <div className="relative">
                <Lock
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                  aria-hidden
                />
                <Input
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="••••••••"
                  className="pl-9 pr-10"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 transition hover:text-slate-600"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </Field>

            {error ? (
              <div
                role="alert"
                className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-xs font-medium text-rose-700"
              >
                {error}
              </div>
            ) : null}

            <Button type="submit" fullWidth size="lg" loading={submitting}>
              Sign in
              <ArrowRight className="h-4 w-4" aria-hidden />
            </Button>
          </form>

          <div className="mt-5 rounded-2xl border border-dashed border-slate-300 bg-white p-4">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Demo credentials
            </p>
            <dl className="mt-2 space-y-1 text-xs">
              <div className="flex justify-between gap-3">
                <dt className="text-slate-500">Email</dt>
                <dd className="font-mono font-semibold text-ink">{DEMO_EMAIL}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-slate-500">Password</dt>
                <dd className="font-mono font-semibold text-ink">{DEMO_PASSWORD}</dd>
              </div>
            </dl>
            <button
              type="button"
              onClick={() => {
                setEmail(DEMO_EMAIL);
                setPassword(DEMO_PASSWORD);
                setError(null);
              }}
              className="mt-3 text-[11px] font-bold text-teal-700 transition hover:text-teal-800"
            >
              Use demo credentials →
            </button>
          </div>

          <p className="mt-6 text-[10px] leading-relaxed text-slate-400">
            This is a prototype. Staff authentication uses a seeded demo account and a signed JWT;
            it is not a production identity provider.
          </p>
        </div>
      </div>
    </div>
  );
}
