import { httpClient } from "@/api/httpClient";

export type BlogSummary = {
  id: string;
  slug: string;
  title: string;
  excerpt?: string | null;
  cover_image_url?: string | null;
  reading_time_minutes?: number | null;
  updated_at?: string | null;
  category_id?: string | null;
  category_name?: string | null;
};

export type BlogDetail = BlogSummary & {
  content_html?: string | null;
  content_text?: string | null;
};

export const blogApi = {
  list: (query?: string, limit = 50) =>
    httpClient.get<BlogSummary[]>("/blogs", { query: { q: query || undefined, limit } }),
  get: (idOrSlug: string) => httpClient.get<BlogDetail>(`/blogs/${idOrSlug}`),
};
