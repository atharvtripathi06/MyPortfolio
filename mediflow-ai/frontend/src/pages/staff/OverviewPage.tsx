import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  ArrowRight,
  CalendarCheck2,
  CalendarDays,
  CheckCircle2,
  Clock3,
  MessagesSquare,
  RefreshCw,
  ShieldAlert,
  Stethoscope,
  Users,
} from "lucide-react";
import { PageHeader } from "@/components/staff/PageHeader";
import { StatCard } from "@/components/staff/StatCard";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { EmptyState, Skeleton } from "@/components/ui/Feedback";
import { useToast } from "@/components/ui/Toast";
import { api } from "@/services/api";
import type { AnalyticsOverview, Appointment, Escalation } from "@/types";
import {
  formatShortDate,
  formatTime,
  relativeTime,
  statusTone,
  todayISO,
} from "@/lib/utils";

const TEAL = "#0D9488";
const NAVY = "#102A3C";
const AMBER = "#D97706";

const tooltipStyle = {
  borderRadius: 12,
  border: "1px solid #e2e8f0",
  boxShadow: "0 12px 30px -18px rgba(6,18,31,.35)",
  fontSize: 12,
};

function ChartCard({
  title,
  description,
  children,
  className,
  action,
}: {
  title: string;
  description?: string;
  children: ReactNode;
  className?: string;
  action?: ReactNode;
}) {
  return (
    <Card className={className}>
      <CardHeader title={title} description={description} action={action} />
      <div className="p-4 pt-3">{children}</div>
    </Card>
  );
}

