import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import MultiSelect from "../components/MultiSelect";
import { adminApi } from "../api/adminApi";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type {
  ConsultationRequest,
  ConsultationRequestPayload,
  ConsultationStatus,
  ContactMethod,
  Category,
  HealthIssue,
  Symptom,
  Doctor,
} from "../types";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
import { toast } from "@/shared/components/ui/sonner";
import { Switch } from "@/shared/components/ui/switch";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/shared/components/ui/alert-dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/shared/components/ui/table";

const statusOptions: ConsultationStatus[] = ["created", "scheduled", "cancelled", "appeared", "completed"];
const contactMethodOptions: ContactMethod[] = ["email", "phone", "whatsapp", "none"];

type FormErrors = Partial<Record<keyof ConsultationRequestPayload, string>>;

type ConsultationFormState = {
  id: string;
  public_request_id: string;
  status: ConsultationStatus;
  preferred_contact_method: ContactMethod | "";
  name: string;
  email: string;
  phone: string;
  timezone: string;
  preferred_datetime: string;
  notes: string;
  category_id: string;
  health_issue_id: string;
  symptom_ids: string[];
  doctor_id: string;
  consent_to_store_data: boolean;
  internal_notes: string;
};

const createEmptyForm = (): ConsultationFormState => ({
  id: "",
  public_request_id: "",
  status: "created",
  preferred_contact_method: "",
  name: "",
  email: "",
  phone: "",
  timezone: "",
  preferred_datetime: "",
  notes: "",
  category_id: "",
  health_issue_id: "",
  symptom_ids: [],
  doctor_id: "",
  consent_to_store_data: false,
  internal_notes: "",
});

const getStatusColor = (status: ConsultationStatus): string => {
  switch (status) {
    case "created":
      return "bg-blue-500/20 text-blue-400";
    case "scheduled":
      return "bg-indigo-500/20 text-indigo-400";
    case "cancelled":
      return "bg-red-500/20 text-red-400";
    case "appeared":
      return "bg-amber-500/20 text-amber-400";
    case "completed":
      return "bg-green-500/20 text-green-400";
    default:
      return "bg-gray-500/20 text-gray-400";
  }
};

const getStatusLabel = (status: ConsultationStatus): string => {
  switch (status) {
    case "created":
      return "Created";
    case "scheduled":
      return "Scheduled";
    case "cancelled":
      return "Cancelled";
    case "appeared":
      return "Appeared";
    case "completed":
      return "Took Consultation";
    default:
      return status;
  }
};

const formatDateTime = (dateStr: string | undefined): string => {
  if (!dateStr) return "—";
  try {
    return new Date(dateStr).toLocaleString();
  } catch {
    return dateStr;
  }
};

