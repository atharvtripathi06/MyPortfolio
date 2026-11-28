import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Eye,
  Languages,
  MessagesSquare,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import { PageHeader } from "@/components/staff/PageHeader";
import { StatCard } from "@/components/staff/StatCard";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, Skeleton } from "@/components/ui/Feedback";
import { Field, Select } from "@/components/ui/Field";
import { Modal } from "@/components/ui/Modal";
import { useToast } from "@/components/ui/Toast";
import { languageNames } from "@/i18n/translations";
import { api } from "@/services/api";
import type { ConversationDetail, ConversationSummary, Paginated } from "@/types";
import { cn, formatDateTime, formatTime, relativeTime } from "@/lib/utils";

const PAGE_SIZE = 20;

function languageTone(language: string): "slate" | "amber" | "violet" {
  if (language === "hi") return "amber";
  if (language === "kn") return "violet";
  return "slate";
}

export function ConversationsPage() {
  const { toast } = useToast();
  const [status, setStatus] = useState("");
  const [language, setLanguage] = useState("");
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<Paginated<ConversationSummary> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [detailId, setDetailId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const load = useCallback(
    async (showSkeleton = true) => {
      if (showSkeleton) setLoading(true);
      setError(null);
      try {
        const response = await api.getConversations({
          status: status || undefined,
          language: language || undefined,
          limit: PAGE_SIZE,
          offset,
        });
        setData(response);
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : "Unable to load conversations.");
      } finally {
        setLoading(false);
      }
    },
    [status, language, offset],
  );

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!detailId) return;
    let cancelled = false;
    setDetailLoading(true);
    setDetail(null);
    api
      .getConversation(detailId)
      .then((response) => {
        if (!cancelled) setDetail(response);
      })
      .catch((caught) => {
        if (!cancelled) {
          toast(caught instanceof Error ? caught.message : "Unable to load conversation.", {
            variant: "error",
          });
          setDetailId(null);
        }
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [detailId, toast]);

  const pageItems = data?.items ?? [];
  const total = data?.total ?? 0;
  const activeOnPage = pageItems.filter((item) => item.status === "active").length;
  const escalatedOnPage = pageItems.filter((item) => item.escalation_status !== "none").length;

  const languageCounts = useMemo(() => {
    const counts: Record<string, number> = { en: 0, hi: 0, kn: 0 };
    pageItems.forEach((item) => {
      counts[item.language] = (counts[item.language] ?? 0) + 1;
    });
    return counts;
  }, [pageItems]);

  return (
    <div>
      <PageHeader
        eyebrow="Audit"
        title="Conversation monitoring"
        description="Read the exact patient and assistant turns, including detected intent, language and AI provider. Transcripts are stored with each conversation."
        actions={
          <Button variant="outline" onClick={() => void load()} loading={loading}>
            <RefreshCw className="h-4 w-4" aria-hidden />
            Refresh
          </Button>
        }
      />

      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <StatCard
          label="Total conversations"
          value={total}
          hint="Matching the current filters"
          icon={<MessagesSquare className="h-5 w-5" />}
          tone="teal"
        />
        <StatCard
          label="Active on this page"
          value={activeOnPage}
          hint={`${pageItems.length} conversations shown`}
          icon={<Languages className="h-5 w-5" />}
          tone="navy"
        />
        <StatCard
          label="Escalated on this page"
          value={escalatedOnPage}
          hint={`EN ${languageCounts.en} · HI ${languageCounts.hi} · KN ${languageCounts.kn}`}
          icon={<ShieldAlert className="h-5 w-5" />}
          tone={escalatedOnPage > 0 ? "rose" : "slate"}
        />
      </div>

      <Card className="mb-4 p-3 sm:p-4">
        <div className="grid gap-2.5 sm:grid-cols-2 lg:max-w-xl">
          <Field label="Status">
            <Select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setOffset(0);
              }}
            >
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="closed">Closed</option>
            </Select>
          </Field>
          <Field label="Language">
            <Select
              value={language}
              onChange={(event) => {
                setLanguage(event.target.value);
                setOffset(0);
              }}
            >
              <option value="">All languages</option>
              <option value="en">English</option>
              <option value="hi">हिन्दी</option>
              <option value="kn">ಕನ್ನಡ</option>
            </Select>
          </Field>
        </div>
      </Card>

      {error ? (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      ) : null}

      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
          <div>
            <p className="text-xs font-bold text-ink">Transcripts</p>
            <p className="text-[11px] text-slate-400">
              {total === 0
                ? "No conversations"
                : `Showing ${offset + 1}–${Math.min(offset + PAGE_SIZE, total)} of ${total}`}
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            <Button
              size="sm"
              variant="outline"
              disabled={offset === 0 || loading}
              onClick={() => setOffset((value) => Math.max(0, value - PAGE_SIZE))}
            >
              <ChevronLeft className="h-3.5 w-3.5" aria-hidden />
              Previous
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={offset + PAGE_SIZE >= total || loading}
              onClick={() => setOffset((value) => value + PAGE_SIZE)}
            >
              Next
              <ChevronRight className="h-3.5 w-3.5" aria-hidden />
            </Button>
          </div>
        </div>

        {loading && !data ? (
          <div className="space-y-2 p-4">
            {Array.from({ length: 6 }).map((_, index) => (
              <Skeleton key={index} className="h-14" />
            ))}
          </div>
        ) : pageItems.length === 0 ? (
          <EmptyState
            icon={<MessagesSquare className="h-5 w-5" />}
            title="No conversations match"
            description="Start a patient conversation or change the status and language filters."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] border-collapse text-left">
              <thead>
                <tr className="border-b border-slate-100 bg-slate-50/70 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  <th className="px-4 py-2.5">Conversation</th>
                  <th className="px-4 py-2.5">Language</th>
                  <th className="px-4 py-2.5">Intent</th>
                  <th className="px-4 py-2.5">Summary</th>
                  <th className="px-4 py-2.5">Turns</th>
                  <th className="px-4 py-2.5">Started</th>
                  <th className="px-4 py-2.5">Flags</th>
                  <th className="px-4 py-2.5 text-right">Open</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {pageItems.map((conversation) => (
                  <tr key={conversation.id} className="transition hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <p className="font-mono text-[11px] font-bold text-ink">
                        {conversation.id.slice(0, 12)}
                      </p>
                      <p className="text-[10px] capitalize text-slate-400">{conversation.channel}</p>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={languageTone(conversation.language)}>
                        {languageNames[conversation.language] ?? conversation.language}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-[11px] font-semibold capitalize text-slate-600">
                        {conversation.intent.replace(/_/g, " ").toLowerCase()}
                      </p>
                      <p className="text-[10px] text-slate-400">{conversation.stage}</p>
                    </td>
                    <td className="max-w-[240px] px-4 py-3">
                      <p className="line-clamp-2 text-[11px] leading-relaxed text-slate-500">
                        {conversation.summary || "—"}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-[11px] font-semibold text-slate-600">
                      {conversation.message_count}
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-[11px] font-semibold text-slate-600">
                        {relativeTime(conversation.started_at)}
                      </p>
                      <p className="text-[10px] text-slate-400">
                        {formatDateTime(conversation.started_at)}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-col items-start gap-1">
                        <Badge tone={conversation.status === "active" ? "teal" : "slate"} dot>
                          {conversation.status}
                        </Badge>
                        {conversation.escalation_status !== "none" ? (
                          <Badge tone="rose">{conversation.escalation_status}</Badge>
                        ) : null}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setDetailId(conversation.id)}
                        className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-ink"
                        aria-label={`Open conversation ${conversation.id}`}
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <p className="mt-3 text-[10px] leading-relaxed text-slate-400">
        Conversation transcripts contain synthetic demo data. In a production deployment this view
        should be access-controlled, audited and covered by the hospital's data-retention policy.
      </p>

      <Modal
        open={Boolean(detailId)}
        onClose={() => {
          setDetailId(null);
          setDetail(null);
        }}
        title="Conversation detail"
        description={
          detail
            ? `${detail.id} · ${languageNames[detail.language]} · ${detail.ai_provider}`
            : "Loading transcript…"
        }
        size="lg"
        footer={
          <Button variant="ghost" onClick={() => setDetailId(null)}>
            Close
          </Button>
        }
      >
        {detailLoading ? (
          <div className="space-y-2">
            {Array.from({ length: 6 }).map((_, index) => (
              <Skeleton key={index} className="h-14" />
            ))}
          </div>
        ) : detail ? (
          <div className="space-y-3">
            <div className="flex flex-wrap gap-1.5">
              <Badge tone="slate">{detail.status}</Badge>
              <Badge tone="slate">{detail.intent.replace(/_/g, " ").toLowerCase()}</Badge>
              <Badge tone="violet">{detail.ai_provider}</Badge>
              <Badge tone="slate">{detail.message_count} messages</Badge>
              {detail.escalation_status !== "none" ? (
                <Badge tone="rose">escalation {detail.escalation_status}</Badge>
              ) : null}
            </div>
            {detail.summary ? (
              <p className="rounded-xl bg-slate-50 px-3 py-2 text-[11px] leading-relaxed text-slate-600">
                {detail.summary}
              </p>
            ) : null}
            <div className="scrollbar-slim max-h-[54vh] space-y-2 overflow-y-auto rounded-xl border border-slate-100 bg-slate-50/60 p-3">
              {detail.messages.map((message) => {
                const emergency = message.meta?.safety?.emergency;
                return (
                  <div
                    key={message.id}
                    className={cn(
                      "max-w-[86%] rounded-xl border px-3 py-2 text-xs leading-relaxed",
                      message.role === "patient"
                        ? "ml-auto border-navy-900 bg-navy-900 text-white"
                        : "border-slate-200 bg-white text-slate-700",
                      emergency && "border-rose-300 ring-1 ring-rose-200",
                    )}
                  >
                    <div className="mb-0.5 flex items-center gap-1.5 text-[9px] uppercase tracking-wider opacity-60">
                      <span>{message.role}</span>
                      <span>·</span>
                      <time>{formatTime(message.timestamp)}</time>
                      {message.intent ? <span>· {message.intent}</span> : null}
                    </div>
                    <p className="whitespace-pre-wrap break-words">{message.message}</p>
                    {message.meta?.safety?.emergency ? (
                      <p className="mt-1 text-[10px] font-bold text-rose-600">
                        Safety flag: {message.meta.safety.reason}
                      </p>
                    ) : null}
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
                );
              })}
            </div>
          </div>
        ) : (
          <EmptyState title="Conversation unavailable" />
        )}
      </Modal>
    </div>
  );
}
