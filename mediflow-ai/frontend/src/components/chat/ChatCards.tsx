import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  BadgeCheck,
  Building2,
  CalendarCheck2,
  Clock3,
  Copy,
  MapPin,
  Phone,
  ShieldAlert,
  Stethoscope,
  UserRound,
} from "lucide-react";
import type { Appointment, ChatCard, DepartmentCard, Doctor, Escalation, SlotOption } from "@/types";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { useToast } from "@/components/ui/Toast";
import { useLanguage } from "@/features/language/LanguageContext";
import { cn, copyText, formatDate, formatTime, initials } from "@/lib/utils";

interface CardProps {
  onAction: (text: string) => void;
  disabled?: boolean;
}

function DepartmentCardItem({
  item,
  onAction,
  disabled,
}: CardProps & { item: DepartmentCard }) {
  const { language, t } = useLanguage();
  const local = language === "hi" ? item.local_name : language === "kn" ? item.local_name : item.name;
  return (
    <button
      type="button"
      onClick={() => onAction(item.name)}
      disabled={disabled}
      className="group flex w-full flex-col gap-2 rounded-xl border border-slate-200 bg-white p-3.5 text-left transition hover:-translate-y-0.5 hover:border-teal-300 hover:shadow-soft disabled:pointer-events-none disabled:opacity-60"
    >
      <span className="flex items-center justify-between gap-2">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
          <Building2 className="h-4 w-4" aria-hidden />
        </span>
        <ArrowUpRight className="h-4 w-4 text-slate-300 transition group-hover:text-teal-600" aria-hidden />
      </span>
      <span className="font-display text-sm font-bold text-ink">{local}</span>
      <span className="line-clamp-2 text-[11px] leading-relaxed text-slate-500">{item.description}</span>
      <span className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] font-medium text-slate-400">
        <span className="inline-flex items-center gap-1">
          <Stethoscope className="h-3 w-3" aria-hidden />
          {t("common.doctorCount", { count: item.doctor_count })}
        </span>
        {item.location ? (
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3 w-3" aria-hidden />
            {item.location}
          </span>
        ) : null}
      </span>
      <span className="sr-only">{t("common.book")}</span>
    </button>
  );
}

function DoctorCardItem({ item, onAction, disabled }: CardProps & { item: Doctor }) {
  const { t } = useLanguage();
  return (
    <div className="flex w-full flex-col gap-3 rounded-xl border border-slate-200 bg-white p-3.5 sm:flex-row sm:items-center">
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-navy-900 text-xs font-bold text-white">
        {initials(item.name)}
      </span>
      <div className="min-w-0 flex-1">
        <p className="flex items-center gap-1.5 font-display text-sm font-bold text-ink">
          {item.name}
          <BadgeCheck className="h-3.5 w-3.5 text-teal-600" aria-hidden />
        </p>
        <p className="text-[11px] text-slate-500">
          {item.specialization}
          {item.department ? ` · ${item.department}` : ""}
        </p>
        <p className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[10px] text-slate-400">
          <span>
            {item.experience_years} {t("common.years")} {t("common.experience").toLowerCase()}
          </span>
          <span>₹{item.consultation_fee}</span>
          <span>{item.languages.join(" · ")}</span>
        </p>
      </div>
      <Button
        size="sm"
        variant="subtle"
        onClick={() => onAction(item.name)}
        disabled={disabled}
        className="shrink-0"
      >
        {t("common.select")}
      </Button>
    </div>
  );
}

function SlotCardItem({
  item,
  index,
  onAction,
  disabled,
}: CardProps & { item: SlotOption; index: number }) {
  const { t } = useLanguage();
  return (
    <button
      type="button"
      onClick={() => onAction(String(index + 1))}
      disabled={disabled}
      className="group flex w-full items-center gap-3 rounded-xl border border-slate-200 bg-white p-3 text-left transition hover:border-teal-300 hover:bg-teal-50/40 disabled:pointer-events-none disabled:opacity-60"
    >
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
        <Clock3 className="h-4 w-4" aria-hidden />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block font-display text-sm font-bold text-ink">{item.label}</span>
        <span className="block truncate text-[11px] text-slate-500">
          {item.local_date} · {item.doctor_name}
        </span>
      </span>
      <span className="shrink-0 rounded-lg bg-navy-900 px-2.5 py-1.5 text-[10px] font-bold uppercase tracking-wide text-white transition group-hover:bg-teal-700">
        {t("common.select")}
      </span>
    </button>
  );
}

