# Nordic OSINT — sky-deploy

Python-backenden kjører som en **container på Google Cloud Run**, i samme GCP-prosjekt som Firebase (`nordicosint-6fa12`). Dette gir:

- FastAPI med Maigret, e-post/telefon-prober, Brreg, osv.
- **Bakgrunnsjobber** via `POST /api/jobs/investigate` (Firestore-status)
- Firebase Auth-verifisering på API-kall i produksjon

## Arkitektur

```
iOS / Web / Desktop
        │
        ▼  Bearer Firebase ID-token
┌───────────────────────┐
│  Cloud Run            │
│  nordic-osint-api     │
│  (FastAPI + Maigret)  │
└──────────┬────────────┘
           │
     ┌─────┴─────┐
     ▼           ▼
 Firestore    Eksterne API-er
 (jobber +     (HIBP, CSE, …)
  saker)
```

## Forutsetninger

1. [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (`gcloud`)
2. Innlogget: `gcloud auth login`
3. Firebase-prosjekt: `nordicosint-6fa12`
4. Hemmeligheter i **Secret Manager** (anbefalt):
   - `HIBP_API_KEY`
   - `GOOGLE_CSE_API_KEY`
   - `GOOGLE_CSE_ID`

## Første gangs oppsett

```bash
# Velg prosjekt
gcloud config set project nordicosint-6fa12

# Opprett secrets (eksempel)
echo -n "din-nøkkel" | gcloud secrets create HIBP_API_KEY --data-file=-

# Gi Cloud Run tilgang til secrets (kjøres én gang)
PROJECT_NUMBER=$(gcloud projects describe nordicosint-6fa12 --format='value(projectNumber)')
gcloud projects add-iam-policy-binding nordicosint-6fa12 \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

## Deploy

```bash
chmod +x scripts/deploy-cloud-run.sh
./scripts/deploy-cloud-run.sh
```

Scriptet:
1. Bygger Docker-image fra `backend/Dockerfile`
2. Pusher til Google Container Registry
3. Deployer til Cloud Run (2 GB RAM, 15 min timeout for Maigret)

## API-endepunkter

| Metode | Sti | Beskrivelse |
|--------|-----|-------------|
| GET | `/health` | Helsesjekk |
| POST | `/api/investigate` | Synkron undersøkelse |
| POST | `/api/jobs/investigate` | Start bakgrunnsjobb |
| GET | `/api/jobs/{job_id}` | Jobbstatus |

### Autentisering (produksjon)

Sett `REQUIRE_FIREBASE_AUTH=true`. Klienten sender:

```
Authorization: Bearer <Firebase ID-token>
```

iOS-appen kan hente token med Firebase Auth SDK.

### Bakgrunnsjobb (eksempel)

```bash
curl -X POST "$API_URL/api/jobs/investigate" \
  -H "Authorization: Bearer $FIREBASE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Ola Nordmann",
    "emails": ["ola@example.no"],
    "consent_confirmed": true
  }'

curl "$API_URL/api/jobs/JOB_ID" -H "Authorization: Bearer $FIREBASE_TOKEN"
```

Jobber lagres i Firestore-collection `investigation_jobs`.

### iOS-app

1. Deploy API med `./scripts/deploy-cloud-run.sh`
2. I appen: **Innstillinger → Sky-API** — lim inn Cloud Run-URL
3. Velg **Hybrid** (lokale lenker + sky-funn) eller **Kun sky**
4. Trykk **Test tilkobling** — verifiserer `/health` og Firebase-token
5. Start undersøkelse — appen sender `Authorization: Bearer <token>` til API-et

## Lokal utvikling (uten sky)

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt
REQUIRE_FIREBASE_AUTH=false uvicorn app.main:app --reload --port 8000
```

## Firestore-regler

Deploy oppdaterte regler:

```bash
firebase deploy --only firestore:rules
```

`investigation_jobs` kan leses av jobbeier; skriving skjer kun fra server (Admin SDK).

## Neste steg

- [x] Koble iOS-app til Cloud Run-URL i innstillinger
- [ ] Deploy backend: `./scripts/deploy-cloud-run.sh`
- [ ] Legg inn API-nøkler i Google Secret Manager (HIBP, Google CSE)
