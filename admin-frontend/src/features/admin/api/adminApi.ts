import { adminClient, csrfHeader } from "./adminClient";
import { getAdminAuthorizationHeader } from "./adminAuth";
import type {
  BlogPost,
  BlogPostPayload,
  Category,
  CategoryPayload,
  ConsultationRequest,
  ConsultationRequestPayload,
  ConsultationStatus,
  DeleteResult,
  DiseaseSymptomLink,
  Doctor,
  DoctorPayload,
  Food,
  FoodCategory,
  FoodCategoryPayload,
  FoodPayload,
  FollowupPolicyConfig,
  FollowupPolicyUpdatePayload,
  HealthIssue,
  HealthIssuePayload,
  HealthIssueSummary,
  Product,
  ProductPayload,
  RedFlag,
  RedFlagPayload,
  Remedy,
  RemedyPayload,
  Symptom,
  SymptomPayload,
  SymptomSummary,
  Video,
  VideoPayload,
} from "../types";

const resolveAdminUploadBase = () => {
  const explicit = import.meta.env.VITE_ADMIN_API_BASE_URL;
  const fallback = import.meta.env.VITE_API_BASE_URL;
  const base = (explicit ?? fallback ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
  return base.replace(/\/api\/v1$/, "");
};

export const adminApi = {
  // Health Issues
  listHealthIssues: () => adminClient.get<HealthIssue[]>("/admin/health-issues"),
  listHealthIssueSummaries: () => adminClient.get<HealthIssueSummary[]>("/admin/health-issues/summary"),
  getHealthIssue: (id: string) => adminClient.get<HealthIssue>(`/admin/health-issues/${id}`),
  createHealthIssue: (payload: HealthIssuePayload) => adminClient.post<HealthIssue>("/admin/health-issues", payload),
  updateHealthIssue: (id: string, payload: HealthIssuePayload) =>
    adminClient.put<HealthIssue>(`/admin/health-issues/${id}`, payload),
  deleteHealthIssue: (id: string) => adminClient.delete<DeleteResult>(`/admin/health-issues/${id}`),

  // Symptoms
  listSymptoms: () => adminClient.get<Symptom[]>("/admin/symptoms"),
  listSymptomSummaries: () => adminClient.get<SymptomSummary[]>("/admin/symptoms/summary"),
  getSymptom: (id: string) => adminClient.get<Symptom>(`/admin/symptoms/${id}`),
  createSymptom: (payload: SymptomPayload) => adminClient.post<Symptom>("/admin/symptoms", payload),
  updateSymptom: (id: string, payload: SymptomPayload) => adminClient.put<Symptom>(`/admin/symptoms/${id}`, payload),
  deleteSymptom: (id: string) => adminClient.delete<DeleteResult>(`/admin/symptoms/${id}`),

  // Reverse lookups for symptoms
  getSymptomLinkedProducts: (symptomId: string) =>
    adminClient.get<Product[]>(`/admin/symptoms/${symptomId}/linked-products`),
  getSymptomLinkedRemedies: (symptomId: string) =>
    adminClient.get<Remedy[]>(`/admin/symptoms/${symptomId}/linked-remedies`),
  getSymptomLinkedRedFlags: (symptomId: string) =>
    adminClient.get<RedFlag[]>(`/admin/symptoms/${symptomId}/linked-red-flags`),

  // Categories
  listCategories: () => adminClient.get<Category[]>("/admin/categories"),
  getCategory: (id: string) => adminClient.get<Category>(`/admin/categories/${id}`),
  createCategory: (payload: CategoryPayload) => adminClient.post<Category>("/admin/categories", payload),
  updateCategory: (id: string, payload: CategoryPayload) =>
    adminClient.put<Category>(`/admin/categories/${id}`, payload),
  deleteCategory: (id: string) => adminClient.delete<DeleteResult>(`/admin/categories/${id}`),

  // Red Flags
  listRedFlags: (symptomId?: string) =>
    adminClient.get<RedFlag[]>(
      `/admin/red-flags${symptomId ? `?symptom_id=${encodeURIComponent(symptomId)}` : ""}`,
    ),
  getRedFlag: (id: string) => adminClient.get<RedFlag>(`/admin/red-flags/${id}`),
  createRedFlag: (payload: RedFlagPayload) => adminClient.post<RedFlag>("/admin/red-flags", payload),
  updateRedFlag: (id: string, payload: RedFlagPayload) =>
    adminClient.put<RedFlag>(`/admin/red-flags/${id}`, payload),
  deleteRedFlag: (id: string) => adminClient.delete<DeleteResult>(`/admin/red-flags/${id}`),

  // Products
  listProducts: (params?: { categoryId?: string; symptomId?: string }) => {
    const queryParts: string[] = [];
    if (params?.categoryId) queryParts.push(`category_id=${encodeURIComponent(params.categoryId)}`);
    if (params?.symptomId) queryParts.push(`symptom_id=${encodeURIComponent(params.symptomId)}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<Product[]>(`/admin/products${queryString}`);
  },
  getProduct: (id: string) => adminClient.get<Product>(`/admin/products/${id}`),
  createProduct: (payload: ProductPayload) => adminClient.post<Product>("/admin/products", payload),
  updateProduct: (id: string, payload: ProductPayload) => adminClient.put<Product>(`/admin/products/${id}`, payload),
  deleteProduct: (id: string) => adminClient.delete<DeleteResult>(`/admin/products/${id}`),

  // Remedies
  listRemedies: (params?: { categoryId?: string; symptomId?: string }) => {
    const queryParts: string[] = [];
    if (params?.categoryId) queryParts.push(`category_id=${encodeURIComponent(params.categoryId)}`);
    if (params?.symptomId) queryParts.push(`symptom_id=${encodeURIComponent(params.symptomId)}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<Remedy[]>(`/admin/remedies${queryString}`);
  },
  getRemedy: (id: string) => adminClient.get<Remedy>(`/admin/remedies/${id}`),
  createRemedy: (payload: RemedyPayload) => adminClient.post<Remedy>("/admin/remedies", payload),
  updateRemedy: (id: string, payload: RemedyPayload) => adminClient.put<Remedy>(`/admin/remedies/${id}`, payload),
  deleteRemedy: (id: string) => adminClient.delete<DeleteResult>(`/admin/remedies/${id}`),

  // Links (only disease-symptoms link remains)
  listDiseaseSymptomLinks: () => adminClient.get<DiseaseSymptomLink[]>("/admin/links/disease-symptoms"),

  // Foods
  listFoods: (params?: { categoryId?: string }) => {
    const queryParts: string[] = [];
    if (params?.categoryId) queryParts.push(`category_id=${encodeURIComponent(params.categoryId)}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<Food[]>(`/admin/foods${queryString}`);
  },
  getFood: (id: string) => adminClient.get<Food>(`/admin/foods/${id}`),
  createFood: (payload: FoodPayload) => adminClient.post<Food>("/admin/foods", payload),
  updateFood: (id: string, payload: FoodPayload) => adminClient.put<Food>(`/admin/foods/${id}`, payload),
  deleteFood: (id: string) => adminClient.delete<DeleteResult>(`/admin/foods/${id}`),

  // Food Categories
  listFoodCategories: () => adminClient.get<FoodCategory[]>("/admin/food-categories"),
  getFoodCategory: (id: string) => adminClient.get<FoodCategory>(`/admin/food-categories/${id}`),
  createFoodCategory: (payload: FoodCategoryPayload) =>
    adminClient.post<FoodCategory>("/admin/food-categories", payload),
  updateFoodCategory: (id: string, payload: FoodCategoryPayload) =>
    adminClient.put<FoodCategory>(`/admin/food-categories/${id}`, payload),
  deleteFoodCategory: (id: string) => adminClient.delete<DeleteResult>(`/admin/food-categories/${id}`),

  // Food Image Upload
  uploadFoodImage: async (file: File, foodId?: string): Promise<{ url: string; filename: string }> => {
    const formData = new FormData();
    formData.append("file", file);
    if (foodId) {
      formData.append("food_id", foodId);
    }
    const response = await fetch(`${resolveAdminUploadBase()}/admin/uploads/food-image`, {
      method: "POST",
      credentials: "include",
      headers: { ...csrfHeader("POST"), ...(await getAdminAuthorizationHeader()) },
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.message || "Failed to upload image");
    }
    return response.json();
  },
  deleteFoodImage: (filename: string) => adminClient.delete<void>(`/admin/uploads/food-image/${filename}`),

  // ============================================
  // BLOG POSTS
  // ============================================
  listBlogPosts: (params?: { status?: string; categoryId?: string; q?: string }) => {
    const queryParts: string[] = [];
    if (params?.status) queryParts.push(`status=${encodeURIComponent(params.status)}`);
    if (params?.categoryId) queryParts.push(`category_id=${encodeURIComponent(params.categoryId)}`);
    if (params?.q) queryParts.push(`q=${encodeURIComponent(params.q)}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<BlogPost[]>(`/admin/blog-posts${queryString}`);
  },
  getBlogPost: (id: string) => adminClient.get<BlogPost>(`/admin/blog-posts/${id}`),
  createBlogPost: (payload: BlogPostPayload) => adminClient.post<BlogPost>("/admin/blog-posts", payload),
  updateBlogPost: (id: string, payload: BlogPostPayload) =>
    adminClient.put<BlogPost>(`/admin/blog-posts/${id}`, payload),
  deleteBlogPost: (id: string) => adminClient.delete<DeleteResult>(`/admin/blog-posts/${id}`),
  publishBlogPost: (id: string) => adminClient.post<BlogPost>(`/admin/blog-posts/${id}/publish`, {}),
  unpublishBlogPost: (id: string) => adminClient.post<BlogPost>(`/admin/blog-posts/${id}/unpublish`, {}),

  // Blog Cover Image Upload
  uploadBlogCoverImage: async (file: File, blogId?: string): Promise<{ url: string; filename: string }> => {
    const formData = new FormData();
    formData.append("file", file);
    if (blogId) {
      formData.append("blog_id", blogId);
    }
    const response = await fetch(
      `${resolveAdminUploadBase()}/admin/uploads/blog-cover`,
      {
        method: "POST",
        credentials: "include",
        headers: { ...csrfHeader("POST"), ...(await getAdminAuthorizationHeader()) },
        body: formData,
      },
    );
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.message || "Failed to upload image");
    }
    return response.json();
  },

  // ============================================
  // VIDEOS
  // ============================================
  listVideos: (params?: { status?: string; categoryId?: string; sourceType?: string; q?: string }) => {
    const queryParts: string[] = [];
    if (params?.status) queryParts.push(`status=${encodeURIComponent(params.status)}`);
    if (params?.categoryId) queryParts.push(`category_id=${encodeURIComponent(params.categoryId)}`);
    if (params?.sourceType) queryParts.push(`source_type=${encodeURIComponent(params.sourceType)}`);
    if (params?.q) queryParts.push(`q=${encodeURIComponent(params.q)}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<Video[]>(`/admin/videos${queryString}`);
  },
  getVideo: (id: string) => adminClient.get<Video>(`/admin/videos/${id}`),
  createVideo: (payload: VideoPayload) => adminClient.post<Video>("/admin/videos", payload),
  updateVideo: (id: string, payload: VideoPayload) => adminClient.put<Video>(`/admin/videos/${id}`, payload),
  deleteVideo: (id: string) => adminClient.delete<DeleteResult>(`/admin/videos/${id}`),
  publishVideo: (id: string) => adminClient.post<Video>(`/admin/videos/${id}/publish`, {}),
  unpublishVideo: (id: string) => adminClient.post<Video>(`/admin/videos/${id}/unpublish`, {}),

  // Video Thumbnail Upload
  uploadVideoThumbnail: async (file: File, videoId?: string): Promise<{ url: string; filename: string }> => {
    const formData = new FormData();
    formData.append("file", file);
    if (videoId) {
      formData.append("video_id", videoId);
    }
    const response = await fetch(
      `${resolveAdminUploadBase()}/admin/uploads/video-thumbnail`,
      {
        method: "POST",
        credentials: "include",
        headers: { ...csrfHeader("POST"), ...(await getAdminAuthorizationHeader()) },
        body: formData,
      },
    );
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.message || "Failed to upload thumbnail");
    }
    return response.json();
  },

  // ============================================
  // DOCTORS
  // ============================================
  listDoctors: (params?: { status?: string; isFeatured?: boolean; specialtyCategoryId?: string; q?: string }) => {
    const queryParts: string[] = [];
    if (params?.status) queryParts.push(`status=${encodeURIComponent(params.status)}`);
    if (params?.isFeatured !== undefined) queryParts.push(`is_featured=${params.isFeatured}`);
    if (params?.specialtyCategoryId)
      queryParts.push(`specialty_category_id=${encodeURIComponent(params.specialtyCategoryId)}`);
    if (params?.q) queryParts.push(`q=${encodeURIComponent(params.q)}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<Doctor[]>(`/admin/doctors${queryString}`);
  },
  getDoctor: (id: string) => adminClient.get<Doctor>(`/admin/doctors/${id}`),
  createDoctor: (payload: DoctorPayload) => adminClient.post<Doctor>("/admin/doctors", payload),
  updateDoctor: (id: string, payload: DoctorPayload) => adminClient.put<Doctor>(`/admin/doctors/${id}`, payload),
  deleteDoctor: (id: string) => adminClient.delete<DeleteResult>(`/admin/doctors/${id}`),
  activateDoctor: (id: string) => adminClient.post<Doctor>(`/admin/doctors/${id}/activate`, {}),
  deactivateDoctor: (id: string) => adminClient.post<Doctor>(`/admin/doctors/${id}/deactivate`, {}),
  toggleDoctorFeatured: (id: string) => adminClient.post<Doctor>(`/admin/doctors/${id}/toggle-featured`, {}),

  // Doctor Photo Upload
  uploadDoctorPhoto: async (file: File, doctorId?: string): Promise<{ url: string; filename: string }> => {
    const formData = new FormData();
    formData.append("file", file);
    if (doctorId) {
      formData.append("doctor_id", doctorId);
    }
    const response = await fetch(
      `${resolveAdminUploadBase()}/admin/uploads/doctor-photo`,
      {
        method: "POST",
        credentials: "include",
        headers: { ...csrfHeader("POST"), ...(await getAdminAuthorizationHeader()) },
        body: formData,
      },
    );
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.message || "Failed to upload photo");
    }
    return response.json();
  },

  // ============================================
  // CONSULTATION REQUESTS
  // ============================================
  listConsultations: (params?: {
    status?: string;
    doctorId?: string;
    categoryId?: string;
    healthIssueId?: string;
    q?: string;
    fromDate?: string;
    toDate?: string;
    maskPii?: boolean;
  }) => {
    const queryParts: string[] = [];
    if (params?.status) queryParts.push(`status=${encodeURIComponent(params.status)}`);
    if (params?.doctorId) queryParts.push(`doctor_id=${encodeURIComponent(params.doctorId)}`);
    if (params?.categoryId) queryParts.push(`category_id=${encodeURIComponent(params.categoryId)}`);
    if (params?.healthIssueId) queryParts.push(`health_issue_id=${encodeURIComponent(params.healthIssueId)}`);
    if (params?.q) queryParts.push(`q=${encodeURIComponent(params.q)}`);
    if (params?.fromDate) queryParts.push(`from_date=${encodeURIComponent(params.fromDate)}`);
    if (params?.toDate) queryParts.push(`to_date=${encodeURIComponent(params.toDate)}`);
    if (params?.maskPii !== undefined) queryParts.push(`mask_pii=${params.maskPii}`);
    const queryString = queryParts.length > 0 ? `?${queryParts.join("&")}` : "";
    return adminClient.get<ConsultationRequest[]>(`/admin/consultations${queryString}`);
  },
  getConsultation: (id: string) => adminClient.get<ConsultationRequest>(`/admin/consultations/${id}`),
  getConsultationByPublicId: (publicId: string) =>
    adminClient.get<ConsultationRequest>(`/admin/consultations/by-public-id/${publicId}`),
  createConsultation: (payload: ConsultationRequestPayload) =>
    adminClient.post<ConsultationRequest>("/admin/consultations", payload),
  updateConsultation: (id: string, payload: ConsultationRequestPayload) =>
    adminClient.put<ConsultationRequest>(`/admin/consultations/${id}`, payload),
  deleteConsultation: (id: string) => adminClient.delete<DeleteResult>(`/admin/consultations/${id}`),
  setConsultationStatus: (id: string, status: ConsultationStatus) =>
    adminClient.post<ConsultationRequest>(`/admin/consultations/${id}/set-status`, { new_status: status }),
  updateConsultationNotes: (id: string, internalNotes: string) =>
    adminClient.patch<ConsultationRequest>(`/admin/consultations/${id}/internal-notes`, {
      internal_notes: internalNotes,
    }),

  // ============================================
  // RUNTIME CONFIG
  // ============================================
  getFollowupPolicy: () =>
    adminClient.get<FollowupPolicyConfig>("/admin/runtime-config/followup-policy"),
  updateFollowupPolicy: (payload: FollowupPolicyUpdatePayload) =>
    adminClient.put<FollowupPolicyConfig>("/admin/runtime-config/followup-policy", payload),
};
