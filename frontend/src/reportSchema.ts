import type { FindingReview } from "./findingReviews";
import type { InvestigationResponse, SearchResult } from "./api";

export const REPORT_SCHEMA_VERSION = 1;

export interface ExportedReport {
  schema_version: number;
  investigation_id: string;
  timestamp: string;
  subject: InvestigationResponse["subject"] & {
    emails?: string[];
    phones?: string[];
  };
  findings: Array<SearchResult & { review?: FindingReview }>;
  important_findings: Array<SearchResult & { review?: FindingReview }>;
  results: SearchResult[];
  contact_results: SearchResult[];
  link_results: SearchResult[];
  reviews: Record<string, FindingReview>;
  summary: InvestigationResponse["summary"];
  log_file?: string;
}

export function buildExportedReport(input: {
  response: InvestigationResponse;
  reviews: Record<string, FindingReview>;
  resultKey: (result: SearchResult) => string;
  findings: SearchResult[];
  contactResults: SearchResult[];
  linkResults: SearchResult[];
}): ExportedReport {
  const { response, reviews, resultKey, findings, contactResults, linkResults } = input;
  const invId = response.investigation_id;

  const withReview = (items: SearchResult[]) =>
    items.map((item) => ({
      ...item,
      review: reviews[resultKey(item)],
    }));

  const reviewedFindings = withReview(findings);
  const importantFindings = reviewedFindings.filter((f) => f.review === "important");

  return {
    schema_version: REPORT_SCHEMA_VERSION,
    investigation_id: invId,
    timestamp: response.timestamp,
    subject: response.subject,
    findings: reviewedFindings,
    important_findings: importantFindings,
    results: response.results,
    contact_results: contactResults,
    link_results: linkResults,
    reviews: Object.fromEntries(
      Object.entries(reviews).filter(([key]) => key.startsWith(`${invId}::`))
    ),
    summary: response.summary,
    log_file: response.log_file,
  };
}
