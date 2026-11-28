import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CalendarPlus,
  Check,
  Clock3,
  IndianRupee,
  Plus,
  RefreshCw,
  Search,
  Stethoscope,
  UserRoundPlus,
  Users,
} from "lucide-react";
import { PageHeader } from "@/components/staff/PageHeader";
import { StatCard } from "@/components/staff/StatCard";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, Skeleton } from "@/components/ui/Feedback";
import { Field, Input, Select, Textarea } from "@/components/ui/Field";
import { Modal } from "@/components/ui/Modal";
import { useToast } from "@/components/ui/Toast";
import { api } from "@/services/api";
import type { Department, Doctor } from "@/types";
import { cn, initials, todayISO } from "@/lib/utils";

const DAY_LABELS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const TIME_PRESETS = [
  { label: "Morning", times: "09:00, 09:30, 10:00, 10:30, 11:00, 11:30" },
  { label: "Afternoon", times: "14:00, 14:30, 15:00, 15:30, 16:00, 16:30" },
  { label: "Evening", times: "17:00, 17:30, 18:00, 18:30" },
];

interface DoctorForm {
  name: string;
  department_id: string;
  specialization: string;
  qualifications: string;
  languages: string;
  experience_years: string;
  consultation_fee: string;
  appointment_duration_minutes: string;
  available_days: number[];
  bio: string;
}

const emptyForm: DoctorForm = {
  name: "",
  department_id: "",
  specialization: "",
  qualifications: "",
  languages: "English, Hindi",
  experience_years: "5",
  consultation_fee: "600",
  appointment_duration_minutes: "30",
  available_days: [1, 2, 3, 4, 5],
  bio: "",
};

