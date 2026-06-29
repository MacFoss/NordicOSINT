import { isTauri } from "@tauri-apps/api/core";

const API_PORT = 8000;

export function isDesktopApp(): boolean {
  return isTauri();
}

export function getApiBase(): string {
  return isDesktopApp() ? `http://127.0.0.1:${API_PORT}` : "";
}

/** Vent til backend-sidecar svarer (kun desktop). */
export async function waitForBackend(maxAttempts = 80): Promise<boolean> {
  if (!isDesktopApp()) return true;

  for (let i = 0; i < maxAttempts; i++) {
    try {
      const res = await fetch(`${getApiBase()}/health`, { cache: "no-store" });
      if (res.ok) return true;
    } catch {
      /* backend starter */
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  return false;
}
