/** Åpne URL i systemnettleser — fungerer i Tauri desktop og vanlig nettleser. */

import { openUrl } from "@tauri-apps/plugin-opener";
import { isDesktopApp } from "./desktop";

export async function openExternalUrl(url: string): Promise<void> {
  if (!url) return;
  try {
    if (isDesktopApp()) {
      await openUrl(url);
      return;
    }
  } catch {
    /* fall through */
  }
  window.open(url, "_blank", "noopener,noreferrer");
}

export async function openExternalUrls(urls: string[], delayMs = 400): Promise<void> {
  for (let i = 0; i < urls.length; i++) {
    if (i > 0) await new Promise((r) => setTimeout(r, delayMs));
    await openExternalUrl(urls[i]);
  }
}