export function DoctorsPage() {
  const { toast } = useToast();
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const [search, setSearch] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("");

  const [addOpen, setAddOpen] = useState(false);
  const [form, setForm] = useState<DoctorForm>(emptyForm);
  const [saving, setSaving] = useState(false);

  const [slotTarget, setSlotTarget] = useState<Doctor | null>(null);
  const [slotDate, setSlotDate] = useState(todayISO());
  const [slotTimes, setSlotTimes] = useState(TIME_PRESETS[0].times);
  const [slotSaving, setSlotSaving] = useState(false);

  const load = useCallback(async (showSkeleton = true) => {
    if (showSkeleton) setLoading(true);
    setError(null);
    try {
      const [doctorResponse, departmentResponse] = await Promise.all([
        api.getDoctors(undefined, false),
        api.getDepartments(),
      ]);
      setDoctors(doctorResponse.items);
      setDepartments(departmentResponse.items);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to load doctors.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return doctors.filter((doctor) => {
      if (departmentFilter && String(doctor.department_id) !== departmentFilter) return false;
      if (!term) return true;
      return (
        doctor.name.toLowerCase().includes(term) ||
        doctor.specialization.toLowerCase().includes(term) ||
        (doctor.department ?? "").toLowerCase().includes(term)
      );
    });
  }, [doctors, search, departmentFilter]);

  const activeCount = doctors.filter((doctor) => doctor.active).length;

  const toggleActive = async (doctor: Doctor) => {
    setBusyId(doctor.id);
    try {
      await api.updateDoctor(doctor.id, { active: !doctor.active });
      toast(`${doctor.name} ${doctor.active ? "deactivated" : "reactivated"}`, {
        description: doctor.active
          ? "New bookings will no longer offer this doctor."
          : "The doctor is available for new bookings again.",
        variant: "success",
      });
      await load(false);
    } catch (caught) {
      toast("Could not update doctor", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setBusyId(null);
    }
  };

  const submitDoctor = async () => {
    if (!form.name.trim() || !form.department_id || !form.specialization.trim()) {
      toast("Missing required fields", {
        description: "Name, department and specialization are required.",
        variant: "error",
      });
      return;
    }
    if (form.available_days.length === 0) {
      toast("Choose at least one available day", { variant: "error" });
      return;
    }
    setSaving(true);
    try {
      await api.createDoctor({
        name: form.name.trim(),
        department_id: Number(form.department_id),
        specialization: form.specialization.trim(),
        qualifications: form.qualifications.trim(),
        languages: form.languages.trim() || "English",
        experience_years: Number(form.experience_years) || 0,
        consultation_fee: Number(form.consultation_fee) || 0,
        appointment_duration_minutes: Number(form.appointment_duration_minutes) || 30,
        available_days: form.available_days.join(","),
        bio: form.bio.trim(),
        active: true,
      });
      toast("Doctor added", {
        description: `${form.name.trim()} is now in the catalog. Add availability next.`,
        variant: "success",
      });
      setAddOpen(false);
      setForm(emptyForm);
      await load(false);
    } catch (caught) {
      toast("Could not add doctor", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  const submitSlots = async () => {
    if (!slotTarget) return;
    const times = slotTimes
      .split(/[\s,]+/)
      .map((value) => value.trim())
      .filter(Boolean);
    if (times.length === 0) {
      toast("Enter at least one time", { description: "Use 24-hour HH:MM, separated by commas.", variant: "error" });
      return;
    }
    setSlotSaving(true);
    try {
      const result = await api.createSlots(slotTarget.id, slotDate, times);
      toast("Availability updated", {
        description: `${result.created} slot${result.created === 1 ? "" : "s"} created${
          result.skipped ? `, ${result.skipped} already existed` : ""
        }.`,
        variant: "success",
      });
      setSlotTarget(null);
    } catch (caught) {
      toast("Could not create slots", {
        description: caught instanceof Error ? caught.message : undefined,
        variant: "error",
      });
    } finally {
      setSlotSaving(false);
    }
  };

  const toggleDay = (day: number) => {
    setForm((current) => ({
      ...current,
      available_days: current.available_days.includes(day)
        ? current.available_days.filter((value) => value !== day)
        : [...current.available_days, day].sort((a, b) => a - b),
    }));
  };

  return (
    <div>
      <PageHeader
        eyebrow="Care team"
        title="Doctors & availability"
        description="Manage the clinical catalog and publish real bookable slots. Inactive doctors are hidden from the patient assistant."
        actions={
          <>
            <Button variant="outline" onClick={() => void load()} loading={loading}>
              <RefreshCw className="h-4 w-4" aria-hidden />
              Refresh
            </Button>
            <Button
              onClick={() => {
                setForm({ ...emptyForm, department_id: departments[0] ? String(departments[0].id) : "" });
                setAddOpen(true);
              }}
            >
              <UserRoundPlus className="h-4 w-4" aria-hidden />
              Add doctor
            </Button>
          </>
        }
      />

      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <StatCard label="Active doctors" value={activeCount} icon={<Stethoscope className="h-5 w-5" />} tone="teal" />
        <StatCard label="Total doctors" value={doctors.length} icon={<Users className="h-5 w-5" />} tone="navy" />
        <StatCard
          label="Departments"
          value={departments.length}
          hint="Catalog-wide"
          icon={<CalendarPlus className="h-5 w-5" />}
          tone="violet"
        />
      </div>

      <Card className="mb-4 p-3 sm:p-4">
        <div className="grid gap-2.5 sm:grid-cols-[1.6fr_1fr]">
          <Field label="Search doctors">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden
              />
              <Input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Name, specialization or department"
                className="pl-9"
              />
            </div>
          </Field>
          <Field label="Department">
            <Select value={departmentFilter} onChange={(event) => setDepartmentFilter(event.target.value)}>
              <option value="">All departments</option>
              {departments.map((department) => (
                <option key={department.id} value={department.id}>
                  {department.name}
                </option>
              ))}
            </Select>
          </Field>
        </div>
      </Card>

      {error ? (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      ) : null}

      {loading && doctors.length === 0 ? (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-52" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Stethoscope className="h-5 w-5" />}
            title="No doctors match"
            description="Adjust the search or department filter, or add a new doctor."
            action={
              <Button variant="outline" size="sm" onClick={() => { setSearch(""); setDepartmentFilter(""); }}>
                Clear filters
              </Button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((doctor) => (
            <Card
              key={doctor.id}
              className={cn("flex flex-col p-4", !doctor.active && "bg-slate-50/60 opacity-80")}
            >
              <div className="flex items-start gap-3">
                <span
                  className={cn(
                    "flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-xs font-bold",
                    doctor.active ? "bg-navy-900 text-white" : "bg-slate-200 text-slate-500",
                  )}
                >
                  {initials(doctor.name)}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-display text-sm font-bold text-ink">{doctor.name}</p>
                  <p className="truncate text-[11px] text-slate-500">{doctor.specialization}</p>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5">
                    <Badge tone={doctor.active ? "teal" : "slate"} dot>
                      {doctor.active ? "Active" : "Inactive"}
                    </Badge>
                    {doctor.department ? <Badge tone="slate">{doctor.department}</Badge> : null}
                  </div>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked={doctor.active}
                  aria-label={`${doctor.active ? "Deactivate" : "Activate"} ${doctor.name}`}
                  onClick={() => void toggleActive(doctor)}
                  disabled={busyId === doctor.id}
                  className={cn(
                    "relative h-5 w-9 shrink-0 rounded-full transition focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-400",
                    doctor.active ? "bg-teal-600" : "bg-slate-300",
                    busyId === doctor.id && "opacity-60",
                  )}
                >
                  <span
                    className={cn(
                      "absolute top-0.5 h-4 w-4 rounded-full bg-white shadow-sm transition-all",
                      doctor.active ? "left-[18px]" : "left-0.5",
                    )}
                  />
                </button>
              </div>

              <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 px-2.5 py-2 text-center">
                <div>
                  <p className="text-[9px] uppercase tracking-wider text-slate-400">Experience</p>
                  <p className="text-[11px] font-bold text-ink">{doctor.experience_years} yrs</p>
                </div>
                <div>
                  <p className="text-[9px] uppercase tracking-wider text-slate-400">Fee</p>
                  <p className="inline-flex items-center text-[11px] font-bold text-ink">
                    <IndianRupee className="h-3 w-3" aria-hidden />
                    {doctor.consultation_fee}
                  </p>
                </div>
                <div>
                  <p className="text-[9px] uppercase tracking-wider text-slate-400">Slot</p>
                  <p className="inline-flex items-center gap-0.5 text-[11px] font-bold text-ink">
                    <Clock3 className="h-3 w-3" aria-hidden />
                    {doctor.appointment_duration_minutes}m
                  </p>
                </div>
              </div>

              <div className="mt-2.5 flex flex-wrap gap-1">
                {doctor.languages.map((language) => (
                  <span
                    key={language}
                    className="rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-semibold text-teal-700"
                  >
                    {language}
                  </span>
                ))}
              </div>

              <div className="mt-2 flex flex-wrap items-center gap-1">
                <span className="text-[10px] font-semibold text-slate-400">Days:</span>
                {DAY_LABELS.map((label, index) => (
                  <span
                    key={label}
                    className={cn(
                      "rounded px-1.5 py-0.5 text-[9px] font-bold",
                      doctor.available_days.includes(index)
                        ? "bg-navy-900/5 text-navy-800"
                        : "bg-slate-100 text-slate-300",
                    )}
                  >
                    {label}
                  </span>
                ))}
              </div>

              <div className="mt-auto flex items-center gap-2 pt-3">
                <Button
                  size="sm"
                  variant="outline"
                  className="flex-1"
                  onClick={() => {
                    setSlotTarget(doctor);
                    setSlotDate(todayISO());
                    setSlotTimes(TIME_PRESETS[0].times);
                  }}
                >
                  <CalendarPlus className="h-3.5 w-3.5" aria-hidden />
                  Add availability
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={addOpen}
        onClose={() => setAddOpen(false)}
        title="Add a doctor"
        description="Creates a catalog entry. Publish bookable slots afterwards."
        size="lg"
        footer={
          <>
            <Button variant="ghost" onClick={() => setAddOpen(false)}>
              Cancel
            </Button>
            <Button onClick={() => void submitDoctor()} loading={saving}>
              <Plus className="h-4 w-4" aria-hidden />
              Add doctor
            </Button>
          </>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Full name" required className="sm:col-span-2">
            <Input
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
              placeholder="Dr. Meera Krishnan"
            />
          </Field>
          <Field label="Department" required>
            <Select
              value={form.department_id}
              onChange={(event) => setForm({ ...form, department_id: event.target.value })}
            >
              <option value="">Select department</option>
              {departments.map((department) => (
                <option key={department.id} value={department.id}>
                  {department.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Specialization" required>
            <Input
              value={form.specialization}
              onChange={(event) => setForm({ ...form, specialization: event.target.value })}
              placeholder="Interventional cardiology"
            />
          </Field>
          <Field label="Qualifications">
            <Input
              value={form.qualifications}
              onChange={(event) => setForm({ ...form, qualifications: event.target.value })}
              placeholder="MBBS, MD"
            />
          </Field>
          <Field label="Languages" hint="Comma separated">
            <Input
              value={form.languages}
              onChange={(event) => setForm({ ...form, languages: event.target.value })}
              placeholder="English, Hindi, Kannada"
            />
          </Field>
          <Field label="Experience (years)">
            <Input
              type="number"
              min={0}
              max={60}
              value={form.experience_years}
              onChange={(event) => setForm({ ...form, experience_years: event.target.value })}
            />
          </Field>
          <Field label="Consultation fee (₹)">
            <Input
              type="number"
              min={0}
              value={form.consultation_fee}
              onChange={(event) => setForm({ ...form, consultation_fee: event.target.value })}
            />
          </Field>
          <Field label="Appointment duration (minutes)">
            <Input
              type="number"
              min={10}
              max={120}
              step={5}
              value={form.appointment_duration_minutes}
              onChange={(event) =>
                setForm({ ...form, appointment_duration_minutes: event.target.value })
              }
            />
          </Field>
          <Field label="Available days" required>
            <div className="flex flex-wrap gap-1.5">
              {DAY_LABELS.map((label, index) => {
                const selected = form.available_days.includes(index);
                return (
                  <button
                    key={label}
                    type="button"
                    onClick={() => toggleDay(index)}
                    className={cn(
                      "inline-flex items-center gap-1 rounded-lg border px-2 py-1.5 text-[11px] font-semibold transition",
                      selected
                        ? "border-teal-500 bg-teal-50 text-teal-700"
                        : "border-slate-200 bg-white text-slate-500 hover:border-slate-300",
                    )}
                  >
                    {selected ? <Check className="h-3 w-3" aria-hidden /> : null}
                    {label}
                  </button>
                );
              })}
            </div>
          </Field>
          <Field label="Short bio" className="sm:col-span-2">
            <Textarea
              value={form.bio}
              onChange={(event) => setForm({ ...form, bio: event.target.value })}
              placeholder="Optional profile summary shown to staff."
            />
          </Field>
        </div>
      </Modal>

      <Modal
        open={Boolean(slotTarget)}
        onClose={() => setSlotTarget(null)}
        title="Publish availability"
        description={
          slotTarget
            ? `${slotTarget.name} · ${slotTarget.department ?? "Unassigned"} · ${slotTarget.appointment_duration_minutes}-minute slots`
            : undefined
        }
        size="md"
        footer={
          <>
            <Button variant="ghost" onClick={() => setSlotTarget(null)}>
              Cancel
            </Button>
            <Button onClick={() => void submitSlots()} loading={slotSaving}>
              Create slots
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label="Date" hint="Slots are stored in UTC and displayed in Asia/Kolkata.">
            <Input
              type="date"
              min={todayISO()}
              value={slotDate}
              onChange={(event) => setSlotDate(event.target.value)}
            />
          </Field>
          <Field label="Times (24-hour HH:MM)" hint="Separate with commas or spaces.">
            <Textarea
              value={slotTimes}
              onChange={(event) => setSlotTimes(event.target.value)}
              placeholder="09:00, 09:30, 10:00"
            />
          </Field>
          <div className="flex flex-wrap gap-1.5">
            {TIME_PRESETS.map((preset) => (
              <button
                key={preset.label}
                type="button"
                onClick={() => setSlotTimes(preset.times)}
                className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 transition hover:border-teal-300 hover:text-teal-700"
              >
                {preset.label}
              </button>
            ))}
          </div>
          <p className="rounded-xl bg-teal-50 px-3 py-2 text-[11px] leading-relaxed text-teal-800">
            Existing times are skipped safely. Double bookings are prevented by a database
            uniqueness constraint on active appointments.
          </p>
        </div>
      </Modal>
    </div>
  );
}
