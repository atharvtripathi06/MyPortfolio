import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  RefreshCw,
  Search,
  UserX,
  X,
  XCircle,
} from "lucide-react";
import { PageHeader } from "@/components/staff/PageHeader";
import { ConfirmDialog } from "@/components/staff/ConfirmDialog";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, Skeleton } from "@/components/ui/Feedback";
import { Field, Input, Select } from "@/components/ui/Field";
import { Modal } from "@/components/ui/Modal";
import { useToast } from "@/components/ui/Toast";
import { api } from "@/services/api";
import type { Appointment, Department, Paginated, Slot } from "@/types";
import { formatDate, formatDateTime, formatTime, todayISO } from "@/lib/utils";

const PAGE_SIZE = 20;

export function AppointmentsPage() {
  const { toast } = useToast();

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [department, setDepartment] = useState("");
  const [date, setDate] = useState("");
  const [offset, setOffset] = useState(0);

  const [data, setData] = useState<Paginated<Appointment> | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionId, setActionId] = useState<number | null>(null);

  const [detail, setDetail] = useState<Appointment | null>(null);
  const [cancelTarget, setCancelTarget] = useState<Appointment | null>(null);
  const [cancelLoading, setCancelLoading] = useState(false);

  const [rescheduleTarget, setRescheduleTarget] = useState<Appointment | null>(null);
  const [rescheduleDate, setRescheduleDate] = useState(todayISO());
  const [rescheduleSlots, setRescheduleSlots] = useState<Slot[]>([]);
  const [rescheduleLoading, setRescheduleLoading] = useState(false);
  const [rescheduleSubmitting, setRescheduleSubmitting] = useState(false);
  const [selectedSlot, setSelectedSlot] = useState<number | null>(null);

  useEffect(() => {
    api
      .getDepartments()
      .then((response) => setDepartments(response.items))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim());
      setOffset(0);
    }, 350);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const load = useCallback(
    async (showSkeleton = true) => {
      if (showSkeleton) setLoading(true);
      setError(null);
      try {
        const response = await api.getAppointments({
          search: search || undefined,
          status: status || undefined,
          department: department || undefined,
          date: date || undefined,
          limit: PAGE_SIZE,
          offset,
        });
        setData(response);
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : "Unable to load appointments.");
      } finally {
        setLoading(false);
      }
    },
    [search, status, department, date, offset],
  );

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!rescheduleTarget) return;
    let cancelled = false;
    setRescheduleLoading(true);
    setSelectedSlot(null);
    api
      .getDoctorSlots(rescheduleTarget.doctor.id, rescheduleDate)
      .then((response) => {
        if (!cancelled) setRescheduleSlots(response.slots);
      })
      .catch((caught) => {
        if (!cancelled) {
          setRescheduleSlots([]);
          toast(caught instanceof Error ? caught.message : "Unable to load slots.", {
            variant: "error",
          });
        }
      })
      .finally(() => {
        if (!cancelled) setRescheduleLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [rescheduleTarget, rescheduleDate, toast]);

  const total = data?.total ?? 0;
  const pageStart = total === 0 ? 0 : offset + 1;
  const pageEnd = Math.min(offset + PAGE_SIZE, total);

  const activeFilters = useMemo(
    () => Boolean(search || status || department || date),
    [search, status, department, date],
  );

  const resetFilters = () => {
    setSearchInput("");
    setSearch("");
    setStatus("");
    setDepartment("");
    setDate("");
    setOffset(0);
  };

  const updateStatus = async (appointment: Appointment, nextStatus: string) => {
    setActionId(appointment.id);
    try {
      await api.setAppointmentStatus(appointment.reference, nextStatus);
      toast(`Appointment ${appointment.reference} updated`, {
        description: `Status set to ${nextStatus.replace(/_/g, " ")}.`,
        variant: "success",
      });
      setDetail(null);
      await load(false);
    } catch (caught) {
      toast("Could not update appointment", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setActionId(null);
    }
  };

  const confirmCancel = async () => {
    if (!cancelTarget) return;
    setCancelLoading(true);
    try {
      await api.cancelAppointment(cancelTarget.reference, "Cancelled by hospital staff");
      toast(`Appointment ${cancelTarget.reference} cancelled`, {
        description: "The slot is available again and the record is preserved.",
        variant: "success",
      });
      setCancelTarget(null);
      setDetail(null);
      await load(false);
    } catch (caught) {
      toast("Could not cancel appointment", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setCancelLoading(false);
    }
  };

  const confirmReschedule = async () => {
    if (!rescheduleTarget || !selectedSlot) return;
    setRescheduleSubmitting(true);
    try {
      const result = await api.rescheduleAppointment(rescheduleTarget.reference, selectedSlot);
      toast(`Appointment ${rescheduleTarget.reference} rescheduled`, {
        description: `New time: ${formatDateTime(result.appointment.slot.start_time)}.`,
        variant: "success",
      });
      setRescheduleTarget(null);
      setSelectedSlot(null);
      await load(false);
    } catch (caught) {
      toast("Could not reschedule appointment", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setRescheduleSubmitting(false);
    }
  };

  const openReschedule = (appointment: Appointment) => {
    setDetail(null);
    setRescheduleDate(todayISO());
    setSelectedSlot(null);
    setRescheduleTarget(appointment);
  };

  return (
    <div>
      <PageHeader
        eyebrow="Appointments"
        title="Appointment book"
        description="Search and filter every booking created by MediFlow or by staff. Changes are written transactionally."
        actions={
          <Button variant="outline" onClick={() => void load()} loading={loading}>
            <RefreshCw className="h-4 w-4" aria-hidden />
            Refresh
          </Button>
        }
      />

      <Card className="mb-4 p-3 sm:p-4">
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-[1.5fr_1fr_1fr_1fr]">
          <Field label="Search">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden
              />
              <Input
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="Reference, patient, contact or doctor"
                className="pl-9 pr-8"
              />
              {searchInput ? (
                <button
                  type="button"
                  onClick={() => setSearchInput("")}
                  className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 hover:text-slate-600"
                  aria-label="Clear search"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              ) : null}
            </div>
          </Field>
          <Field label="Status">
            <Select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setOffset(0);
              }}
            >
              <option value="">All statuses</option>
              <option value="confirmed">Confirmed</option>
              <option value="completed">Completed</option>
              <option value="cancelled">Cancelled</option>
              <option value="no_show">No show</option>
            </Select>
          </Field>
          <Field label="Department">
            <Select
              value={department}
              onChange={(event) => {
                setDepartment(event.target.value);
                setOffset(0);
              }}
            >
              <option value="">All departments</option>
              {departments.map((item) => (
                <option key={item.id} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Date">
            <Input
              type="date"
              value={date}
              onChange={(event) => {
                setDate(event.target.value);
                setOffset(0);
              }}
            />
          </Field>
        </div>
        {activeFilters ? (
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <Badge tone="teal" dot>
              Filters active
            </Badge>
            <button
              type="button"
              onClick={resetFilters}
              className="text-[11px] font-semibold text-slate-500 underline-offset-2 hover:text-teal-700 hover:underline"
            >
              Clear all
            </button>
          </div>
        ) : null}
      </Card>

      {error ? (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      ) : null}

      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
          <div>
            <p className="text-xs font-bold text-ink">Bookings</p>
            <p className="text-[11px] text-slate-400">
              {total === 0 ? "No matching appointments" : `Showing ${pageStart}–${pageEnd} of ${total}`}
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
              <Skeleton key={index} className="h-12" />
            ))}
          </div>
        ) : !data || data.items.length === 0 ? (
          <EmptyState
            icon={<CalendarDays className="h-5 w-5" />}
            title={activeFilters ? "No appointments match those filters" : "No appointments yet"}
            description={
              activeFilters
                ? "Try a different status, department, date or search term."
                : "Bookings created through the patient assistant will appear here."
            }
            action={
              activeFilters ? (
                <Button variant="outline" size="sm" onClick={resetFilters}>
                  Clear filters
                </Button>
              ) : null
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left">
              <thead>
                <tr className="border-b border-slate-100 bg-slate-50/70 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  <th className="px-4 py-2.5">Reference</th>
                  <th className="px-4 py-2.5">Patient</th>
                  <th className="px-4 py-2.5">Doctor</th>
                  <th className="px-4 py-2.5">Schedule</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((appointment) => (
                  <tr key={appointment.id} className="group transition hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <p className="font-mono text-xs font-bold text-ink">{appointment.reference}</p>
                      <p className="text-[10px] text-slate-400">
                        {formatDate(appointment.created_at)}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-xs font-semibold text-ink">{appointment.patient.name}</p>
                      <p className="text-[10px] text-slate-400">{appointment.patient.contact}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-xs font-semibold text-ink">{appointment.doctor.name}</p>
                      <p className="text-[10px] text-slate-400">{appointment.doctor.department}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-xs font-semibold text-ink">
                        {formatDate(appointment.slot.start_time)}
                      </p>
                      <p className="text-[10px] text-slate-400">
                        {formatTime(appointment.slot.start_time)} –{" "}
                        {formatTime(appointment.slot.end_time)}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={appointment.status} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          type="button"
                          onClick={() => setDetail(appointment)}
                          className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-ink"
                          aria-label={`View ${appointment.reference}`}
                          title="View details"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        {appointment.status === "confirmed" ? (
                          <>
                            <button
                              type="button"
                              onClick={() => openReschedule(appointment)}
                              className="rounded-lg p-1.5 text-slate-400 transition hover:bg-teal-50 hover:text-teal-700"
                              aria-label={`Reschedule ${appointment.reference}`}
                              title="Reschedule"
                            >
                              <CalendarClock className="h-4 w-4" />
                            </button>
                            <button
                              type="button"
                              onClick={() => setCancelTarget(appointment)}
                              className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
                              aria-label={`Cancel ${appointment.reference}`}
                              title="Cancel"
                            >
                              <XCircle className="h-4 w-4" />
                            </button>
                          </>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal
        open={Boolean(detail)}
        onClose={() => setDetail(null)}
        title={detail ? `Appointment ${detail.reference}` : "Appointment"}
        description={detail ? `Created ${formatDateTime(detail.created_at)}` : undefined}
        size="md"
        footer={
          detail ? (
            <>
              <Button variant="ghost" onClick={() => setDetail(null)}>
                Close
              </Button>
              {detail.status === "confirmed" ? (
                <>
                  <Button
                    variant="outline"
                    onClick={() => updateStatus(detail, "no_show")}
                    loading={actionId === detail.id}
                  >
                    <UserX className="h-4 w-4" aria-hidden />
                    No show
                  </Button>
                  <Button
                    variant="teal"
                    onClick={() => updateStatus(detail, "completed")}
                    loading={actionId === detail.id}
                  >
                    <CheckCircle2 className="h-4 w-4" aria-hidden />
                    Mark completed
                  </Button>
                </>
              ) : null}
            </>
          ) : null
        }
      >
        {detail ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={detail.status} />
              <Badge tone="slate">{detail.doctor.department}</Badge>
            </div>
            <dl className="grid gap-x-4 gap-y-3 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Patient
                </dt>
                <dd className="font-semibold text-ink">{detail.patient.name}</dd>
                <dd className="text-xs text-slate-500">{detail.patient.contact}</dd>
              </div>
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Doctor
                </dt>
                <dd className="font-semibold text-ink">{detail.doctor.name}</dd>
                <dd className="text-xs text-slate-500">{detail.doctor.specialization}</dd>
              </div>
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Schedule
                </dt>
                <dd className="font-semibold text-ink">{formatDate(detail.slot.start_time)}</dd>
                <dd className="text-xs text-slate-500">
                  {formatTime(detail.slot.start_time)} – {formatTime(detail.slot.end_time)} IST
                </dd>
              </div>
              <div>
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Last updated
                </dt>
                <dd className="font-semibold text-ink">{formatDateTime(detail.updated_at)}</dd>
                {detail.cancelled_at ? (
                  <dd className="text-xs text-rose-600">
                    Cancelled {formatDateTime(detail.cancelled_at)}
                  </dd>
                ) : null}
              </div>
              <div className="sm:col-span-2">
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Reason
                </dt>
                <dd className="text-xs leading-relaxed text-slate-600">
                  {detail.reason || "No reason captured."}
                </dd>
              </div>
            </dl>

            {detail.status === "confirmed" ? (
              <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                <Button variant="outline" size="sm" onClick={() => openReschedule(detail)}>
                  <CalendarClock className="h-3.5 w-3.5" aria-hidden />
                  Reschedule
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => {
                    setCancelTarget(detail);
                  }}
                >
                  <XCircle className="h-3.5 w-3.5" aria-hidden />
                  Cancel appointment
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}
      </Modal>

      <Modal
        open={Boolean(rescheduleTarget)}
        onClose={() => setRescheduleTarget(null)}
        title="Reschedule appointment"
        description={
          rescheduleTarget
            ? `${rescheduleTarget.reference} · ${rescheduleTarget.patient.name} · ${rescheduleTarget.doctor.name}`
            : undefined
        }
        size="md"
        footer={
          <>
            <Button variant="ghost" onClick={() => setRescheduleTarget(null)}>
              Cancel
            </Button>
            <Button
              onClick={() => void confirmReschedule()}
              disabled={!selectedSlot}
              loading={rescheduleSubmitting}
            >
              Confirm new time
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label="Choose a date" hint="Slots are fetched live from the doctor's availability.">
            <Input
              type="date"
              min={todayISO()}
              value={rescheduleDate}
              onChange={(event) => setRescheduleDate(event.target.value)}
            />
          </Field>

          {rescheduleLoading ? (
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {Array.from({ length: 6 }).map((_, index) => (
                <Skeleton key={index} className="h-11" />
              ))}
            </div>
          ) : rescheduleSlots.length === 0 ? (
            <EmptyState
              icon={<CalendarDays className="h-5 w-5" />}
              title="No open slots on this date"
              description="Try another date. Cancelled appointments release their slot automatically."
              className="py-8"
            />
          ) : (
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {rescheduleSlots.map((slot) => {
                const active = selectedSlot === slot.id;
                return (
                  <button
                    key={slot.id}
                    type="button"
                    onClick={() => setSelectedSlot(slot.id)}
                    className={`rounded-xl border px-3 py-2.5 text-xs font-bold transition ${
                      active
                        ? "border-teal-500 bg-teal-50 text-teal-700 ring-2 ring-teal-500/20"
                        : "border-slate-200 bg-white text-slate-600 hover:border-teal-300"
                    }`}
                  >
                    {formatTime(slot.start_time)}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </Modal>

      <ConfirmDialog
        open={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        onConfirm={() => void confirmCancel()}
        title="Cancel this appointment?"
        description={
          cancelTarget
            ? `${cancelTarget.reference} for ${cancelTarget.patient.name} will be cancelled. The slot becomes available again and the appointment history is preserved.`
            : ""
        }
        confirmLabel="Cancel appointment"
        cancelLabel="Keep appointment"
        variant="danger"
        loading={cancelLoading}
      />
    </div>
  );
}
