import { useEffect, useState } from "react";
import {
  getSessions,
  runInvestigation,
  saveSessions,
  type InvestigationResponse,
  type MaigretOptions,
  type SearchCategory,
  type SearchResult,
  type SessionCookies,
} from "./api";
import "./App.css";
import { BinaryRainOverlay } from "./components/BinaryRainOverlay";
import { compactContactValues, MultiValueInput } from "./components/MultiValueInput";
import { isDesktopApp, waitForBackend } from "./desktop";
import {
  clearReview,
  getReview,
  isHiddenFromMainViews,
  loadReviews,
  type FindingReview,
  resultKey,
  REVIEW_LABELS,
  saveReviews,
  setReview,
} from "./findingReviews";
import { openExternalUrl, openExternalUrls } from "./openUrl";
import {
  buildExportedReport,
  pickAndImportReport,
  reportFilename,
  saveReportFile,
} from "./reportIO";

const CATEGORY_LABELS: Record<SearchCategory, string> = {
  account_probe: "E-postkontosjekk",
  username_probe: "Maigret (brukernavn)",
  registry: "Register (Proff/Brreg)",
  legal: "Lovdata",
  marketplace: "Markedsplasser",
  social_media: "Sosiale medier",
  directory: "Kataloger",
  web_search: "Nettsøk",
  data_breach: "Datalekkasjer",
  phone: "Telefon",
  email: "E-post",
  image: "Bilder",
  video: "Video",
  contact_discovery: "Kontaktinfo",
};

type ViewTab = "findings" | "important" | "contact" | "report" | "all" | "links";

function openSearch(url: string) {
  void openExternalUrl(url);
}

function openSearches(urls: string[]) {
  void openExternalUrls(urls);
}

function ConfidenceBadge({ level }: { level: string }) {
  return <span className={`badge badge-${level}`}>{level}</span>;
}

function ResultCard({
  result,
  compact,
  showRunButton,
  style,
  investigationId,
  review,
  onSetReview,
  muted,
}: {
  result: SearchResult;
  compact?: boolean;
  showRunButton?: boolean;
  style?: React.CSSProperties;
  investigationId?: string;
  review?: FindingReview;
  onSetReview?: (status: FindingReview | undefined) => void;
  muted?: boolean;
}) {
  const isFinding = result.result_type === "finding";
  const isLink = (result.result_type ?? "link") === "link" && result.url;
  const reviewOptions: FindingReview[] = ["important", "relevant", "irrelevant", "deleted"];

  return (
    <article
      className={`result-card${isFinding ? " found-account" : ""}${isLink ? " link-card" : ""}${muted ? " result-muted" : ""}${review === "important" ? " result-important" : ""}`}
      style={style}
    >
      <div className="result-header">
        <span className="result-source">{result.source}</span>
        <div className="result-badges">
          <span className="badge badge-type">{CATEGORY_LABELS[result.category]}</span>
          {review && (
            <span className={`badge badge-review badge-review-${review}`}>
              {REVIEW_LABELS[review]}
            </span>
          )}
          <ConfidenceBadge level={result.confidence} />
        </div>
      </div>
      <h4>{result.title}</h4>
      <p>{result.description}</p>
      {result.snippet && (
        <blockquote className="result-snippet">{result.snippet}</blockquote>
      )}
      {!compact && result.data && Object.keys(result.data).length > 0 && (
        <pre className="result-data">{JSON.stringify(result.data, null, 2)}</pre>
      )}
      {investigationId && onSetReview && result.result_type !== "metadata" && (
        <div className="review-toolbar" role="group" aria-label="Vurder funn">
          {reviewOptions.map((status) => (
            <button
              key={status}
              type="button"
              className={`review-btn review-${status}${review === status ? " active" : ""}`}
              onClick={() => onSetReview(review === status ? undefined : status)}
              title={REVIEW_LABELS[status]}
            >
              {REVIEW_LABELS[status]}
            </button>
          ))}
        </div>
      )}
      {showRunButton && result.url && (
        <button
          type="button"
          className="btn-run-search"
          onClick={() => openSearch(result.url!)}
        >
          <span className="btn-run-icon">↗</span>
          Kjør søk
        </button>
      )}
      {!showRunButton && result.url && (
        <div className="result-url">
          <code>{result.url}</code>
        </div>
      )}
    </article>
  );
}

