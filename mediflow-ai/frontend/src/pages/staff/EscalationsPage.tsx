import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CheckCircle2,
  Clock3,
  MessagesSquare,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  UserRound,
} from "lucide-react";
import { PageHeader } from "@/components/staff/PageHeader";
import { StatCard } from "@/components/staff/StatCard";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, Skeleton } from "@/components/ui/Feedback";
import { Modal } from "@/components/ui/Modal";
import { useToast } from "@/components/ui/Toast";
import { useAuth } from "@/features/auth/AuthContext";
import { languageNames } from "@/i18n/translations";
import { api } from "@/services/api";
import type { ConversationDetail, Escalation } from "@/types";
import { cn, formatDateTime, formatTime, relativeTime } from "@/lib/utils";

type StatusFilter = "" | "pending" | "acknowledged" | "resolved";
type PriorityFilter = "" | "urgent" | "high" | "normal";

const statusTabs: { value: StatusFilter; label: string }[] = [
  { value: "", label: "All" },
  { value: "pending", label: "Pending" },
  { value: "acknowledged", label: "Acknowledged" },
  { value: "resolved", label: "Resolved" },
];

export function EscalationsPage() {
  const { toast } = useToast();
  const { staff } = useAuth();

  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("");
  const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>("");
  const [actionId, setActionId] = useState<number | null>(null);

  const [conversationId, setConversationId] = useState<string | null>(null);
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [conversationLoading, setConversationLoading] = useState(false);

  const load = useCallback(async (showSkeleton = true) => {
    if (showSkeleton) setLoading(true);
    setError(null);
    try {
      const response = await api.getEscalations();
      setEscalations(response.items);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to load escalations.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!conversationId) return;
    let cancelled = false;
    setConversationLoading(true);
    setConversation(null);
    api
      .getConversation(conversationId)
      .then((detail) => {
        if (!cancelled) setConversation(detail);
      })
      .catch((caught) => {
        if (!cancelled) {
          toast(caught instanceof Error ? caught.message : "Unable to load conversation.", {
            variant: "error",
          });
          setConversationId(null);
        }
      })
      .finally(() => {
        if (!cancelled) setConversationLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [conversationId, toast]);

  const counts = useMemo(
    () => ({
      all: escalations.length,
      pending: escalations.filter((item) => item.status === "pending").length,
      acknowledged: escalations.filter((item) => item.status === "acknowledged").length,
      resolved: escalations.filter((item) => item.status === "resolved").length,
      urgent: escalations.filter((item) => item.priority === "urgent" && item.status !== "resolved").length,
    }),
    [escalations],
  );

  const filtered = useMemo(
    () =>
      escalations.filter((item) => {
        if (statusFilter && item.status !== statusFilter) return false;
        if (priorityFilter && item.priority !== priorityFilter) return false;
        return true;
      }),
    [escalations, statusFilter, priorityFilter],
  );

  const update = async (
    escalation: Escalation,
    payload: { status?: string; assigned_staff?: string | null },
    message: string,
  ) => {
    setActionId(escalation.id);
    try {
      await api.updateEscalation(escalation.id, payload);
      toast(message, {
        description: `${escalation.reference} · ${escalation.reason}`,
        variant: "success",
      });
      await load(false);
    } catch (caught) {
      toast("Could not update escalation", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setActionId(null);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Safety"
        title="Escalation queue"
        description="Deterministic red-flag screening creates these requests before any language model is consulted. Acknowledging records staff review; it does not dispatch emergency services."
        actions={
          <Button variant="outline" onClick={() => void load()} loading={loading}>
            <RefreshCw className="h-4 w-4" aria-hidden />
            Refresh
          </Button>
        }
      />

      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <StatCard
          label="Pending review"
          value={counts.pending}
          hint="Awaiting a staff decision"
          icon={<ShieldAlert className="h-5 w-5" />}
          tone={counts.pending > 0 ? "rose" : "slate"}
        />
        <StatCard
          label="Urgent priority"
          value={counts.urgent}
          hint="Unresolved urgent red flags"
          icon={<Clock3 className="h-5 w-5" />}
          tone={counts.urgent > 0 ? "amber" : "slate"}
        />
        <StatCard
          label="Resolved"
          value={counts.resolved}
          hint={`${counts.all} escalations recorded in total`}
          icon={<ShieldCheck className="h-5 w-5" />}
          tone="teal"
        />
      </div>

      <Card className="mb-4 p-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap items-center gap-1">
            {statusTabs.map((tab) => {
              const active = statusFilter === tab.value;
              const count =
                tab.value === ""
                  ? counts.all
                  : counts[tab.value as "pending" | "acknowledged" | "resolved"];
              return (
                <button
                  key={tab.value || "all"}
                  type="button"
                  onClick={() => setStatusFilter(tab.value)}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11px] font-bold transition",
                    active
                      ? "bg-navy-900 text-white"
                      : "text-slate-500 hover:bg-slate-100 hover:text-ink",
                  )}
                >
                  {tab.label}
                  <span
                    className={cn(
                      "rounded-full px-1.5 py-0.5 text-[9px]",
                      active ? "bg-white/15 text-white" : "bg-slate-100 text-slate-500",
                    )}
                  >
                    {count}
                  </span>
                </button>
              );
            })}
          </div>
          <div className="ml-auto flex items-center gap-1">
            {(["", "urgent", "high", "normal"] as PriorityFilter[]).map((priority) => (
              <button
                key={priority || "all"}
                type="button"
                onClick={() => setPriorityFilter(priority)}
                className={cn(
                  "rounded-lg px-2 py-1 text-[10px] font-semibold capitalize transition",
                  priorityFilter === priority
                    ? "bg-teal-50 text-teal-700 ring-1 ring-inset ring-teal-200"
                    : "text-slate-400 hover:text-slate-600",
                )}
              >
                {priority || "Any priority"}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {error ? (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      ) : null}

      {loading && escalations.length === 0 ? (
        <div className="grid gap-3 lg:grid-cols-2">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-56" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <Card>
          <EmptyState
            icon={<ShieldCheck className="h-5 w-5" />}
            title={counts.all === 0 ? "No escalations recorded" : "Nothing matches this filter"}
            description={
              counts.all === 0
                ? "Red-flag patient messages will create a priority request here automatically."
                : "Try another status or priority filter."
            }
            action={
              counts.all > 0 ? (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setStatusFilter("");
                    setPriorityFilter("");
                  }}
                >
                  Clear filters
                </Button>
              ) : null
            }
          />
        </Card>
      ) : (
        <div className="grid gap-3 lg:grid-cols-2">
          {filtered.map((escalation) => (
            <Card
              key={escalation.id}
              className={cn(
                "relative overflow-hidden p-4",
                escalation.priority === "urgent" && escalation.status !== "resolved"
                  ? "border-rose-200"
                  : "border-slate-200",
              )}
            >
              <span
                className={cn(
                  "absolute inset-y-0 left-0 w-1",
                  escalation.priority === "urgent"
                    ? "bg-rose-500"
                    : escalation.priority === "high"
                      ? "bg-amber-500"
                      : "bg-slate-300",
                )}
                aria-hidden
              />
              <div className="flex items-start justify-between gap-3 pl-1.5">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge
                      tone={
                        escalation.priority === "urgent"
                          ? "rose"
                          : escalation.priority === "high"
                            ? "amber"
                            : "slate"
                      }
                      dot
                    >
                      {escalation.priority}
                    </Badge>
                    <StatusBadge status={escalation.status} />
                    {escalation.language ? (
                      <Badge tone="slate">{languageNames[escalation.language]}</Badge>
                    ) : null}
                  </div>
                  <p className="mt-2 font-display text-sm font-bold text-ink">{escalation.reason}</p>
                  <p className="mt-1 line-clamp-3 text-xs leading-relaxed text-slate-600">
                    {escalation.summary}
                  </p>
                </div>
                <span className="shrink-0 text-[10px] text-slate-400">
                  {relativeTime(escalation.created_at)}
                </span>
              </div>

              <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 rounded-xl bg-slate-50 px-3 py-2.5 text-[11px]">
                <div>
                  <dt className="text-[9px] font-semibold uppercase tracking-wider text-slate-400">
                    Reference
                  </dt>
                  <dd className="font-mono font-bold text-ink">{escalation.reference}</dd>
                </div>
                <div>
                  <dt className="text-[9px] font-semibold uppercase tracking-wider text-slate-400">
                    Patient contact
                  </dt>
                  <dd className="truncate font-semibold text-ink">
                    {escalation.patient_contact || "Not provided"}
                  </dd>
                </div>
                <div>
                  <dt className="text-[9px] font-semibold uppercase tracking-wider text-slate-400">
                    Assigned
                  </dt>
                  <dd className="truncate font-semibold text-ink">
                    {escalation.assigned_staff || "Unassigned"}
                  </dd>
                </div>
                <div>
                  <dt className="text-[9px] font-semibold uppercase tracking-wider text-slate-400">
                    Created
                  </dt>
                  <dd className="font-semibold text-ink">{formatDateTime(escalation.created_at)}</dd>
                </div>
              </dl>

              <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-3">
                {escalation.status === "pending" ? (
                  <Button
                    size="sm"
                    variant="outline"
                    loading={actionId === escalation.id}
                    onClick={() =>
                      void update(
                        escalation,
                        {
                          status: "acknowledged",
                          assigned_staff: escalation.assigned_staff ?? staff?.name ?? null,
                        },
                        "Escalation acknowledged",
                      )
                    }
                  >
                    <UserCheck className="h-3.5 w-3.5" aria-hidden />
                    Acknowledge
                  </Button>
                ) : null}
                {escalation.status !== "resolved" ? (
                  <Button
                    size="sm"
                    variant="teal"
                    loading={actionId === escalation.id}
                    onClick={() =>
                      void update(
                        escalation,
                        {
                          status: "resolved",
                          assigned_staff: escalation.assigned_staff ?? staff?.name ?? null,
                        },
                        "Escalation resolved",
                      )
                    }
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />
                    Resolve
                  </Button>
                ) : null}
                {!escalation.assigned_staff && escalation.status !== "resolved" ? (
                  <Button
                    size="sm"
                    variant="ghost"
                    loading={actionId === escalation.id}
                    onClick={() =>
                      void update(
                        escalation,
                        { assigned_staff: staff?.name ?? null },
                        "Assigned to you",
                      )
                    }
                  >
                    <UserRound className="h-3.5 w-3.5" aria-hidden />
                    Assign to me
                  </Button>
                ) : null}
                <Button
                  size="sm"
                  variant="ghost"
                  className="ml-auto"
                  onClick={() => setConversationId(escalation.conversation_id)}
                >
                  <MessagesSquare className="h-3.5 w-3.5" aria-hidden />
                  Conversation
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-[11px] leading-relaxed text-amber-800">
        <strong>Handling note:</strong> these records reflect the assistant's safety screen. Staff
        still need to follow hospital protocol, contact the patient using the details provided and
        escalate to clinical leadership where appropriate. MediFlow does not contact emergency
        services.
      </div>

      <Modal
        open={Boolean(conversationId)}
        onClose={() => {
          setConversationId(null);
          setConversation(null);
        }}
        title="Conversation transcript"
        description={
          conversation
            ? `${conversation.language.toUpperCase()} · ${conversation.intent.replace(/_/g, " ")} · ${conversation.status}`
            : "Loading conversation…"
        }
        size="lg"
        footer={
          <Button variant="ghost" onClick={() => setConversationId(null)}>
            Close
          </Button>
        }
      >
        {conversationLoading ? (
          <div className="space-y-2">
            {Array.from({ length: 5 }).map((_, index) => (
              <Skeleton key={index} className="h-14" />
            ))}
          </div>
        ) : conversation ? (
          <div className="space-y-3">
            <div className="flex flex-wrap gap-1.5">
              <Badge tone="slate">{conversation.channel}</Badge>
              <Badge tone="slate">{conversation.message_count} messages</Badge>
              <Badge tone="violet">{conversation.ai_provider}</Badge>
              {conversation.escalation_status !== "none" ? (
                <Badge tone="rose">escalation {conversation.escalation_status}</Badge>
              ) : null}
            </div>
            {conversation.summary ? (
              <p className="rounded-xl bg-slate-50 px-3 py-2 text-[11px] leading-relaxed text-slate-600">
                {conversation.summary}
              </p>
            ) : null}
            <div className="scrollbar-slim max-h-[52vh] space-y-2 overflow-y-auto rounded-xl border border-slate-100 bg-slate-50/60 p-3">
              {conversation.messages.map((message) => (
                <div
                  key={message.id}
                  className={cn(
                    "max-w-[85%] rounded-xl border px-3 py-2 text-xs leading-relaxed",
                    message.role === "patient"
                      ? "ml-auto border-navy-900 bg-navy-900 text-white"
                      : "border-slate-200 bg-white text-slate-700",
                  )}
                >
                  <div className="mb-0.5 flex items-center gap-1.5 text-[9px] uppercase tracking-wider opacity-60">
                    <span>{message.role}</span>
                    <span>·</span>
                    <time>{formatTime(message.timestamp)}</time>
                    {message.intent ? <span>· {message.intent}</span> : null}
                  </div>
                  <p className="whitespace-pre-wrap break-words">{message.message}</p>
                  {message.meta?.appointment_reference ? (
                    <p className="mt-1 text-[10px] font-bold">
                      Appointment {message.meta.appointment_reference}
                    </p>
                  ) : null}
                  {message.meta?.escalation_reference ? (
                    <p className="mt-1 text-[10px] font-bold">
                      Escalation {message.meta.escalation_reference}
                    </p>
                  ) : null}
                </div>
              ))}
            </div>
          </div>
        ) : (
          <EmptyState title="Conversation unavailable" description="It may have been removed." />
        )}
      </Modal>
    </div>
  );
}
