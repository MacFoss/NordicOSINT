# Nordic OSINT — App Privacy Coverage

Dokument for utfylling av **App Privacy** i App Store Connect og intern GDPR-dokumentasjon.

**App:** Nordic OSINT (`no.nordicosint.app`)  
**Dataansvarlig:** Ketil Fossum / JK ProFoto (tilpass org.nr. og adresse)  
**Sist oppdatert:** 2026-06-29  
**Firebase-prosjekt:** `nordicosint-6fa12`  
**Backend:** Google Cloud Run (`nordic-osint-api`, EU `europe-west1`)

---

## 1. Samlet vurdering

| Spørsmål | Svar |
|----------|------|
| Samler appen data? | **Ja** |
| Brukes data til sporing på tvers av apper/nettsteder? | **Nei** |
| Kobles data til brukerens identitet? | **Ja** (innloggede undersøkelser) |
| Brukes data til annonsering? | **Nei** |

Firebase Analytics er **deaktivert** i `GoogleService-Info.plist` (`IS_ANALYTICS_ENABLED = false`).

---

## 2. Datatyper — App Store Connect-mapping

### A. Contact Info

| Type | Innsamlet | Delt med tredjepart | Formål | Koblet til identitet |
|------|-----------|---------------------|--------|----------------------|
| **Name** | Ja (kandidatnavn i undersøkelse) | Ja (Firebase, Cloud Run) | App Functionality | Ja |
| **Email Address** | Ja (kandidat + innlogging) | Ja (Firebase Auth, Cloud Run) | App Functionality, Account Management | Ja |
| **Phone Number** | Ja (kandidat, valgfritt) | Ja (Cloud Run ved sky-søk) | App Functionality | Ja |

**Merk:** Kandidatdata legges inn av brukeren (rekrutterer/HR), ikke av kandidaten selv i appen.

### B. User Content

| Type | Innsamlet | Delt | Formål | Koblet til identitet |
|------|-----------|------|--------|----------------------|
| **Other User Content** | Ja (notater, undersøkelsesresultater, søkelenker) | Ja (Firebase Firestore, Cloud Run) | App Functionality | Ja |

### C. Identifiers

| Type | Innsamlet | Delt | Formål | Koblet til identitet |
|------|-----------|------|--------|----------------------|
| **User ID** | Ja (Firebase Auth UID) | Ja (Firebase) | App Functionality, Account Management | Ja |

### D. Ikke innsamlet (bekreft i skjemaet)

| Type | Status |
|------|--------|
| Health & Fitness | Ikke innsamlet |
| Financial Info | Ikke innsamlet |
| Location (precise/coarse) | Ikke innsamlet |
| Sensitive Info | Ikke innsamlet direkte (bruker kan lime inn i notater — behandles som brukerinnhold) |
| Contacts (adressebok) | Ikke innsamlet |
| Browsing History | Ikke innsamlet |
| Search History (Apple-definisjon) | Ikke innsamlet som egen kategori* |
| Purchases | Ikke innsamlet |
| Diagnostics / Crash Data | Kun hvis aktivert senere (ikke i v1) |
| Advertising Data | Ikke innsamlet |

\*Undersøkelser lagres som brukerinnhold, ikke som «Search History» i Apples forstand.

---

## 3. Formål (Purpose) per datatype

Velg i App Store Connect:

| Formål | Brukes |
|--------|--------|
| App Functionality | Ja — kjernefunksjon |
| Analytics | Nei |
| Product Personalization | Nei |
| Advertising | Nei |
| Developer Advertising / Marketing | Nei |
| Other Purposes | Nei |

---

## 4. Tredjeparter og databehandlere

| Tjeneste | Leverandør | Data | Region | Grunnlag |
|----------|------------|------|--------|----------|
| Firebase Authentication | Google | E-post, UID | EU (konfigureres i Firebase) | Databehandleravtale |
| Cloud Firestore | Google | Undersøkelser, metadata | EU | Databehandleravtale |
| Cloud Run API | Google | Kandidatdata ved sky-søk | `europe-west1` | Egen behandling |
| Eksterne OSINT-kilder | Proff, Brreg, Lovdata, m.fl. | Søkeord sendes ved manuell lenke / API | Varierer | Offentlige kilder, brukerinitiert |

**Ingen** salg av data til tredjeparter.

---

## 5. Lagring og sletting

| Lagring | Innhold | Varighet |
|---------|---------|----------|
| Firestore `investigations` | Full undersøkelse + `ownerUid` | Til bruker/sletting (implementer sletting i fremtidig versjon) |
| Lokal enhet (`InvestigationArchive`) | JSON-arkiv | Til app slettes / reinstalleres |
| Cloud Run logger | Teknisk feilsøkingslogg (backend) | Operasjonelt, begrenset tilgang |

**Anbefaling før produksjon:** Legg til «Slett min konto / mine undersøkelser» i innstillinger.

---

## 6. Rettslig grunnlag (GDPR)

| Behandling | Grunnlag |
|------------|----------|
| Kandidat-OSINT | **Samtykke** (dokumentert av bruker i appen) + berettiget interesse for rekruttering (avklares i DPIA) |
| Brukerkonto | **Kontraktsoppfyllelse** / samtykke ved registrering |
| Teknisk drift | **Berettiget interesse** (sikkerhet, drift) |

---

## 7. Brukerrettigheter

Brukere og kandidater kan kontakte dataansvarlig for:

- innsyn  
- retting  
- sletting  
- begrensning  
- dataportabilitet  

**Kontakt:** [support-e-post] — se `AppStoreMetadata.md`.

---

## 8. Sikkerhetstiltak

- HTTPS for all API-trafikk  
- Firebase ID-token mot Cloud Run  
- Ingen hardkodede hemmeligheter i app-binary (backend-nøkler på server)  
- `ITSAppUsesNonExemptEncryption = false` (standard OS-kryptering)  

---

## 9. Sjekkliste App Store Connect → App Privacy

1. [ ] «Do you or your third-party partners collect data?» → **Yes**
2. [ ] Legg til **Name, Email, Phone** under Contact Info → Linked to user → App Functionality
3. [ ] Legg til **Other User Content** → Linked to user → App Functionality
4. [ ] Legg til **User ID** → Linked to user → App Functionality + Account Management
5. [ ] «Do you use data for tracking?» → **No**
6. [ ] Publiser **Privacy Policy URL**
7. [ ] Aldersgrense **17+** (anbefalt pga. personopplysninger)

---

## 10. Endringslogg

| Dato | Versjon | Endring |
|------|---------|---------|
| 2026-06-29 | 1.0 | Første coverage for App Store v1.0 |