export default function App() {
  const [fullName, setFullName] = useState("");
  const [emails, setEmails] = useState<string[]>([""]);
  const [phones, setPhones] = useState<string[]>([""]);
  const [notes, setNotes] = useState("");
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [importMessage, setImportMessage] = useState<string | null>(null);
  const [response, setResponse] = useState<InvestigationResponse | null>(null);
  const [viewTab, setViewTab] = useState<ViewTab>("findings");
  const [reviews, setReviews] = useState<Record<string, FindingReview>>(() => loadReviews());
  const [showSessions, setShowSessions] = useState(false);
  const [sessionCookies, setSessionCookies] = useState<SessionCookies>({});
  const [sessionStatus, setSessionStatus] = useState<Record<string, boolean>>({});
  const [mediaFiles, setMediaFiles] = useState<File[]>([]);
  const [showMaigret, setShowMaigret] = useState(true);
  const [maigretOpts, setMaigretOpts] = useState<MaigretOptions>({
    enabled: true,
    deep_search: false,
    all_sites: false,
    nordic_focus: false,
    profile_parsing: true,
    max_candidates: 5,
  });
  const [backendReady, setBackendReady] = useState(!isDesktopApp());
  const [backendError, setBackendError] = useState(false);

  useEffect(() => {
    if (!isDesktopApp()) return;
    waitForBackend().then((ok) => {
      setBackendReady(ok);
      setBackendError(!ok);
    });
  }, []);

  useEffect(() => {
    if (!backendReady) return;
    getSessions().then(setSessionStatus).catch(() => {});
  }, [backendReady]);

  async function handleSaveSessions() {
    await saveSessions(sessionCookies);
    const status = await getSessions();
    setSessionStatus(status);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    setResponse(null);

    try {
      const hasSessions = Object.values(sessionCookies).some(Boolean);
      const cleanEmails = compactContactValues(emails);
      const cleanPhones = compactContactValues(phones);
      const data = await runInvestigation(
        {
          full_name: fullName,
          email: cleanEmails[0],
          emails: cleanEmails,
          phone: cleanPhones[0],
          phones: cleanPhones,
          notes: notes || undefined,
          consent_confirmed: consent,
          sessions: hasSessions ? sessionCookies : undefined,
          maigret: maigretOpts,
        },
        mediaFiles.length > 0 ? mediaFiles : undefined
      );
      setResponse(data);
      setViewTab("findings");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ukjent feil");
    } finally {
      setLoading(false);
    }
  }

  function handleSetReview(key: string, status: FindingReview | undefined) {
    setReviews((prev) => {
      const next = status ? setReview(prev, key, status) : clearReview(prev, key);
      saveReviews(next);
      return next;
    });
  }

  async function handleExportReport() {
    if (!response) return;
    try {
      const report = buildExportedReport({
        response,
        reviews,
        resultKey: (r) => resultKey(response.investigation_id, r),
        findings: response.findings ?? [],
        contactResults: (response.results ?? []).filter(
          (r) =>
            (r.result_type ?? "link") !== "metadata" &&
            (r.category === "contact_discovery" ||
              r.category === "phone" ||
              r.category === "email")
        ),
        linkResults: (response.results ?? []).filter(
          (r) =>
            (r.result_type ?? "link") === "link" &&
            r.category !== "contact_discovery" &&
            r.category !== "phone" &&
            r.category !== "email" &&
            !!r.url
        ),
      });
      await saveReportFile(report, reportFilename(response.investigation_id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Eksport feilet");
    }
  }

  async function handleImportReport() {
    setError(null);
    setImportMessage(null);
    try {
      const imported = await pickAndImportReport();
      setResponse(imported.response);
      if (imported.form) {
        setFullName(imported.form.full_name);
        setEmails(imported.form.emails.length ? imported.form.emails : [""]);
        setPhones(imported.form.phones.length ? imported.form.phones : [""]);
        setNotes(imported.form.notes ?? "");
      }
      if (Object.keys(imported.reviews).length) {
        setReviews(imported.reviews);
        saveReviews(imported.reviews);
      }
      setViewTab("findings");
      setImportMessage(
        `Rapport importert (${imported.response.investigation_id.slice(0, 8)}…)`
      );
    } catch (err) {
      if (err instanceof Error && err.message === "Import avbrutt") return;
      setError(err instanceof Error ? err.message : "Import feilet");
    }
  }

  const invId = response?.investigation_id ?? "";

  const allResults = response?.results ?? [];
  const linkResults = allResults.filter(
    (r) =>
      (r.result_type ?? "link") === "link" &&
      r.category !== "contact_discovery" &&
      r.category !== "phone" &&
      r.category !== "email" &&
      r.url
  );
  const contactResults = allResults.filter(
    (r) =>
      (r.result_type ?? "link") !== "metadata" &&
      (r.category === "contact_discovery" ||
        r.category === "phone" ||
        r.category === "email")
  );
  const findings = response?.findings ?? [];

  function filterByReview(items: SearchResult[], tab: ViewTab): SearchResult[] {
    return items.filter((r) => {
      const status = getReview(reviews, resultKey(invId, r));
      if (status === "deleted") return false;
      if (tab === "important") return status === "important";
      if (tab === "findings" || tab === "links" || tab === "contact") {
        return !isHiddenFromMainViews(status);
      }
      return true;
    });
  }

  const filteredFindings = filterByReview(findings, viewTab === "important" ? "important" : viewTab === "findings" ? "findings" : "all");
  const filteredLinks = filterByReview(linkResults, viewTab);
  const filteredContact = filterByReview(contactResults, viewTab);
  const filteredAll = filterByReview(allResults, "all");

  const importantCount = [...findings, ...linkResults, ...contactResults].filter(
    (r) => getReview(reviews, resultKey(invId, r)) === "important"
  ).length;

  const findingsCount = filterByReview(findings, "findings").length;
  const totalResults = filterByReview(allResults, "all").length;

  const displayResults =
    viewTab === "findings"
      ? filteredFindings
      : viewTab === "important"
        ? [...findings, ...linkResults, ...contactResults].filter(
            (r) => getReview(reviews, resultKey(invId, r)) === "important"
          )
        : viewTab === "contact"
          ? filteredContact
          : viewTab === "links"
            ? filteredLinks
            : viewTab === "all"
              ? filteredAll
              : filteredFindings;

  const grouped = displayResults.reduce(
    (acc, r) => {
      const groupKey =
        viewTab === "contact" && r.data?.group
          ? String(r.data.group)
          : r.category;
      if (!acc[groupKey]) acc[groupKey] = [];
      acc[groupKey].push(r);
      return acc;
    },
    {} as Record<string, SearchResult[]>
  );

  const reportFindings = filterByReview(findings, "findings");
  const reportImportant = findings.filter(
    (f) => getReview(reviews, resultKey(invId, f)) === "important"
  );

  return (
    <div className="app">
      <BinaryRainOverlay active={loading} />

      {!backendReady ? (
        <div className="desktop-splash">
          <div className="desktop-splash-card animate-in">
            <div className="brand-icon">◈</div>
            <h1>Nordic OSINT</h1>
            <p>
              {backendError
                ? "Kunne ikke starte API. Sjekk at Python-backend er installert."
                : "Starter søkemotor…"}
            </p>
            {!backendError && <span className="spinner spinner-dark" />}
          </div>
        </div>
      ) : (
        <>
      <header className="header animate-in">
        <div className="header-inner">
          <div className="brand">
            <div className="brand-icon">◈</div>
            <div>
              <h1>Nordic OSINT</h1>
              <p className="subtitle">
                Automatisert bakgrunnssjekk med bekreftede funn og ett-klikks manuelle søk
              </p>
            </div>
          </div>
          <div className="legal-notice">
            Kun for kandidater med skriftlig samtykke
          </div>
        </div>
      </header>

      <main className="main">
        <section className="form-section glass-card animate-in" style={{ animationDelay: "0.05s" }}>
          <div className="section-header-row">
            <h2>Ny undersøkelse</h2>
            <div className="import-toolbar">
              <button type="button" className="btn-secondary" onClick={() => void handleImportReport()}>
                Importer rapport
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setShowSessions(!showSessions)}
              >
                Sesjoner {sessionStatus.linkedin ? "✓" : ""}
              </button>
            </div>
          </div>

          {importMessage && <div className="success-banner animate-in">{importMessage}</div>}

          {showSessions && (
            <div className="sessions-panel animate-expand">
              <p className="sessions-help">
                Lim inn nettleser-cookies (DevTools → Network → Cookie) for innloggede søk.
              </p>
              <label>
                LinkedIn cookies
                <textarea
                  value={sessionCookies.linkedin ?? ""}
                  onChange={(e) =>
                    setSessionCookies({ ...sessionCookies, linkedin: e.target.value })
                  }
                  placeholder="li_at=...; JSESSIONID=..."
                  rows={2}
                />
              </label>
              <label>
                Facebook cookies
                <textarea
                  value={sessionCookies.facebook ?? ""}
                  onChange={(e) =>
                    setSessionCookies({ ...sessionCookies, facebook: e.target.value })
                  }
                  rows={2}
                />
              </label>
              <button type="button" className="btn-secondary" onClick={handleSaveSessions}>
                Lagre sesjoner
              </button>
            </div>
          )}

          <form onSubmit={handleSubmit} className="investigation-form">
            <div className="form-grid">
              <label className="input-wrap">
                Fullt navn *
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Ola Nordmann"
                  required
                />
              </label>
              <MultiValueInput
                label="E-postadresser"
                values={emails}
                onChange={setEmails}
                inputType="email"
                placeholder="ola@eksempel.no"
                addLabel="Legg til e-post"
              />
              <MultiValueInput
                label="Telefonnummer"
                values={phones}
                onChange={setPhones}
                inputType="tel"
                placeholder="+47 900 00 000"
                addLabel="Legg til telefon"
              />
            </div>

            <label className="input-wrap file-wrap">
              Bilder og video (valgfritt)
              <input
                type="file"
                accept="image/*,video/*,.jpg,.jpeg,.png,.webp,.heic,.mp4,.mov,.webm,.mkv"
                multiple
                onChange={(e) => setMediaFiles(Array.from(e.target.files ?? []))}
              />
              {mediaFiles.length > 0 && (
                <span className="file-hint">
                  {mediaFiles.length} fil(er): {mediaFiles.map((f) => f.name).join(", ")}
                </span>
              )}
            </label>

            <label className="input-wrap">
              Notater (valgfritt)
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={2}
              />
            </label>

            <div className="maigret-panel">
              <button
                type="button"
                className="maigret-panel-toggle"
                onClick={() => setShowMaigret(!showMaigret)}
              >
                <span>Maigret — brukernavn-søk</span>
                <span className="maigret-panel-hint">
                  {maigretOpts.all_sites
                    ? "Full skanning"
                    : maigretOpts.deep_search
                      ? "Dyp søk (500)"
                      : "Standard (200)"}
                  {maigretOpts.nordic_focus ? " · Nordisk" : ""}
                </span>
              </button>

              {showMaigret && (
                <div className="maigret-options animate-expand">
                  <p className="maigret-help">
                    Maigret sjekker brukernavnvarianter mot hundrevis av nettsteder og
                    kan trekke ut profilinformasjon automatisk.
                  </p>

                  <label className="toggle-label">
                    <input
                      type="checkbox"
                      checked={maigretOpts.enabled ?? true}
                      onChange={(e) =>
                        setMaigretOpts({ ...maigretOpts, enabled: e.target.checked })
                      }
                    />
                    Aktiver Maigret-søk
                  </label>

                  <div className="maigret-preset-grid">
                    <label className={`preset-card${!maigretOpts.deep_search && !maigretOpts.all_sites ? " active" : ""}`}>
                      <input
                        type="radio"
                        name="maigret-scope"
                        checked={!maigretOpts.deep_search && !maigretOpts.all_sites}
                        onChange={() =>
                          setMaigretOpts({
                            ...maigretOpts,
                            deep_search: false,
                            all_sites: false,
                          })
                        }
                      />
                      <strong>Standard</strong>
                      <span>~200 nettsteder · raskere</span>
                    </label>

                    <label className={`preset-card${maigretOpts.deep_search && !maigretOpts.all_sites ? " active" : ""}`}>
                      <input
                        type="radio"
                        name="maigret-scope"
                        checked={!!maigretOpts.deep_search && !maigretOpts.all_sites}
                        onChange={() =>
                          setMaigretOpts({
                            ...maigretOpts,
                            deep_search: true,
                            all_sites: false,
                          })
                        }
                      />
                      <strong>Dyp søk</strong>
                      <span>500 nettsteder · grundigere</span>
                    </label>

                    <label className={`preset-card danger${maigretOpts.all_sites ? " active" : ""}`}>
                      <input
                        type="radio"
                        name="maigret-scope"
                        checked={!!maigretOpts.all_sites}
                        onChange={() =>
                          setMaigretOpts({
                            ...maigretOpts,
                            deep_search: false,
                            all_sites: true,
                          })
                        }
                      />
                      <strong>Full skanning</strong>
                      <span>3000+ nettsteder · kan ta flere minutter</span>
                    </label>
                  </div>

                  <div className="maigret-checks">
                    <label className="toggle-label">
                      <input
                        type="checkbox"
                        checked={maigretOpts.nordic_focus ?? false}
                        onChange={(e) =>
                          setMaigretOpts({
                            ...maigretOpts,
                            nordic_focus: e.target.checked,
                          })
                        }
                      />
                      Nordisk fokus (no, se, dk, fi) — legger til nordiske nettsteder
                    </label>

                    <label className="toggle-label">
                      <input
                        type="checkbox"
                        checked={maigretOpts.profile_parsing ?? true}
                        onChange={(e) =>
                          setMaigretOpts({
                            ...maigretOpts,
                            profile_parsing: e.target.checked,
                          })
                        }
                      />
                      Profiluttrekk (bio, navn, lenker fra treffsider)
                    </label>
                  </div>

                  <label className="input-wrap maigret-slider">
                    Maks brukernavnvarianter: {maigretOpts.max_candidates ?? 5}
                    <input
                      type="range"
                      min={1}
                      max={12}
                      value={maigretOpts.max_candidates ?? 5}
                      onChange={(e) =>
                        setMaigretOpts({
                          ...maigretOpts,
                          max_candidates: Number(e.target.value),
                        })
                      }
                    />
                  </label>
                </div>
              )}
            </div>

            <label className="consent-label">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
                required
              />
              <span>
                Jeg bekrefter at kandidaten har gitt skriftlig samtykke til denne
                bakgrunnssjekken i tråd med GDPR og norsk personopplysningslov.
              </span>
            </label>

            {error && <div className="error-banner animate-in">{error}</div>}

            <button type="submit" className="btn-primary" disabled={loading || !consent}>
              {loading ? (
                <>
                  <span className="spinner" />
                  Kjører undersøkelse…
                </>
              ) : (
                "Start undersøkelse"
              )}
            </button>
          </form>
        </section>

        {response && (
          <section className="results-section glass-card animate-in" style={{ animationDelay: "0.1s" }}>
            <div className="results-header">
              <div>
                <h2>
                  {viewTab === "findings"
                    ? `Bekreftede funn (${findingsCount})`
                    : viewTab === "important"
                      ? `Viktige funn (${importantCount})`
                      : viewTab === "contact"
                        ? `Kontaktinfo (${filteredContact.length})`
                        : viewTab === "links"
                          ? `Manuelle søk (${filteredLinks.length})`
                          : "Resultater"}
                </h2>
                <p className="results-meta">
                  ID: {response.investigation_id.slice(0, 8)}… ·{" "}
                  {new Date(response.timestamp).toLocaleString("nb-NO")}
                  {response.log_file && (
                    <> · Logg: <code>{response.log_file}</code></>
                  )}
                </p>
              </div>
              <button onClick={() => void handleExportReport()} className="btn-secondary">
                Eksporter rapport
              </button>
            </div>

            <div className="view-tabs">
              {(
                [
                  ["findings", `Funn (${findingsCount})`],
                  ["important", `Viktige (${importantCount})`],
                  ["contact", `Kontaktinfo (${contactResults.length})`],
                  ["report", "Rapport"],
                  ["all", `Alle (${totalResults})`],
                  ["links", `Manuelle søk (${linkResults.length})`],
                ] as const
              ).map(([tab, label]) => (
                <button
                  key={tab}
                  className={`view-tab ${viewTab === tab ? "active" : ""}`}
                  onClick={() => setViewTab(tab)}
                >
                  {label}
                </button>
              ))}
            </div>

            {(viewTab === "links" || viewTab === "contact") && displayResults.length > 0 && (
              <div className="links-toolbar">
                <p>
                  {viewTab === "contact"
                    ? "Spissede søk for telefon, e-post og adresse — åpnes i systemnettleseren."
                    : "Åpne søk direkte i nettleseren — ingen kopiering av URL nødvendig."}
                </p>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() =>
                    openSearches(displayResults.map((r) => r.url!).filter(Boolean))
                  }
                >
                  Åpne alle ({displayResults.length})
                </button>
              </div>
            )}

            {viewTab === "report" && (
              <div className="report-view">
                <h3>Rapport — {response.subject.full_name}</h3>
                <p className="report-intro">
                  {reportImportant.length > 0
                    ? `${reportImportant.length} viktige funn · ${reportFindings.length} aktive funn totalt`
                    : `${reportFindings.length} bekreftede funn fra automatiske søk.`}
                </p>
                {reportImportant.length > 0 && (
                  <>
                    <h4 className="report-section-title">Viktige funn</h4>
                    <ol className="report-list report-list-important">
                      {reportImportant.map((f, i) => (
                        <li key={`imp-${i}`} className="animate-in" style={{ animationDelay: `${i * 0.04}s` }}>
                          <strong>{f.source}</strong> — {f.title}
                          <br />
                          <span>{f.description}</span>
                          {f.snippet && <blockquote>{f.snippet}</blockquote>}
                          {f.url && (
                            <button
                              type="button"
                              className="btn-run-search btn-run-inline"
                              onClick={() => openSearch(f.url!)}
                            >
                              Åpne kilde
                            </button>
                          )}
                        </li>
                      ))}
                    </ol>
                  </>
                )}
                {reportFindings.length === 0 ? (
                  <p className="empty-state">Ingen aktive funn i denne undersøkelsen.</p>
                ) : (
                  <>
                    {reportImportant.length > 0 && (
                      <h4 className="report-section-title">Alle aktive funn</h4>
                    )}
                    <ol className="report-list">
                      {reportFindings.map((f, i) => {
                        const rev = getReview(reviews, resultKey(invId, f));
                        return (
                          <li key={i} className="animate-in" style={{ animationDelay: `${i * 0.04}s` }}>
                            {rev && (
                              <span className={`badge badge-review badge-review-${rev}`}>
                                {REVIEW_LABELS[rev]}
                              </span>
                            )}{" "}
                            <strong>{f.source}</strong> — {f.title}
                            <br />
                            <span>{f.description}</span>
                            {f.snippet && <blockquote>{f.snippet}</blockquote>}
                            {f.url && (
                              <button
                                type="button"
                                className="btn-run-search btn-run-inline"
                                onClick={() => openSearch(f.url!)}
                              >
                                Åpne kilde
                              </button>
                            )}
                          </li>
                        );
                      })}
                    </ol>
                  </>
                )}
              </div>
            )}

            {viewTab !== "report" && (
              <>
                {displayResults.length === 0 ? (
                  <p className="empty-state">
                    {viewTab === "findings"
                      ? "Ingen aktive funn. Sjekk loggfilen eller se «Manuelle søk»."
                      : viewTab === "important"
                        ? "Ingen funn markert som viktige ennå. Bruk knappene på funn-kortene."
                        : viewTab === "contact"
                          ? "Ingen kontaktinfo-søk tilgjengelig."
                          : "Ingen resultater i denne visningen."}
                  </p>
                ) : (
                  Object.entries(grouped).map(([cat, items]) => (
                    <div key={cat} className="category-group">
                      <div className="category-header">
                        <h3>
                          {viewTab === "contact"
                            ? cat
                            : CATEGORY_LABELS[cat as SearchCategory] ?? cat}
                        </h3>
                        {(viewTab === "links" || viewTab === "contact") && (
                          <button
                            type="button"
                            className="btn-ghost"
                            onClick={() =>
                              openSearches(items.map((r) => r.url!).filter(Boolean))
                            }
                          >
                            Åpne alle i gruppen
                          </button>
                        )}
                      </div>
                      <div className="results-grid">
                        {items.map((r, i) => {
                          const key = resultKey(invId, r);
                          const rev = getReview(reviews, key);
                          return (
                            <ResultCard
                              key={`${cat}-${i}-${key}`}
                              result={r}
                              compact={viewTab === "findings" || viewTab === "important"}
                              showRunButton={
                                (viewTab === "links" || viewTab === "contact") && !!r.url
                              }
                              investigationId={invId}
                              review={rev}
                              onSetReview={(status) => handleSetReview(key, status)}
                              muted={viewTab === "all" && rev === "irrelevant"}
                              style={{ animationDelay: `${i * 0.04}s` }}
                            />
                          );
                        })}
                      </div>
                    </div>
                  ))
                )}
              </>
            )}
          </section>
        )}
      </main>

      <footer className="footer">
        <p>
          Nordic OSINT — offentlig informasjon og automatiske kontosjekk med samtykke.
        </p>
      </footer>
        </>
      )}
    </div>
  );
}
