import { normalizeInvestigationResponse, type InvestigationResponse } from "./api";
import type { FindingReview } from "./findingReviews";
import { buildExportedReport, type ExportedReport, REPORT_SCHEMA_VERSION } from "./reportSchema";
import { isDesktopApp } from "./desktop";

export async function saveReportFile(
  report: ExportedReport,
  filename: string
): Promise<void> {
  const json = JSON.stringify(report, null, 2);

  if (isDesktopApp()) {
    try {
      const { save } = await import("@tauri-apps/plugin-dialog");
      const { writeTextFile } = await import("@tauri-apps/plugin-fs");
      const path = await save({
        defaultPath: filename,
        filters: [{ name: "JSON", extensions: ["json"] }],
      });
      if (path) {
        await writeTextFile(path, json);
        return;
      }
      return;
    } catch {
      /* fall through to browser download */
    }
  }

  const blob = new Blob([json], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export interface ImportedReport {
  response: InvestigationResponse;
  reviews: Record<string, FindingReview>;
  form?: {
    full_name: string;
    emails: string[];
    phones: string[];
    notes?: string;
  };
}

export function parseImportedReport(raw: unknown): ImportedReport {
  const data = raw as Partial<ExportedReport> & {
    results?: InvestigationResponse["results"];
    subject?: InvestigationResponse["subject"] & { emails?: string[]; phones?: string[] };
  };

  if (!data.investigation_id || !data.timestamp) {
    throw new Error("Ugyldig rapportfil — mangler investigation_id eller timestamp");
  }

  const response = normalizeInvestigationResponse({
    investigation_id: data.investigation_id,
    timestamp: data.timestamp,
    subject: data.subject ?? { full_name: "" },
    results: data.results ?? [],
    findings: data.findings,
    summary: data.summary,
    log_file: data.log_file,
    consent_logged: true,
  });

  const reviews: Record<string, FindingReview> = {};
  if (data.reviews && typeof data.reviews === "object") {
    for (const [key, value] of Object.entries(data.reviews)) {
      if (value) reviews[key] = value;
    }
  }

  const subject = data.subject ?? { full_name: "" };
  const emails = subject.emails?.length
    ? subject.emails
    : subject.email
      ? [subject.email]
      : [];
  const phones = subject.phones?.length
    ? subject.phones
    : subject.phone
      ? [subject.phone]
      : [];

  return {
    response,
    reviews,
    form: subject.full_name
      ? {
          full_name: subject.full_name,
          emails,
          phones,
          notes: subject.notes,
        }
      : undefined,
  };
}

export async function pickAndImportReport(): Promise<ImportedReport> {
  if (isDesktopApp()) {
    try {
      const { open } = await import("@tauri-apps/plugin-dialog");
      const { readTextFile } = await import("@tauri-apps/plugin-fs");
      const path = await open({
        multiple: false,
        filters: [{ name: "JSON", extensions: ["json"] }],
      });
      if (!path || Array.isArray(path)) {
        throw new Error("Import avbrutt");
      }
      const text = await readTextFile(path);
      return parseImportedReport(JSON.parse(text));
    } catch (err) {
      if (err instanceof Error && err.message === "Import avbrutt") throw err;
      /* fall through */
    }
  }

  return new Promise((resolve, reject) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "application/json,.json";
    input.onchange = async () => {
      const file = input.files?.[0];
      if (!file) {
        reject(new Error("Import avbrutt"));
        return;
      }
      try {
        const text = await file.text();
        resolve(parseImportedReport(JSON.parse(text)));
      } catch (err) {
        reject(err instanceof Error ? err : new Error("Kunne ikke lese rapportfil"));
      }
    };
    input.click();
  });
}

export function reportFilename(investigationId: string): string {
  return `osint-rapport-${investigationId.slice(0, 8)}-v${REPORT_SCHEMA_VERSION}.json`;
}

export { buildExportedReport };
