import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  CalendarClock,
  CheckCircle2,
  Globe2,
  HeartPulse,
  Languages,
  LayoutDashboard,
  Mic,
  PhoneCall,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Waves,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { Skeleton } from "@/components/ui/Feedback";
import { DemoBadge } from "@/components/brand/DemoBadge";
import { LogoMark } from "@/components/brand/Logo";
import { useLanguage } from "@/features/language/LanguageContext";
import { api } from "@/services/api";
import type { AppConfig, Department } from "@/types";

export function WelcomePage() {
  const { language, t } = useLanguage();
  const navigate = useNavigate();
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [hasConversation, setHasConversation] = useState(false);

  useEffect(() => {
    setHasConversation(Boolean(localStorage.getItem("mediflow_conversation_id")));
    let cancelled = false;
    Promise.all([api.getConfig(), api.getDepartments()])
      .then(([nextConfig, departmentResponse]) => {
        if (cancelled) return;
        setConfig(nextConfig);
        setDepartments(departmentResponse.items);
      })
      .catch(() => {
        /* the welcome page still works without live catalog data */
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const doctorCount = useMemo(
    () => departments.reduce((total, department) => total + department.doctor_count, 0),
    [departments],
  );

  const features = [
    {
      icon: Languages,
      title: t("welcome.feature.multilingual.title"),
      body: t("welcome.feature.multilingual.body"),
    },
    {
      icon: CalendarClock,
      title: t("welcome.feature.slots.title"),
      body: t("welcome.feature.slots.body"),
    },
    {
      icon: ShieldCheck,
      title: t("welcome.feature.safety.title"),
      body: t("welcome.feature.safety.body"),
    },
    {
      icon: Mic,
      title: t("welcome.feature.voice.title"),
      body: t("welcome.feature.voice.body"),
    },
  ];

  const steps = [
    { title: t("welcome.how.step1"), body: t("welcome.how.step1body") },
    { title: t("welcome.how.step2"), body: t("welcome.how.step2body") },
    { title: t("welcome.how.step3"), body: t("welcome.how.step3body") },
  ];

  return (
    <div>
      <section className="relative overflow-hidden border-b border-slate-200/60 bg-gradient-to-b from-white via-teal-50/40 to-mist">
        <div className="absolute inset-0 bg-hero-grid opacity-60" aria-hidden />
        <div
          className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-teal-300/20 blur-3xl"
          aria-hidden
        />
        <div
          className="absolute -bottom-32 left-1/4 h-80 w-80 rounded-full bg-navy-800/10 blur-3xl"
          aria-hidden
        />

        <div className="relative mx-auto grid w-full max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 lg:grid-cols-[1.05fr_0.95fr] lg:py-20">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="teal" className="gap-1.5 px-3 py-1">
                <Sparkles className="h-3 w-3" aria-hidden />
                {t("welcome.badge")}
              </Badge>
              <DemoBadge />
            </div>

            <h1 className="mt-5 font-display text-4xl font-extrabold leading-[1.06] tracking-tight text-navy-900 text-balance sm:text-5xl lg:text-[56px]">
              {t("welcome.title1")}
              <br />
              <span className="bg-gradient-to-r from-teal-600 via-teal-500 to-navy-800 bg-clip-text text-transparent">
                {t("welcome.title2")}
              </span>
            </h1>

            <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-slate-600 text-pretty">
              {t("welcome.subtitle")}
            </p>

            <div className="mt-7 flex flex-col gap-2.5 sm:flex-row">
              <Button size="lg" onClick={() => navigate("/assistant")} className="group">
                {t("welcome.startText")}
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" aria-hidden />
              </Button>
              <Button
                size="lg"
                variant="outline"
                onClick={() => navigate("/assistant?voice=1")}
                className="border-teal-200 bg-white/80 text-teal-800 hover:bg-white"
              >
                <Mic className="h-4 w-4" aria-hidden />
                {t("welcome.startVoice")}
              </Button>
              {hasConversation ? (
                <Button size="lg" variant="ghost" onClick={() => navigate("/assistant")}>
                  {t("welcome.continue")}
                </Button>
              ) : null}
            </div>

            <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-2 text-[11px] font-medium text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" aria-hidden />
                Real, re-validated slots
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" aria-hidden />
                Deterministic safety layer
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" aria-hidden />
                Administrative help only
              </span>
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-md lg:max-w-none">
            <div className="absolute -inset-4 rounded-[2rem] bg-gradient-to-br from-teal-400/20 via-white/0 to-navy-700/10 blur-xl" aria-hidden />
            <Card className="relative overflow-hidden rounded-3xl border-white/70 bg-white/90 p-0 shadow-lift backdrop-blur">
              <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                <div className="flex items-center gap-2">
                  <LogoMark className="h-8 w-8 rounded-lg" />
                  <div>
                    <p className="text-xs font-bold text-ink">Reception assistant</p>
                    <p className="text-[10px] text-slate-400">Illustrative preview · English</p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-bold text-teal-700">
                  <span className="h-1.5 w-1.5 rounded-full bg-teal-500" aria-hidden />
                  Online
                </span>
              </div>

              <div className="space-y-2.5 bg-slate-50/60 px-4 py-4">
                <div className="ml-auto w-fit max-w-[80%] rounded-2xl rounded-tr-md bg-navy-900 px-3 py-2 text-[11px] leading-relaxed text-white">
                  I need a cardiology appointment tomorrow.
                </div>
                <div className="w-fit max-w-[88%] rounded-2xl rounded-tl-md border border-slate-200 bg-white px-3 py-2 text-[11px] leading-relaxed text-slate-600 shadow-sm">
                  I found these slots with Dr. Ananya Rao. Which time works for you?
                  <div className="mt-2 grid grid-cols-2 gap-1.5">
                    <span className="rounded-lg border border-teal-200 bg-teal-50 px-2 py-1 text-[10px] font-bold text-teal-700">
                      10:30 AM
                    </span>
                    <span className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-[10px] font-semibold text-slate-500">
                      11:00 AM
                    </span>
                  </div>
                </div>
                <div className="ml-auto w-fit max-w-[80%] rounded-2xl rounded-tr-md bg-navy-900 px-3 py-2 text-[11px] leading-relaxed text-white">
                  10:30 please.
                </div>
                <div className="w-fit max-w-[90%] rounded-2xl rounded-tl-md border border-teal-200 bg-white p-3 text-[11px] shadow-sm">
                  <p className="flex items-center gap-1.5 font-bold text-teal-700">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />
                    Appointment confirmed
                  </p>
                  <p className="mt-1 font-display text-base font-extrabold tracking-tight text-navy-900">
                    MF-2EFDB7
                  </p>
                  <p className="text-[10px] text-slate-500">Dr. Ananya Rao · Tomorrow · 10:30 AM</p>
                </div>
              </div>

              <div className="flex items-center gap-2 border-t border-slate-100 bg-white px-4 py-3">
                <div className="flex flex-1 items-center gap-1.5 rounded-xl border border-slate-200 px-2.5 py-1.5 text-[10px] text-slate-400">
                  <Mic className="h-3.5 w-3.5 text-teal-600" aria-hidden />
                  Speak or type in English, हिन्दी, ಕನ್ನಡ
                </div>
                <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-teal-600 text-white">
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden />
                </span>
              </div>
            </Card>

            <div className="absolute -bottom-5 -left-3 hidden items-center gap-2 rounded-2xl border border-white/80 bg-white/95 px-3 py-2 shadow-lift backdrop-blur sm:flex">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-rose-50 text-rose-600">
                <ShieldCheck className="h-4 w-4" aria-hidden />
              </span>
              <div>
                <p className="text-[10px] font-bold text-ink">Safety escalation</p>
                <p className="text-[9px] text-slate-500">Red flags route to staff</p>
              </div>
            </div>

            <div className="absolute -right-3 -top-4 hidden items-center gap-2 rounded-2xl border border-white/80 bg-white/95 px-3 py-2 shadow-lift backdrop-blur sm:flex">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                <Waves className="h-4 w-4" aria-hidden />
              </span>
              <div>
                <p className="text-[10px] font-bold text-ink">Live availability</p>
                <p className="text-[9px] text-slate-500">Validated at booking</p>
              </div>
            </div>
          </div>
        </div>

        <div className="relative mx-auto w-full max-w-6xl px-4 pb-10 sm:px-6">
          <div className="grid grid-cols-2 gap-3 rounded-2xl border border-white/70 bg-white/70 p-3 shadow-soft backdrop-blur sm:grid-cols-4 sm:p-4">
            {[
              {
                icon: Building2,
                label: t("welcome.departments"),
                value: loading ? null : departments.length || "—",
              },
              {
                icon: Stethoscope,
                label: t("welcome.doctors"),
                value: loading ? null : doctorCount || "—",
              },
              {
                icon: Globe2,
                label: t("welcome.languages"),
                value: 3,
              },
              {
                icon: PhoneCall,
                label: t("welcome.hours"),
                value: loading ? null : config?.hospital.phone ?? "—",
                small: true,
              },
            ].map((stat) => (
              <div key={stat.label} className="flex items-center gap-3 rounded-xl px-2 py-1.5">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                  <stat.icon className="h-4 w-4" aria-hidden />
                </span>
                <div className="min-w-0">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    {stat.label}
                  </p>
                  {stat.value === null ? (
                    <Skeleton className="mt-1 h-4 w-12" />
                  ) : (
                    <p
                      className={
                        stat.small
                          ? "truncate text-[11px] font-bold text-ink"
                          : "font-display text-lg font-extrabold leading-tight text-ink"
                      }
                    >
                      {stat.value}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feature) => (
            <Card key={feature.title} className="p-5 transition hover:-translate-y-0.5 hover:shadow-lift">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                <feature.icon className="h-5 w-5" aria-hidden />
              </span>
              <h3 className="mt-4 font-display text-sm font-bold text-ink">{feature.title}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-500">{feature.body}</p>
            </Card>
          ))}
        </div>
      </section>

      <section className="border-y border-slate-200/60 bg-white">
        <div className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-teal-700">
                How it works
              </p>
              <h2 className="mt-1 font-display text-2xl font-extrabold tracking-tight text-ink sm:text-3xl">
                {t("welcome.how.title")}
              </h2>
            </div>
            <p className="max-w-md text-xs leading-relaxed text-slate-500">{t("welcome.voiceNote")}</p>
          </div>

          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {steps.map((step, index) => (
              <div key={step.title} className="relative rounded-2xl border border-slate-200 bg-mist/60 p-5">
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-navy-900 font-display text-sm font-bold text-white">
                  {index + 1}
                </span>
                <h3 className="mt-3 font-display text-sm font-bold text-ink">{step.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-500">{step.body}</p>
                {index < steps.length - 1 ? (
                  <ArrowRight
                    className="absolute -right-3 top-1/2 hidden h-5 w-5 -translate-y-1/2 text-slate-300 md:block"
                    aria-hidden
                  />
                ) : null}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
        <div className="grid gap-4 lg:grid-cols-[1.3fr_0.7fr]">
          <Card className="relative overflow-hidden p-6">
            <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-teal-100/70 blur-2xl" aria-hidden />
            <div className="relative">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="amber" dot>
                  {t("welcome.demo.title")}
                </Badge>
                <span className="text-[11px] font-medium text-slate-400">
                  {config?.demo_mode === false ? "Production configuration" : "Synthetic environment"}
                </span>
              </div>
              <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-600">
                {t("welcome.demo.body")}
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                {departments.length === 0 && loading
                  ? Array.from({ length: 4 }).map((_, index) => (
                      <Skeleton key={index} className="h-7 w-24" />
                    ))
                  : departments.slice(0, 8).map((department) => (
                      <span
                        key={department.id}
                        className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] font-semibold text-slate-600"
                      >
                        {language === "hi"
                          ? department.name_hi
                          : language === "kn"
                            ? department.name_kn
                            : department.name}
                      </span>
                    ))}
              </div>
            </div>
          </Card>

          <Card className="flex flex-col justify-between gap-4 bg-navy-900 p-6 text-white">
            <div>
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10 text-teal-300">
                <LayoutDashboard className="h-5 w-5" aria-hidden />
              </span>
              <h3 className="mt-3 font-display text-lg font-bold">Hospital staff workspace</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-white/60">
                Review live appointments, manage availability and act on priority safety escalations.
              </p>
            </div>
            <Link to="/staff" className="w-full">
              <Button variant="teal" fullWidth className="bg-white text-navy-900 hover:bg-teal-50">
                {t("welcome.staff")}
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Button>
            </Link>
          </Card>
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-teal-200 bg-teal-50/60 px-5 py-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-teal-700 shadow-sm">
              <HeartPulse className="h-5 w-5" aria-hidden />
            </span>
            <div>
              <p className="text-sm font-bold text-navy-900">Ready to try the front desk?</p>
              <p className="text-[11px] text-slate-500">
                {t("welcome.note")}
              </p>
            </div>
          </div>
          <Button onClick={() => navigate("/assistant")} className="shrink-0">
            {t("welcome.startText")}
            <ArrowRight className="h-4 w-4" aria-hidden />
          </Button>
        </div>
      </section>
    </div>
  );
}
