# Personvernerklæring — Nordic OSINT

*Publiser denne teksten på personvern-URL-en du oppgir i App Store Connect (f.eks. `https://jkprofoto.no/nordicosint/personvern`).*

**Sist oppdatert:** 29. juni 2026

## 1. Hvem er behandlingsansvarlig?

**Ketil Fossum / JK ProFoto**  
Organisasjonsnummer: 933 815 889  
E-post: ketil.fossum@gmail.com  

## 2. Hva er Nordic OSINT?

Nordic OSINT er en app for samtykkebasert bakgrunnsundersøkelse (OSINT) rettet mot rekruttering og HR i Norden. Appen genererer søkelenker til offentlige kilder og kan kjøre automatiserte søk via vår backend.

## 3. Hvilke opplysninger behandles?

### 3.1 Brukerkonto (deg som app-bruker)

- E-postadresse (innlogging via Firebase Authentication)
- Bruker-ID (Firebase UID)

### 3.2 Undersøkelsesdata (kandidat — oppgitt av deg)

- Fullt navn  
- E-postadresse(r)  
- Telefonnummer  
- Notater  
- Bekreftelse på samtykke  
- Genererte søkelenker og resultater  
- Tidsstempel og undersøkelses-ID  

### 3.3 Tekniske data

- Standard HTTP-forespørsler til vår API (IP-adresse kan logges midlertidig på server)

Vi samler **ikke** inn posisjon, kontakter fra telefonen, annonse-ID eller analyseverktøy-sporing i appen.

## 4. Formål

- Levere og lagre undersøkelser du starter  
- Autentisere deg som bruker  
- Kjøre valgfrie automatiserte søk i skyen  
- Generere PDF-rapporter  
- Drift, feilsøking og sikkerhet  

## 5. Rettslig grunnlag

- **Samtykke** — du bekrefter at kandidaten har gitt skriftlig samtykke før undersøkelse  
- **Avtale** — bruk av appen og konto  
- **Berettiget interesse** — sikker drift av tjenesten  

## 6. Hvor lagres data?

- **Google Firebase** (Firestore, Authentication) — EU-region der konfigurert  
- **Google Cloud Run** — backend i Europa (`europe-west1`) ved sky-søk  
- **Lokalt på enheten** — kopi av undersøkelser  

## 7. Deling med tredjeparter

Vi selger ikke personopplysninger. Data deles kun med:

- **Google (Firebase / Cloud)** som databehandler  
- **Offentlige nettsteder** når du åpner søkelenker eller sky-moduler kontakter åpne API-er (f.eks. Brønnøysundregistrene)

## 8. Lagringstid

Data lagres til du sletter undersøkelsen eller ber om sletting av konto, med mindre lengre lagring er nødvendig av lov.

## 9. Dine rettigheter

Du har rett til innsyn, retting, sletting, begrensning, dataportabilitet og å protestere mot behandling. Kontakt oss på e-post over.

Kandidater som er gjenstand for undersøkelse kan også kontakte oss — vi videresender til den app-brukeren som er behandlingsansvarlig for rekrutteringsprosessen der det er aktuelt.

## 10. Sikkerhet

Vi bruker kryptering (HTTPS), autentisering med Firebase-tokens og tilgangsstyring i skyen.

## 11. Barn

Appen er ikke rettet mot barn under 17 år.

## 12. Endringer

Vi kan oppdatere denne erklæringen. Vesentlige endringer varsles i appen eller på denne siden.

## 13. Klage

Du kan klage til **Datatilsynet** (www.datatilsynet.no).