const ConsultationsPage = () => {
  const [consultations, setConsultations] = useState<ConsultationRequest[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [healthIssues, setHealthIssues] = useState<HealthIssue[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [formState, setFormState] = useState<ConsultationFormState>(createEmptyForm());
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<ConsultationRequest | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [viewDetails, setViewDetails] = useState<ConsultationRequest | null>(null);

  const isEditing = Boolean(selectedId);

  const categoryMap = useMemo(() => new Map(categories.map((c) => [c.id, c.name])), [categories]);
  const healthIssueMap = useMemo(() => new Map(healthIssues.map((hi) => [hi.id, hi.name])), [healthIssues]);
  const doctorMap = useMemo(() => new Map(doctors.map((d) => [d.id, d.display_name || d.full_name])), [doctors]);

  const filteredConsultations = useMemo(() => {
    let result = consultations;
    if (statusFilter !== "all") {
      result = result.filter((c) => c.status === statusFilter);
    }
    if (searchTerm.trim()) {
      const query = searchTerm.trim().toLowerCase();
      result = result.filter(
        (c) =>
          c.public_request_id.toLowerCase().includes(query) ||
          (c.name?.toLowerCase().includes(query) ?? false),
      );
    }
    return result;
  }, [consultations, searchTerm, statusFilter]);

  const consultationStats = useMemo(() => {
    let cancelled = 0;
    let appeared = 0;
    let completed = 0;
    for (const consultation of consultations) {
      if (consultation.status === "cancelled") cancelled += 1;
      if (consultation.status === "appeared") appeared += 1;
      if (consultation.status === "completed") completed += 1;
    }
    return {
      total: consultations.length,
      cancelled,
      appeared,
      completed,
    };
  }, [consultations]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [consultationsData, categoriesData, healthIssuesData, symptomsData, doctorsData] = await Promise.all([
        adminApi.listConsultations({ maskPii: true }),
        adminApi.listCategories(),
        adminApi.listHealthIssues(),
        adminApi.listSymptoms(),
        adminApi.listDoctors(),
      ]);
      setConsultations(consultationsData);
      setCategories(categoriesData);
      setHealthIssues(healthIssuesData);
      setSymptoms(symptomsData);
      setDoctors(doctorsData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load data"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setErrors({});
    setSelectedId(null);
  };

  const handleViewDetails = async (consultation: ConsultationRequest) => {
    try {
      // Fetch full details without PII masking
      const fullDetails = await adminApi.getConsultation(consultation.id);
      setViewDetails(fullDetails);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load details"));
    }
  };

  const handleEdit = async (consultation: ConsultationRequest) => {
    try {
      // Fetch full details without PII masking for editing
      const fullDetails = await adminApi.getConsultation(consultation.id);
      setSelectedId(fullDetails.id);
      setFormState({
        id: fullDetails.id,
        public_request_id: fullDetails.public_request_id,
        status: fullDetails.status,
        preferred_contact_method: fullDetails.preferred_contact_method ?? "",
        name: fullDetails.name ?? "",
        email: fullDetails.email ?? "",
        phone: fullDetails.phone ?? "",
        timezone: fullDetails.timezone ?? "",
        preferred_datetime: fullDetails.preferred_datetime ?? "",
        notes: fullDetails.notes ?? "",
        category_id: fullDetails.category_id ?? "",
        health_issue_id: fullDetails.health_issue_id ?? "",
        symptom_ids: fullDetails.symptom_ids,
        doctor_id: fullDetails.doctor_id ?? "",
        consent_to_store_data: fullDetails.consent_to_store_data,
        internal_notes: fullDetails.internal_notes ?? "",
      });
      setErrors({});
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load consultation"));
    }
  };

  const validateForm = (): FormErrors => {
    const nextErrors: FormErrors = {};
    // Consultation requests can be anonymous, so minimal validation
    return nextErrors;
  };

  const handleSave = async () => {
    const payload: ConsultationRequestPayload = {
      status: formState.status,
      preferred_contact_method: formState.preferred_contact_method || undefined,
      name: formState.name || undefined,
      email: formState.email || undefined,
      phone: formState.phone || undefined,
      timezone: formState.timezone || undefined,
      preferred_datetime: formState.preferred_datetime || undefined,
      notes: formState.notes || undefined,
      category_id: formState.category_id || undefined,
      health_issue_id: formState.health_issue_id || undefined,
      symptom_ids: formState.symptom_ids,
      doctor_id: formState.doctor_id || undefined,
      consent_to_store_data: formState.consent_to_store_data,
      internal_notes: formState.internal_notes || undefined,
    };

    const validationErrors = validateForm();
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast(getValidationMessage(validationErrors));
      return;
    }

    setIsSaving(true);
    try {
      if (isEditing && selectedId) {
        const updated = await adminApi.updateConsultation(selectedId, payload);
        setConsultations((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
        toast("Saved");
      } else {
        const created = await adminApi.createConsultation(payload);
        setConsultations((prev) => [created, ...prev]);
        setSelectedId(created.id);
        setFormState((prev) => ({
          ...prev,
          id: created.id,
          public_request_id: created.public_request_id,
        }));
        toast("Created");
      }
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to save"));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      const result = await adminApi.deleteConsultation(deleteTarget.id);
      setConsultations((prev) => prev.filter((c) => c.id !== deleteTarget.id));
      if (selectedId === deleteTarget.id) {
        resetForm();
      }
      toast(result?.message ?? "Deleted");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to delete"));
    } finally {
      setDeleteTarget(null);
    }
  };

  const handleSetStatus = async (consultation: ConsultationRequest, newStatus: ConsultationStatus) => {
    try {
      const updated = await adminApi.setConsultationStatus(consultation.id, newStatus);
      setConsultations((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
      toast(`Status changed to ${getStatusLabel(newStatus)}`);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to update status"));
    }
  };

  return (
    <AdminShell
      title="Consultations"
      description="Track consultation lifecycle and outcomes."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/">Back</Link>
          </Button>
        </div>
      }
    >
      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-1 items-center gap-3 flex-wrap">
            <Input
              placeholder="Search by ID or name"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="max-w-md"
            />
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-[130px]">
                <SelectValue placeholder="All statuses" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                {statusOptions.map((status) => (
                  <SelectItem key={status} value={status}>
                    {getStatusLabel(status)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              Refresh
            </Button>
          </div>
          <Button onClick={resetForm}>+ Manual Entry</Button>
        </div>

        <div className="rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-2))] p-3">
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            All consultations are handled on Google Meet. Meeting links are shared by doctors during chatbot flow.
          </p>
        </div>

        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-2))] px-4 py-3">
            <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">Made Consultations</p>
            <p className="text-2xl font-semibold text-[hsl(var(--text-primary))]">{consultationStats.total}</p>
          </div>
          <div className="rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-2))] px-4 py-3">
            <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">Cancelled</p>
            <p className="text-2xl font-semibold text-red-400">{consultationStats.cancelled}</p>
          </div>
          <div className="rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-2))] px-4 py-3">
            <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">Appeared</p>
            <p className="text-2xl font-semibold text-amber-400">{consultationStats.appeared}</p>
          </div>
          <div className="rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-2))] px-4 py-3">
            <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">Took Consultation</p>
            <p className="text-2xl font-semibold text-green-400">{consultationStats.completed}</p>
          </div>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>Request ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Contact</TableHead>
                <TableHead>Health Issue</TableHead>
                <TableHead>Doctor</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Created</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredConsultations.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={8} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading consultation requests..." : "No consultation requests found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredConsultations.map((consultation) => (
                  <TableRow key={consultation.id}>
                    <TableCell className="text-sm font-mono text-[hsl(var(--text-primary))]">
                      {consultation.public_request_id}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                      {consultation.name || <span className="text-[hsl(var(--text-tertiary))]">Anonymous</span>}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      <div className="space-y-1">
                        {consultation.email && <div className="text-xs">{consultation.email}</div>}
                        {consultation.phone && <div className="text-xs">{consultation.phone}</div>}
                        {!consultation.email && !consultation.phone && "—"}
                      </div>
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {consultation.health_issue_id
                        ? healthIssueMap.get(consultation.health_issue_id) ?? consultation.health_issue_id
                        : "—"}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {consultation.doctor_id
                        ? doctorMap.get(consultation.doctor_id) ?? consultation.doctor_id
                        : "—"}
                    </TableCell>
                    <TableCell>
                      <Select
                        value={consultation.status}
                        onValueChange={(value) => handleSetStatus(consultation, value as ConsultationStatus)}
                      >
                        <SelectTrigger className={`w-[150px] h-7 text-xs ${getStatusColor(consultation.status)}`}>
                          <SelectValue>{getStatusLabel(consultation.status)}</SelectValue>
                        </SelectTrigger>
                        <SelectContent>
                          {statusOptions.map((status) => (
                            <SelectItem key={status} value={status}>
                              {getStatusLabel(status)}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {formatDateTime(consultation.created_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleViewDetails(consultation)}>
                          View
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => handleEdit(consultation)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(consultation)}>
                          Delete
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </div>

      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-1">
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            {isEditing
              ? `Editing ${formState.public_request_id}`
              : "Manual entry (optional). Most requests should come from chatbot bookings."}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Request Details</h3>
        </div>

        {isEditing && (
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Request ID</label>
              <Input value={formState.public_request_id} readOnly className="opacity-70 font-mono" />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Status</label>
              <Select
                value={formState.status}
                onValueChange={(value) => setFormState((prev) => ({ ...prev, status: value as ConsultationStatus }))}
              >
                <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Select status" />
                </SelectTrigger>
                <SelectContent>
                  {statusOptions.map((status) => (
                    <SelectItem key={status} value={status}>
                      {getStatusLabel(status)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        )}

        <div className="space-y-4">
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Contact Information</h4>
          <p className="text-xs text-[hsl(var(--text-tertiary))]">
            All fields are optional to support anonymous requests.
          </p>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Name</label>
              <Input
                value={formState.name}
                onChange={(event) => setFormState((prev) => ({ ...prev, name: event.target.value }))}
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
                Preferred Contact Method
              </label>
              <Select
                value={formState.preferred_contact_method || "none"}
                onValueChange={(value) =>
                  setFormState((prev) => ({
                    ...prev,
                    preferred_contact_method: value === "none" ? "" : (value as ContactMethod),
                  }))
                }
              >
                <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Select method" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">Not specified</SelectItem>
                  {contactMethodOptions.map((method) => (
                    <SelectItem key={method} value={method}>
                      {method}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Email</label>
              <Input
                type="email"
                value={formState.email}
                onChange={(event) => setFormState((prev) => ({ ...prev, email: event.target.value }))}
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Phone</label>
              <Input
                value={formState.phone}
                onChange={(event) => setFormState((prev) => ({ ...prev, phone: event.target.value }))}
              />
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Scheduling</h4>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Timezone</label>
              <Input
                value={formState.timezone}
                onChange={(event) => setFormState((prev) => ({ ...prev, timezone: event.target.value }))}
                placeholder="e.g., America/New_York"
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Preferred Date/Time</label>
              <Input
                type="datetime-local"
                value={formState.preferred_datetime ? formState.preferred_datetime.slice(0, 16) : ""}
                onChange={(event) =>
                  setFormState((prev) => ({
                    ...prev,
                    preferred_datetime: event.target.value ? new Date(event.target.value).toISOString() : "",
                  }))
                }
              />
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Health Context</h4>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Category</label>
              <Select
                value={formState.category_id || "none"}
                onValueChange={(value) =>
                  setFormState((prev) => ({ ...prev, category_id: value === "none" ? "" : value }))
                }
              >
                <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">No category</SelectItem>
                  {categories.map((category) => (
                    <SelectItem key={category.id} value={category.id}>
                      {category.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Health Issue</label>
              <Select
                value={formState.health_issue_id || "none"}
                onValueChange={(value) =>
                  setFormState((prev) => ({ ...prev, health_issue_id: value === "none" ? "" : value }))
                }
              >
                <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Select health issue" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">No health issue</SelectItem>
                  {healthIssues.map((hi) => (
                    <SelectItem key={hi.id} value={hi.id}>
                      {hi.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Assigned Doctor</label>
              <Select
                value={formState.doctor_id || "none"}
                onValueChange={(value) =>
                  setFormState((prev) => ({ ...prev, doctor_id: value === "none" ? "" : value }))
                }
              >
                <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Select doctor" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">No doctor assigned</SelectItem>
                  {doctors.map((doctor) => (
                    <SelectItem key={doctor.id} value={doctor.id}>
                      {doctor.display_name || doctor.full_name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <label className="block text-label text-[hsl(var(--text-secondary))]">Symptoms</label>
              <MultiSelect
                options={symptoms.map((s) => ({ id: s.id, label: s.name }))}
                selected={formState.symptom_ids}
                onChange={(values) => setFormState((prev) => ({ ...prev, symptom_ids: values }))}
                emptyLabel="No symptoms available"
              />
            </div>
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Patient Notes</label>
          <Textarea
            value={formState.notes}
            onChange={(event) => setFormState((prev) => ({ ...prev, notes: event.target.value }))}
            className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            placeholder="Notes from the patient..."
          />
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Internal Notes (Admin Only)</label>
          <Textarea
            value={formState.internal_notes}
            onChange={(event) => setFormState((prev) => ({ ...prev, internal_notes: event.target.value }))}
            className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            placeholder="Internal admin notes..."
          />
        </div>

        <div className="flex items-center gap-3">
          <Switch
            checked={formState.consent_to_store_data}
            onCheckedChange={(checked) => setFormState((prev) => ({ ...prev, consent_to_store_data: checked }))}
          />
          <label className="text-label text-[hsl(var(--text-secondary))]">Consent to store data</label>
        </div>

        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-xs text-[hsl(var(--text-tertiary))]">
            {isEditing ? "Timestamps are updated automatically when you save." : "Timestamps will be set on first save."}
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={resetForm}>
              Clear
            </Button>
            <Button onClick={handleSave} disabled={isSaving || isLoading}>
              {isSaving ? "Saving..." : "Save"}
            </Button>
          </div>
        </div>
      </div>

      {/* View Details Dialog */}
      <AlertDialog open={Boolean(viewDetails)} onOpenChange={(open) => !open && setViewDetails(null)}>
        <AlertDialogContent className="max-w-2xl">
          <AlertDialogHeader>
            <AlertDialogTitle>Consultation Request: {viewDetails?.public_request_id}</AlertDialogTitle>
            <AlertDialogDescription asChild>
              <div className="space-y-4 text-left">
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Status</span>
                    <p className="font-medium">{viewDetails ? getStatusLabel(viewDetails.status) : "—"}</p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Created</span>
                    <p className="font-medium">{formatDateTime(viewDetails?.created_at)}</p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Name</span>
                    <p className="font-medium">{viewDetails?.name || "Anonymous"}</p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Contact Method</span>
                    <p className="font-medium">{viewDetails?.preferred_contact_method || "Not specified"}</p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Email</span>
                    <p className="font-medium">{viewDetails?.email || "—"}</p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Phone</span>
                    <p className="font-medium">{viewDetails?.phone || "—"}</p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Health Issue</span>
                    <p className="font-medium">
                      {viewDetails?.health_issue_id
                        ? healthIssueMap.get(viewDetails.health_issue_id) ?? viewDetails.health_issue_id
                        : "—"}
                    </p>
                  </div>
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Doctor</span>
                    <p className="font-medium">
                      {viewDetails?.doctor_id
                        ? doctorMap.get(viewDetails.doctor_id) ?? viewDetails.doctor_id
                        : "Not assigned"}
                    </p>
                  </div>
                </div>
                {viewDetails?.notes && (
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Patient Notes</span>
                    <p className="font-medium whitespace-pre-wrap">{viewDetails.notes}</p>
                  </div>
                )}
                {viewDetails?.internal_notes && (
                  <div>
                    <span className="text-xs text-[hsl(var(--text-tertiary))]">Internal Notes</span>
                    <p className="font-medium whitespace-pre-wrap">{viewDetails.internal_notes}</p>
                  </div>
                )}
              </div>
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Close</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                if (viewDetails) handleEdit(viewDetails);
                setViewDetails(null);
              }}
            >
              Edit
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Delete Confirmation Dialog */}
      <AlertDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete consultation request</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove request {deleteTarget?.public_request_id ?? "this entry"}. This cannot be
              undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete}>Delete</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </AdminShell>
  );
};

export default ConsultationsPage;
