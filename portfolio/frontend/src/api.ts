export interface Profile {
  name: string;
  headline: string;
  availability: string;
  bio: string;
  location: string;
  email: string;
  avatar_url: string;
  github_url: string;
  linkedin_url: string;
  website_url: string;
  cv: string;
}

export interface Project {
  slug: string;
  title: string;
  summary: string;
  source: "manual" | "github";
  status: "completed" | "in_progress" | "planned";
  period: string;
  role: string;
  repo_url: string;
  homepage_url: string;
  language: string;
  topics: string[];
  stars: number;
  forks: number;
  is_featured: boolean;
  is_archived: boolean;
  image_url: string;
  repo_created_at: string | null;
  repo_pushed_at: string | null;
  created_at: string;
}

export interface ProjectDetail extends Project {
  description: string;
  repo_full_name: string;
}

export interface Experience {
  id: number;
  role: string;
  organization: string;
  location: string;
  start_date: string;
  end_date: string | null;
  description: string;
}

export interface Education {
  id: number;
  institution: string;
  qualification: string;
  start_date: string | null;
  end_date: string | null;
  description: string;
}

export interface Skill {
  id: number;
  name: string;
  category: string;
  level: number;
}

export interface Stats {
  projects: number;
  stars: number;
  languages: { name: string; count: number }[];
}

export class ApiError extends Error {
  constructor(public status: number, message: string, public body?: unknown) {
    super(message);
  }
}

const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "") + "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    ...init,
  });
  const body = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, `Request failed (${res.status})`, body);
  return body as T;
}

export const api = {
  profile: () => request<Profile>("/profile/"),
  stats: () => request<Stats>("/stats/"),
  projects: (params: Record<string, string> = {}) =>
    request<Project[]>(`/projects/?${new URLSearchParams(params)}`),
  project: (slug: string) => request<ProjectDetail>(`/projects/${encodeURIComponent(slug)}/`),
  experience: () => request<Experience[]>("/experience/"),
  education: () => request<Education[]>("/education/"),
  skills: () => request<Skill[]>("/skills/"),
  contact: (data: { name: string; email: string; message: string; website: string }) =>
    request<unknown>("/contact/", { method: "POST", body: JSON.stringify(data) }),
};