export function OverviewPage() {
  const { toast } = useToast();
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [todayAppointments, setTodayAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (initial = false) => {
    if (initial) setLoading(true);
    else setRefreshing(true);
    setError(null);
    try {
      const [overview, escalationResponse, appointmentResponse] = await Promise.all([
        api.analytics(),
        api.getEscalations("pending"),
        api.getAppointments({ date: todayISO(), limit: 8 }),
      ]);
      setAnalytics(overview);
      setEscalations(escalationResponse.items);
      setTodayAppointments(appointmentResponse.items);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to load the dashboard.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load(true);
  }, [load]);

  const chartData = useMemo(
    () =>
      (analytics?.appointment_series ?? []).map((point) => ({
        ...point,
        label: formatShortDate(`${point.date}T00:00:00+05:30`),
      })),
    [analytics],
  );

  const maxIntent = useMemo(
    () => Math.max(1, ...(analytics?.intent_distribution ?? []).map((item) => item.count)),
    [analytics],
  );

  const refresh = async () => {
    await load();
    toast("Dashboard refreshed", { description: "Latest appointments and escalations loaded.", variant: "success" });
  };

  if (loading) {
    return (
      <div>
        <PageHeader
          eyebrow="Operations"
          title="Front-desk overview"
          description="Live activity across appointments, conversations and safety escalations."
        />
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-28" />
          ))}
        </div>
        <div className="mt-4 grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-72 lg:col-span-2" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div>
        <PageHeader eyebrow="Operations" title="Front-desk overview" />
        <Card>
          <EmptyState
            icon={<Activity className="h-5 w-5" />}
            title="Dashboard unavailable"
            description={error ?? "The analytics service could not be reached."}
            action={
              <Button onClick={() => void load(true)}>
                <RefreshCw className="h-4 w-4" aria-hidden />
                Try again
              </Button>
            }
          />
        </Card>
      </div>
    );
  }

  const totals = analytics.totals;

  return (
    <div>
      <PageHeader
        eyebrow="Operations"
        title="Front-desk overview"
        description="Live activity across appointments, conversations and safety escalations. All data is synthetic."
        actions={
          <>
            <Button variant="outline" onClick={() => void refresh()} loading={refreshing}>
              <RefreshCw className="h-4 w-4" aria-hidden />
              Refresh
            </Button>
            <Link to="/staff/appointments">
              <Button>
                <CalendarDays className="h-4 w-4" aria-hidden />
                Appointments
              </Button>
            </Link>
          </>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Today's appointments"
          value={totals.today}
          hint={`${totals.booked_today} confirmed for today`}
          icon={<CalendarCheck2 className="h-5 w-5" />}
          tone="teal"
        />
        <StatCard
          label="Confirmed bookings"
          value={totals.confirmed}
          hint={`${totals.completed} completed · ${totals.cancelled} cancelled`}
          icon={<CheckCircle2 className="h-5 w-5" />}
          tone="navy"
        />
        <StatCard
          label="Pending escalations"
          value={totals.pending_escalations}
          hint="Safety queue awaiting staff review"
          icon={<ShieldAlert className="h-5 w-5" />}
          tone={totals.pending_escalations > 0 ? "rose" : "slate"}
        />
        <StatCard
          label="Conversations"
          value={totals.conversations}
          hint={`${totals.doctors} active doctors · ${totals.departments} departments`}
          icon={<MessagesSquare className="h-5 w-5" />}
          tone="violet"
        />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <ChartCard
          title="Appointments created"
          description="Last 7 days · Asia/Kolkata"
          className="lg:col-span-2"
          action={
            <Badge tone="teal" dot>
              {totals.appointments} total
            </Badge>
          }
        >
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <defs>
                  <linearGradient id="appointmentFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={TEAL} stopOpacity={0.32} />
                    <stop offset="100%" stopColor={TEAL} stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={tooltipStyle}
                  formatter={(value: number) => [value, "Appointments"]}
                />
                <Area
                  type="monotone"
                  dataKey="appointments"
                  stroke={TEAL}
                  strokeWidth={2.4}
                  fill="url(#appointmentFill)"
                  activeDot={{ r: 4, strokeWidth: 2 }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <Card className="flex flex-col">
          <CardHeader
            title="Safety queue"
            description="Unresolved red-flag escalations"
            action={
              <Link
                to="/staff/escalations"
                className="inline-flex items-center gap-1 text-[11px] font-bold text-teal-700 hover:text-teal-800"
              >
                View all
                <ArrowRight className="h-3 w-3" aria-hidden />
              </Link>
            }
          />
          <div className="min-h-0 flex-1 space-y-2 overflow-y-auto p-4 pt-3">
            {escalations.length === 0 ? (
              <EmptyState
                icon={<ShieldAlert className="h-5 w-5" />}
                title="No pending escalations"
                description="Red-flag conversations will appear here for review."
                className="py-8"
              />
            ) : (
              escalations.slice(0, 4).map((escalation) => (
                <Link
                  key={escalation.id}
                  to="/staff/escalations"
                  className="block rounded-xl border border-slate-200 p-3 transition hover:border-rose-200 hover:bg-rose-50/40"
                >
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone={escalation.priority === "urgent" ? "rose" : "amber"} dot>
                      {escalation.priority}
                    </Badge>
                    <span className="text-[10px] text-slate-400">
                      {relativeTime(escalation.created_at)}
                    </span>
                  </div>
                  <p className="mt-1.5 line-clamp-1 text-xs font-bold text-ink">{escalation.reason}</p>
                  <p className="mt-0.5 line-clamp-2 text-[11px] leading-relaxed text-slate-500">
                    {escalation.summary}
                  </p>
                </Link>
              ))
            )}
          </div>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <ChartCard title="Appointments by department" description="Excluding cancelled" className="lg:col-span-2">
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={analytics.department_distribution}
                layout="vertical"
                margin={{ top: 0, right: 16, left: 8, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="department"
                  width={96}
                  tick={{ fontSize: 11, fill: "#475569" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={tooltipStyle}
                  formatter={(value: number) => [value, "Appointments"]}
                  cursor={{ fill: "rgba(13,148,136,.06)" }}
                />
                <Bar dataKey="appointments" radius={[0, 6, 6, 0]} barSize={16}>
                  {analytics.department_distribution.map((entry, index) => (
                    <Cell key={entry.department} fill={index % 2 === 0 ? TEAL : NAVY} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <Card>
          <CardHeader title="Conversation intents" description="Most frequent classified intents" />
          <div className="space-y-3 p-4 pt-3">
            {analytics.intent_distribution.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-400">No conversations yet.</p>
            ) : (
              analytics.intent_distribution.map((item) => (
                <div key={item.intent}>
                  <div className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="font-semibold capitalize text-slate-600">
                      {item.intent.replace(/_/g, " ").toLowerCase()}
                    </span>
                    <span className="font-bold text-ink">{item.count}</span>
                  </div>
                  <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-teal-500 to-teal-600"
                      style={{ width: `${Math.max(6, (item.count / maxIntent) * 100)}%` }}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Today's schedule"
            description={`${todayAppointments.length} appointment${todayAppointments.length === 1 ? "" : "s"} in Asia/Kolkata`}
            action={
              <Link
                to="/staff/appointments"
                className="inline-flex items-center gap-1 text-[11px] font-bold text-teal-700 hover:text-teal-800"
              >
                Manage
                <ArrowRight className="h-3 w-3" aria-hidden />
              </Link>
            }
          />
          <div className="divide-y divide-slate-100 p-2">
            {todayAppointments.length === 0 ? (
              <EmptyState
                icon={<CalendarDays className="h-5 w-5" />}
                title="Nothing scheduled today"
                description="New bookings appear here as soon as they are confirmed."
                className="py-8"
              />
            ) : (
              todayAppointments.map((appointment) => (
                <div
                  key={appointment.id}
                  className="flex items-center gap-3 rounded-xl px-2 py-2.5 transition hover:bg-slate-50"
                >
                  <div className="w-14 shrink-0 text-center">
                    <p className="text-xs font-bold text-ink">
                      {formatTime(appointment.slot.start_time)}
                    </p>
                    <p className="text-[9px] uppercase tracking-wide text-slate-400">IST</p>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-bold text-ink">{appointment.patient.name}</p>
                    <p className="truncate text-[11px] text-slate-500">
                      {appointment.doctor.name} · {appointment.doctor.department}
                    </p>
                  </div>
                  <div className="hidden text-right sm:block">
                    <p className="font-mono text-[10px] text-slate-400">{appointment.reference}</p>
                    <p className="text-[10px] text-slate-400">{appointment.patient.contact}</p>
                  </div>
                  <StatusBadge status={appointment.status} />
                </div>
              ))
            )}
          </div>
        </Card>

        <Card className="p-4">
          <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
            Care team snapshot
          </p>
          <div className="mt-3 space-y-3">
            {[
              { icon: Users, label: "Active doctors", value: totals.doctors, tone: "bg-teal-50 text-teal-700" },
              { icon: Stethoscope, label: "Departments", value: totals.departments, tone: "bg-navy-900/5 text-navy-800" },
              { icon: Clock3, label: "Completed visits", value: totals.completed, tone: "bg-violet-50 text-violet-700" },
              { icon: Activity, label: "All appointments", value: totals.appointments, tone: "bg-amber-50 text-amber-700" },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-3">
                <span className={`flex h-9 w-9 items-center justify-center rounded-xl ${item.tone}`}>
                  <item.icon className="h-4 w-4" aria-hidden />
                </span>
                <div className="flex-1">
                  <p className="text-[11px] text-slate-500">{item.label}</p>
                  <p className="font-display text-lg font-extrabold leading-tight text-ink">
                    {item.value}
                  </p>
                </div>
              </div>
            ))}
          </div>
          <p className="mt-4 rounded-xl bg-slate-50 px-3 py-2 text-[10px] leading-relaxed text-slate-400">
            Generated {relativeTime(analytics.generated_at)} · timezone {analytics.timezone}
          </p>
        </Card>
      </div>

      {error ? (
        <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      ) : null}

      <div className="mt-4 flex flex-wrap items-center gap-2 text-[10px] text-slate-400">
        <span className="inline-flex items-center gap-1">
          <span className="h-1.5 w-1.5 rounded-full bg-teal-500" aria-hidden />
          Confirmed
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-1.5 w-1.5 rounded-full bg-rose-500" aria-hidden />
          Urgent
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-1.5 w-1.5 rounded-full bg-amber-500" aria-hidden />
          Pending
        </span>
        <span className="ml-auto">Demo analytics · no real patient data</span>
      </div>
    </div>
  );
}