function AppointmentCardView({ appointment }: { appointment: Appointment }) {
  const { language, t } = useLanguage();
  const { toast } = useToast();

  const copy = async () => {
    const ok = await copyText(appointment.reference);
    toast(ok ? t("chat.referenceCopied") : t("error.generic"), {
      description: appointment.reference,
      variant: ok ? "success" : "error",
    });
  };

  return (
    <div className="overflow-hidden rounded-2xl border border-teal-200 bg-white shadow-soft">
      <div className="flex items-start justify-between gap-3 border-b border-teal-100 bg-teal-50/70 px-4 py-3">
        <div>
          <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-teal-700">
            <CalendarCheck2 className="h-3.5 w-3.5" aria-hidden />
            {t("common.reference")}
          </p>
          <p className="mt-0.5 font-display text-lg font-extrabold tracking-tight text-navy-900">
            {appointment.reference}
          </p>
        </div>
        <StatusBadge status={appointment.status} />
      </div>
      <dl className="grid gap-x-4 gap-y-3 px-4 py-4 sm:grid-cols-2">
        <div>
          <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            {t("common.doctor")}
          </dt>
          <dd className="mt-0.5 text-sm font-semibold text-ink">{appointment.doctor.name}</dd>
          <dd className="text-[11px] text-slate-500">{appointment.doctor.department}</dd>
        </div>
        <div>
          <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            {t("common.date")} & {t("common.time")}
          </dt>
          <dd className="mt-0.5 text-sm font-semibold text-ink">
            {formatDate(appointment.slot.start_time, language)}
          </dd>
          <dd className="text-[11px] text-slate-500">
            {formatTime(appointment.slot.start_time, language)} –{" "}
            {formatTime(appointment.slot.end_time, language)}
          </dd>
        </div>
        <div>
          <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            {t("chat.you")}
          </dt>
          <dd className="mt-0.5 inline-flex items-center gap-1.5 text-sm font-semibold text-ink">
            <UserRound className="h-3.5 w-3.5 text-slate-400" aria-hidden />
            {appointment.patient.name}
          </dd>
          <dd className="text-[11px] text-slate-500">{appointment.patient.contact}</dd>
        </div>
        <div>
          <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            {t("common.status")}
          </dt>
          <dd className="mt-0.5 text-sm font-semibold capitalize text-ink">
            {appointment.status.replace(/_/g, " ")}
          </dd>
        </div>
      </dl>
      <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 bg-slate-50/60 px-4 py-3">
        <Button size="sm" variant="outline" onClick={copy}>
          <Copy className="h-3.5 w-3.5" aria-hidden />
          {t("common.copy")}
        </Button>
        <Link
          to="/staff/appointments"
          className="ml-auto inline-flex items-center gap-1 text-[11px] font-semibold text-teal-700 hover:text-teal-800"
        >
          {t("common.viewDashboard")}
          <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
        </Link>
      </div>
    </div>
  );
}

function EscalationCardView({
  escalation,
  onAction,
}: {
  escalation: Escalation;
  onAction: (text: string) => void;
}) {
  const { t } = useLanguage();
  const { toast } = useToast();
  const copy = async () => {
    const ok = await copyText(escalation.reference);
    toast(ok ? t("chat.referenceCopied") : t("error.generic"), {
      description: escalation.reference,
      variant: ok ? "success" : "error",
    });
  };

  return (
    <div className="overflow-hidden rounded-2xl border border-rose-200 bg-white shadow-soft">
      <div className="flex items-start justify-between gap-3 border-b border-rose-100 bg-rose-50/80 px-4 py-3">
        <div>
          <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-rose-700">
            <ShieldAlert className="h-3.5 w-3.5" aria-hidden />
            Priority escalation
          </p>
          <p className="mt-0.5 font-display text-lg font-extrabold tracking-tight text-rose-900">
            {escalation.reference}
          </p>
        </div>
        <Badge tone="rose" dot>
          {escalation.priority}
        </Badge>
      </div>
      <div className="space-y-2 px-4 py-4">
        <p className="text-sm font-semibold text-ink">{escalation.reason}</p>
        <p className="text-xs leading-relaxed text-slate-600">{escalation.summary}</p>
        <p className="rounded-lg bg-rose-50 px-3 py-2 text-[11px] leading-relaxed text-rose-800">
          This priority request is now visible on the hospital staff dashboard. MediFlow has not
          dispatched an ambulance or contacted emergency services. If this is life-threatening, call
          108 immediately.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 bg-slate-50/60 px-4 py-3">
        <Button size="sm" variant="outline" onClick={copy}>
          <Copy className="h-3.5 w-3.5" aria-hidden />
          {t("common.copy")}
        </Button>
        <Button size="sm" variant="ghost" onClick={() => onAction("I need help from a human")}>
          {t("chat.assistant")}: human handoff
        </Button>
        <a
          href="tel:108"
          className="ml-auto inline-flex items-center gap-1 text-[11px] font-bold text-rose-700 hover:text-rose-800"
        >
          <Phone className="h-3.5 w-3.5" aria-hidden />
          Call 108
        </a>
      </div>
    </div>
  );
}

export function ChatCards({
  cards,
  onAction,
  disabled,
}: {
  cards: ChatCard[];
  onAction: (text: string) => void;
  disabled?: boolean;
}) {
  return (
    <div className="mt-3 space-y-3">
      {cards.map((card, cardIndex) => {
        if (card.type === "departments") {
          return (
            <div key={`departments-${cardIndex}`} className="grid gap-2 sm:grid-cols-2">
              {card.items.map((item) => (
                <DepartmentCardItem
                  key={item.id}
                  item={item}
                  onAction={onAction}
                  disabled={disabled}
                />
              ))}
            </div>
          );
        }
        if (card.type === "doctors") {
          return (
            <div key={`doctors-${cardIndex}`} className="space-y-2">
              {card.items.map((item) => (
                <DoctorCardItem key={item.id} item={item} onAction={onAction} disabled={disabled} />
              ))}
            </div>
          );
        }
        if (card.type === "slots") {
          return (
            <div key={`slots-${cardIndex}`} className="grid gap-2 sm:grid-cols-2">
              {card.items.map((item, index) => (
                <SlotCardItem
                  key={`${item.slot_id}-${index}`}
                  item={item}
                  index={index}
                  onAction={onAction}
                  disabled={disabled}
                />
              ))}
            </div>
          );
        }
        if (card.type === "appointment") {
          return (
            <AppointmentCardView
              key={`appointment-${cardIndex}`}
              appointment={card.appointment}
            />
          );
        }
        if (card.type === "escalation") {
          return (
            <EscalationCardView
              key={`escalation-${cardIndex}`}
              escalation={card.escalation}
              onAction={onAction}
            />
          );
        }
        return null;
      })}
    </div>
  );
}
