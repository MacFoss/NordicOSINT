# Nordic OSINT

Bakgrunnssjekk-verktøy for jobbsøkere med samtykke. Automatiserte søk med funn i appen og detaljert feilsøkingslogg.

## Hovedfunksjoner

### Automatiserte søk (funn vises i appen)

| Modul | Beskrivelse |
|-------|-------------|
| **Maigret (brukernavn)** | [Maigret](https://github.com/soxoj/maigret) — konfigurerbart i UI (standard/dyp/full + nordisk fokus) |
| **SOCINT Collection** | 25 kuraterte verktøy fra [Social-Media-OSINT-Tools-Collection](https://github.com/osintambition/Social-Media-OSINT-Tools-Collection) |
| **E-postkontosjekk** | Holehe-inspirert: 20 tjenester sjekkes om e-post er registrert |
| **Brønnøysundregistrene** | Åpent API — enheter og roller |
| **Proff.no** | Automatisk personsøk (web; API med `PROFF_API_KEY`) |
| **Lovdata** | Søk etter rettsavgjørelser med navnetreff |
| **Innlogget LinkedIn** | Personsøk med dine cookies (sesjonspanel) |
| **HIBP / Google CSE** | Datalekkasjer og nettsøk (krever API-nøkler) |

### Manuelle søkelenker

Markedsplasser, kataloger, sosiale medier, SOCINT-verktøy og Google dorks — under fanen **«Manuelle lenker»**.

### Maigret-innstillinger (UI)

- **Standard** — ~200 nettsteder
- **Dyp søk** — 500 nettsteder
- **Full skanning** — hele databasen (3000+)
- **Nordisk fokus** — legger til no/se/dk/fi-taggede nettsteder
- **Profiluttrekk** — bio, navn, lenker fra treffsider

### Logging

Hver undersøkelse skriver:
- `backend/logs/investigations/{id}.jsonl` — detaljert per probe/modul
- `backend/logs/investigations/investigations.log` — samlet tekstlogg

Bruk loggen til å se hvilke tjenester som returnerer `found`, `rate_limited` eller `error`.

### Sesjoner (innlogging)

1. Logg inn på LinkedIn i nettleseren
2. Kopier `Cookie`-header fra DevTools
3. Lim inn under **Sesjoner** i appen
4. Kjør undersøkelse — LinkedIn-personsøk kjøres med din sesjon

### Rapport

- **Funn**-fanen viser kun bekreftede treff
- **Rapport**-fanen gir utskriftsvennlig oversikt
- **Eksporter rapport** laster ned JSON med kun funn

## Kom i gang

```bash
# Backend
cd backend && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev
```

Åpne http://localhost:5173

## Desktop-app (Mac / Windows)

Nordic OSINT kan pakkes som en native app med [Tauri 2](https://v2.tauri.app/) — React-UI i et vindu + Python API som sidecar.

### Forutsetninger

1. **Rust** — [rustup.rs](https://rustup.rs)
2. **Node.js** — allerede i bruk
3. **Python venv** — `backend/.venv` med `pip install -r requirements.txt`

### Utvikling (desktop)

```bash
cd frontend
npm install
npm run desktop:dev
```

Tauri starter automatisk Python-backend fra `backend/.venv` i dev-modus.

### Produksjonsbygg

```bash
chmod +x scripts/*.sh
./scripts/desktop-build.sh
```

Dette bygger:
1. **API-sidecar** (`PyInstaller`) → `frontend/src-tauri/bin/nordic-osint-api-<arkitektur>`
2. **Tauri-installer** → `.app` / `.dmg` (Mac) eller `.exe` / NSIS (Windows)

Ferdig build ligger i `frontend/src-tauri/target/release/bundle/`.

### Desktop-data

I installert app lagres logger og sesjoner under:
- **macOS:** `~/Library/Application Support/Nordic OSINT/`
- **Windows:** `%APPDATA%\Nordic OSINT\`

## Sky-deploy (Python API)

Python-backenden kan kjøres i skyen på **Google Cloud Run** (samme prosjekt som Firebase).

```bash
chmod +x scripts/deploy-cloud-run.sh
./scripts/deploy-cloud-run.sh
```

Se [cloud/README.md](cloud/README.md) for full oppsett, Firebase Auth på API, og bakgrunnsjobber (`POST /api/jobs/investigate`).

## Miljøvariabler (`backend/.env`)

```
HIBP_API_KEY=
GOOGLE_CSE_API_KEY=
GOOGLE_CSE_ID=
PROFF_API_KEY=          # valgfritt — ellers web-scraping
ACCOUNT_PROBE_CONCURRENCY=6
USERNAME_PROBE_CONCURRENCY=8
MAIGRET_ENABLED=true
MAIGRET_TOP_SITES=200
MAIGRET_MAX_CANDIDATES=5
MAIGRET_TIMEOUT=12
MAIGRET_MAX_CONNECTIONS=30
MAIGRET_PARSING_ENABLED=true
MAIGRET_ALL_SITES=false
LOG_DIR=logs/investigations
REQUIRE_FIREBASE_AUTH=false   # true i produksjon / Cloud Run
FIREBASE_PROJECT_ID=nordicosint-6fa12
```

Sky-mal: `backend/.env.cloud.example`

## Arkitektur

```
backend/app/services/
  logging/          # JSONL-logg per undersøkelse
  sessions/         # Lagring av nettleser-cookies
  search/
    username/       # Maigret + legacy Sherlock
    email/          # Holehe e-post-probe
    nordic/         # Brreg, Proff, Lovdata
    social/         # Innlogget + lenker
```

## Juridisk

Kun for kandidater med skriftlig samtykke. Brukeren er ansvarlig for GDPR og personopplysningsloven.
