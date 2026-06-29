export type SearchCategory =
  | "marketplace"
  | "social_media"
  | "directory"
  | "web_search"
  | "data_breach"
  | "phone"
  | "email"
  | "account_probe"
  | "username_probe"
  | "registry"
  | "legal"
  | "image"
  | "video"
  | "contact_discovery";

export type ResultType =
  | "finding"
  | "link"
  | "probe_summary"
  | "metadata"
  | "error";

export interface SearchResult {
  source: string;
  category: SearchCategory;
  title: string;
  description: string;
  result_type?: ResultType;
  url?: string;
  query_used?: string;
  data?: Record<string, unknown>;
  confidence: string;
  snippet?: string;
}

export interface InvestigationResponse {
  investigation_id: string;
  timestamp: string;
  subject: {
    full_name: string;
    email?: string;
    emails?: string[];
    phone?: string;
    phones?: string[];
    notes?: string;
  };
  results: SearchResult[];
  findings: SearchResult[];
  summary: {
    total_results: number;
    findings_count: number;
    by_category: Record<string, number>;
    by_result_type: Record<string, number>;
    modules_run: number;
    has_api_results: boolean;
  };
  consent_logged: boolean;
  log_file?: string;
}

export interface SessionCookies {
  linkedin?: string;
  facebook?: string;
  instagram?: string;
}

export interface MaigretOptions {
  enabled?: boolean;
  deep_search?: boolean;
  all_sites?: boolean;
  nordic_focus?: boolean;
  profile_parsing?: boolean;
  max_candidates?: number;
}

export interface InvestigationRequest {
  full_name: string;
  email?: string;
  emails?: string[];
  phone?: string;
  phones?: string[];
  consent_confirmed: boolean;
  notes?: string;
  sessions?: SessionCookies;
  maigret?: MaigretOptions;
}

import { getApiBase } from "./desktop";

export async function runInvestigation(
  data: InvestigationRequest,
  files?: File[]
): Promise<InvestigationResponse> {
  const base = getApiBase();
  let res: Response;

  if (files && files.length > 0) {
    const form = new FormData();
    form.append("full_name", data.full_name);
    form.append("consent_confirmed", String(data.consent_confirmed));
    const emails = data.emails?.filter(Boolean) ?? (data.email ? [data.email] : []);
    const phones = data.phones?.filter(Boolean) ?? (data.phone ? [data.phone] : []);
    if (emails[0]) form.append("email", emails[0]);
    if (emails.length) form.append("emails_json", JSON.stringify(emails));
    if (phones[0]) form.append("phone", phones[0]);
    if (phones.length) form.append("phones_json", JSON.stringify(phones));
    if (data.notes) form.append("notes", data.notes);
    if (data.sessions) form.append("sessions_json", JSON.stringify(data.sessions));
    if (data.maigret) form.append("maigret_json", JSON.stringify(data.maigret));
    for (const file of files) {
      form.append("files", file);
    }
    res = await fetch(`${base}/api/investigate/upload`, { method: "POST", body: form });
  } else {
    res = await fetch(`${base}/api/investigate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Feil: ${res.status}`);
  }
  const raw = await res.json();
  return normalizeInvestigationResponse(raw);
}

/** Sikrer at eldre backend-responser uten `findings` ikke krasjer UI. */
export function normalizeInvestigationResponse(
  data: Partial<InvestigationResponse> & { results?: SearchResult[] }
): InvestigationResponse {
  const results = data.results ?? [];
  const findings =
    data.findings ??
    results.filter((r) => r.result_type === "finding");

  const byCategory = data.summary?.by_category ?? {};
  if (Object.keys(byCategory).length === 0) {
    for (const r of results) {
      byCategory[r.category] = (byCategory[r.category] ?? 0) + 1;
    }
  }

  const byResultType = data.summary?.by_result_type ?? {};
  if (Object.keys(byResultType).length === 0) {
    for (const r of results) {
      const t = r.result_type ?? "link";
      byResultType[t] = (byResultType[t] ?? 0) + 1;
    }
  }

  return {
    investigation_id: data.investigation_id ?? "",
    timestamp: data.timestamp ?? new Date().toISOString(),
    subject: data.subject ?? { full_name: "" },
    results,
    findings,
    summary: {
      total_results: data.summary?.total_results ?? results.length,
      findings_count: data.summary?.findings_count ?? findings.length,
      by_category: byCategory,
      by_result_type: byResultType,
      modules_run: data.summary?.modules_run ?? 0,
      has_api_results: data.summary?.has_api_results ?? findings.length > 0,
    },
    consent_logged: data.consent_logged ?? true,
    log_file: data.log_file,
  };
}

export async function getSessions(): Promise<Record<string, boolean>> {
  const res = await fetch(`${getApiBase()}/api/sessions`);
  return res.json();
}

export async function saveSessions(sessions: SessionCookies): Promise<void> {
  await fetch(`${getApiBase()}/api/sessions`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(sessions),
  });
}
