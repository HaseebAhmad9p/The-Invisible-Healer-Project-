import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import MultiSelect from "../components/MultiSelect";
import { adminApi } from "../api/adminApi";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type {
  Doctor,
  DoctorPayload,
  DoctorStatus,
  Category,
  HealthIssue,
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

const statusOptions: DoctorStatus[] = ["active", "inactive"];
const consultationModeOptions = ["online", "in_person", "phone"];

type FormErrors = Partial<Record<keyof DoctorPayload, string>>;

type DoctorFormState = {
  id: string;
  full_name: string;
  display_name: string;
  photo_url: string;
  credentials: string;
  bio: string;
  specialty_category_ids: string[];
  health_issue_ids: string[];
  languages: string[];
  country: string;
  city: string;
  consultation_modes: string[];
  consultation_fee_note: string;
  booking_url: string;
  license_number: string;
  license_region: string;
  years_experience: number | null;
  status: DoctorStatus;
  is_featured: boolean;
  sort_order: number;
};

const createEmptyForm = (): DoctorFormState => ({
  id: "",
  full_name: "",
  display_name: "",
  photo_url: "",
  credentials: "",
  bio: "",
  specialty_category_ids: [],
  health_issue_ids: [],
  languages: [],
  country: "",
  city: "",
  consultation_modes: [],
  consultation_fee_note: "",
  booking_url: "",
  license_number: "",
  license_region: "",
  years_experience: null,
  status: "active",
  is_featured: false,
  sort_order: 0,
});

const DoctorsPage = () => {
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [healthIssues, setHealthIssues] = useState<HealthIssue[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [featuredFilter, setFeaturedFilter] = useState<string>("all");
  const [formState, setFormState] = useState<DoctorFormState>(createEmptyForm());
  const [languagesText, setLanguagesText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Doctor | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const isEditing = Boolean(selectedId);

  const categoryMap = useMemo(() => {
    return new Map(categories.map((category) => [category.id, category.name]));
  }, [categories]);

  const filteredDoctors = useMemo(() => {
    let result = doctors;
    if (statusFilter !== "all") {
      result = result.filter((doctor) => doctor.status === statusFilter);
    }
    if (featuredFilter === "featured") {
      result = result.filter((doctor) => doctor.is_featured);
    } else if (featuredFilter === "not_featured") {
      result = result.filter((doctor) => !doctor.is_featured);
    }
    if (searchTerm.trim()) {
      const query = searchTerm.trim().toLowerCase();
      result = result.filter(
        (doctor) =>
          doctor.id.toLowerCase().includes(query) ||
          doctor.full_name.toLowerCase().includes(query) ||
          (doctor.display_name?.toLowerCase().includes(query) ?? false),
      );
    }
    // Sort by sort_order, then by name
    result = [...result].sort((a, b) => {
      if (a.sort_order !== b.sort_order) return a.sort_order - b.sort_order;
      return a.full_name.localeCompare(b.full_name);
    });
    return result;
  }, [doctors, searchTerm, statusFilter, featuredFilter]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [doctorsData, categoriesData, healthIssuesData] = await Promise.all([
        adminApi.listDoctors(),
        adminApi.listCategories(),
        adminApi.listHealthIssues(),
      ]);
      setDoctors(doctorsData);
      setCategories(categoriesData);
      setHealthIssues(healthIssuesData);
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
    setLanguagesText("");
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (doctor: Doctor) => {
    setSelectedId(doctor.id);
    setFormState({
      id: doctor.id,
      full_name: doctor.full_name,
      display_name: doctor.display_name ?? "",
      photo_url: doctor.photo_url ?? "",
      credentials: doctor.credentials ?? "",
      bio: doctor.bio ?? "",
      specialty_category_ids: doctor.specialty_category_ids,
      health_issue_ids: doctor.health_issue_ids,
      languages: doctor.languages,
      country: doctor.country ?? "",
      city: doctor.city ?? "",
      consultation_modes: doctor.consultation_modes,
      consultation_fee_note: doctor.consultation_fee_note ?? "",
      booking_url: doctor.booking_url ?? "",
      license_number: doctor.license_number ?? "",
      license_region: doctor.license_region ?? "",
      years_experience: doctor.years_experience ?? null,
      status: doctor.status,
      is_featured: doctor.is_featured,
      sort_order: doctor.sort_order,
    });
    setLanguagesText(doctor.languages.join(", "));
    setErrors({});
  };

  const toggleConsultationMode = (mode: string) => {
    setFormState((prev) => ({
      ...prev,
      consultation_modes: prev.consultation_modes.includes(mode)
        ? prev.consultation_modes.filter((m) => m !== mode)
        : [...prev.consultation_modes, mode],
    }));
  };

  const validateForm = (payload: DoctorPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.full_name.trim()) {
      nextErrors.full_name = "Full name is required";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const languages = languagesText
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    const payload: DoctorPayload = {
      ...formState,
      languages,
      display_name: formState.display_name || undefined,
      photo_url: formState.photo_url || undefined,
      credentials: formState.credentials || undefined,
      bio: formState.bio || undefined,
      country: formState.country || undefined,
      city: formState.city || undefined,
      consultation_fee_note: formState.consultation_fee_note || undefined,
      booking_url: formState.booking_url || undefined,
      license_number: formState.license_number || undefined,
      license_region: formState.license_region || undefined,
      years_experience: formState.years_experience ?? undefined,
    };

    const validationErrors = validateForm(payload);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast(getValidationMessage(validationErrors));
      return;
    }

    setIsSaving(true);
    try {
      if (isEditing && selectedId) {
        const updated = await adminApi.updateDoctor(selectedId, payload);
        setDoctors((prev) => prev.map((doctor) => (doctor.id === updated.id ? updated : doctor)));
        toast("Saved");
      } else {
        const created = await adminApi.createDoctor(payload);
        setDoctors((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState((prev) => ({ ...prev, id: created.id }));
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
      const result = await adminApi.deleteDoctor(deleteTarget.id);
      setDoctors((prev) => prev.filter((doctor) => doctor.id !== deleteTarget.id));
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

  const handleActivate = async (doctor: Doctor) => {
    try {
      const updated = await adminApi.activateDoctor(doctor.id);
      setDoctors((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      toast("Activated");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to activate"));
    }
  };

  const handleDeactivate = async (doctor: Doctor) => {
    try {
      const updated = await adminApi.deactivateDoctor(doctor.id);
      setDoctors((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      toast("Deactivated");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to deactivate"));
    }
  };

  const handleToggleFeatured = async (doctor: Doctor) => {
    try {
      const updated = await adminApi.toggleDoctorFeatured(doctor.id);
      setDoctors((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      toast(updated.is_featured ? "Marked as featured" : "Removed from featured");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to toggle featured"));
    }
  };

  return (
    <AdminShell
      title="Doctors"
      description="Manage healthcare professional profiles and their specializations."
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
              placeholder="Search by name"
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
                    {status}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={featuredFilter} onValueChange={setFeaturedFilter}>
              <SelectTrigger className="w-[130px]">
                <SelectValue placeholder="All doctors" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All doctors</SelectItem>
                <SelectItem value="featured">Featured</SelectItem>
                <SelectItem value="not_featured">Not Featured</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              Refresh
            </Button>
          </div>
          <Button onClick={resetForm}>+ Add Doctor</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>Name</TableHead>
                <TableHead>Credentials</TableHead>
                <TableHead>Specialties</TableHead>
                <TableHead>Location</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Featured</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredDoctors.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading doctors..." : "No doctors found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredDoctors.map((doctor) => (
                  <TableRow key={doctor.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                      <div className="flex items-center gap-3">
                        {doctor.photo_url && (
                          <img
                            src={doctor.photo_url}
                            alt={doctor.full_name}
                            className="w-8 h-8 rounded-full object-cover"
                          />
                        )}
                        <div>
                          <div>{doctor.display_name || doctor.full_name}</div>
                          {doctor.display_name && (
                            <div className="text-xs text-[hsl(var(--text-tertiary))]">{doctor.full_name}</div>
                          )}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {doctor.credentials || "—"}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))] max-w-[150px]">
                      {doctor.specialty_category_ids.length > 0
                        ? doctor.specialty_category_ids.map((id) => categoryMap.get(id) ?? id).join(", ")
                        : "—"}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {[doctor.city, doctor.country].filter(Boolean).join(", ") || "—"}
                    </TableCell>
                    <TableCell>
                      <span
                        className={`text-xs uppercase tracking-wide px-2 py-1 rounded ${
                          doctor.status === "active"
                            ? "bg-green-500/20 text-green-400"
                            : "bg-gray-500/20 text-gray-400"
                        }`}
                      >
                        {doctor.status}
                      </span>
                    </TableCell>
                    <TableCell>
                      {doctor.is_featured && (
                        <span className="text-xs px-2 py-1 rounded bg-yellow-500/20 text-yellow-400">
                          Featured
                        </span>
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleToggleFeatured(doctor)}>
                          {doctor.is_featured ? "Unfeature" : "Feature"}
                        </Button>
                        {doctor.status === "inactive" && (
                          <Button size="sm" variant="outline" onClick={() => handleActivate(doctor)}>
                            Activate
                          </Button>
                        )}
                        {doctor.status === "active" && (
                          <Button size="sm" variant="outline" onClick={() => handleDeactivate(doctor)}>
                            Deactivate
                          </Button>
                        )}
                        <Button size="sm" variant="outline" onClick={() => handleEdit(doctor)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(doctor)}>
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
            {isEditing ? `Editing ${formState.id}` : "Create a new doctor profile"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Doctor Details</h3>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Full Name *</label>
            <Input
              value={formState.full_name}
              onChange={(event) => setFormState((prev) => ({ ...prev, full_name: event.target.value }))}
              aria-invalid={Boolean(errors.full_name)}
            />
            {errors.full_name && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.full_name}</p>}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Display Name</label>
            <Input
              value={formState.display_name}
              onChange={(event) => setFormState((prev) => ({ ...prev, display_name: event.target.value }))}
              placeholder="e.g., Dr. John Smith"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Credentials</label>
            <Input
              value={formState.credentials}
              onChange={(event) => setFormState((prev) => ({ ...prev, credentials: event.target.value }))}
              placeholder="e.g., MD, PhD, FACS"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Photo URL</label>
            <Input
              value={formState.photo_url}
              onChange={(event) => setFormState((prev) => ({ ...prev, photo_url: event.target.value }))}
              placeholder="https://..."
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Status</label>
            <Select
              value={formState.status}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, status: value as DoctorStatus }))}
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="Select status" />
              </SelectTrigger>
              <SelectContent>
                {statusOptions.map((status) => (
                  <SelectItem key={status} value={status}>
                    {status}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Sort Order</label>
            <Input
              type="number"
              min={0}
              value={formState.sort_order}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, sort_order: parseInt(event.target.value, 10) || 0 }))
              }
            />
          </div>
          <div className="flex items-center gap-3">
            <label className="text-label text-[hsl(var(--text-secondary))]">Featured</label>
            <Switch
              checked={formState.is_featured}
              onCheckedChange={(checked) => setFormState((prev) => ({ ...prev, is_featured: checked }))}
            />
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Bio</label>
          <Textarea
            value={formState.bio}
            onChange={(event) => setFormState((prev) => ({ ...prev, bio: event.target.value }))}
            className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            placeholder="Professional background and expertise..."
          />
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Specialty Categories</label>
            <MultiSelect
              options={categories.map((c) => ({ id: c.id, label: c.name }))}
              selected={formState.specialty_category_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, specialty_category_ids: values }))}
              emptyLabel="No categories available"
            />
          </div>
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Health Issues Specialization</label>
            <MultiSelect
              options={healthIssues.map((hi) => ({ id: hi.id, label: hi.name }))}
              selected={formState.health_issue_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, health_issue_ids: values }))}
              emptyLabel="No health issues available"
            />
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Location & Languages</h4>
          <div className="grid gap-4 md:grid-cols-3">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Country</label>
              <Input
                value={formState.country}
                onChange={(event) => setFormState((prev) => ({ ...prev, country: event.target.value }))}
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">City</label>
              <Input
                value={formState.city}
                onChange={(event) => setFormState((prev) => ({ ...prev, city: event.target.value }))}
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Languages</label>
              <Input
                placeholder="Comma-separated"
                value={languagesText}
                onChange={(event) => setLanguagesText(event.target.value)}
              />
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Consultation Settings</h4>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Consultation Modes</label>
              <div className="flex flex-wrap gap-2">
                {consultationModeOptions.map((mode) => (
                  <Button
                    key={mode}
                    type="button"
                    variant={formState.consultation_modes.includes(mode) ? "default" : "outline"}
                    size="sm"
                    onClick={() => toggleConsultationMode(mode)}
                  >
                    {mode.replace(/_/g, " ")}
                  </Button>
                ))}
              </div>
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Fee Note</label>
              <Input
                value={formState.consultation_fee_note}
                onChange={(event) => setFormState((prev) => ({ ...prev, consultation_fee_note: event.target.value }))}
                placeholder="e.g., $150/hour, Sliding scale available"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Booking URL</label>
              <Input
                value={formState.booking_url}
                onChange={(event) => setFormState((prev) => ({ ...prev, booking_url: event.target.value }))}
                placeholder="https://..."
              />
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">License Information</h4>
          <div className="grid gap-4 md:grid-cols-3">
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">License Number</label>
              <Input
                value={formState.license_number}
                onChange={(event) => setFormState((prev) => ({ ...prev, license_number: event.target.value }))}
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">License Region</label>
              <Input
                value={formState.license_region}
                onChange={(event) => setFormState((prev) => ({ ...prev, license_region: event.target.value }))}
                placeholder="e.g., California, USA"
              />
            </div>
            <div>
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Years of Experience</label>
              <Input
                type="number"
                min={0}
                value={formState.years_experience ?? ""}
                onChange={(event) => {
                  const val = event.target.value ? parseInt(event.target.value, 10) : null;
                  setFormState((prev) => ({ ...prev, years_experience: val }));
                }}
              />
            </div>
          </div>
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

      <AlertDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete doctor</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove {deleteTarget?.full_name ?? "this entry"}. This cannot be undone.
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

export default DoctorsPage;
