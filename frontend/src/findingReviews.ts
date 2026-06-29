import type { SearchResult } from "./api";

export type FindingReview = "important" | "relevant" | "irrelevant" | "deleted";

const STORAGE_KEY = "nordic-osint-finding-reviews";

export function resultKey(investigationId: string, result: SearchResult): string {
  const url = result.url ?? "";
  return `${investigationId}::${result.source}::${result.title}::${url}::${result.result_type ?? "link"}`;
}

export function loadReviews(): Record<string, FindingReview> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return {};
    return JSON.parse(raw) as Record<string, FindingReview>;
  } catch {
    return {};
  }
}

export function saveReviews(reviews: Record<string, FindingReview>): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(reviews));
}

export function getReview(
  reviews: Record<string, FindingReview>,
  key: string
): FindingReview | undefined {
  return reviews[key];
}

export function setReview(
  reviews: Record<string, FindingReview>,
  key: string,
  status: FindingReview
): Record<string, FindingReview> {
  return { ...reviews, [key]: status };
}

export function clearReview(
  reviews: Record<string, FindingReview>,
  key: string
): Record<string, FindingReview> {
  const next = { ...reviews };
  delete next[key];
  return next;
}

export function isHiddenFromMainViews(status?: FindingReview): boolean {
  return status === "deleted" || status === "irrelevant";
}

export const REVIEW_LABELS: Record<FindingReview, string> = {
  important: "Viktig",
  relevant: "Relevant",
  irrelevant: "Ikke relevant",
  deleted: "Slett",
};
