# Nordic OSINT — App Store Connect-tekster

Kopier feltene inn i App Store Connect. Tilpass URL-er og kontaktinfo før publisering.

**App-navn:** Nordic OSINT  
**Bundle ID:** `no.nordicosint.app`  
**Primærspråk:** Norsk (Bokmål)  
**Kategori (forslag):** Productivity eller Business  
**Aldersgrense:** 17+ (personopplysninger / profesjonelt bruk)

---

## Subtitle (maks 30 tegn)

```
Samtykkebasert OSINT
```

Alternativ:

```
Bakgrunnssjekk med samtykke
```

---

## Promotional Text (maks 170 tegn)

Kan oppdateres uten nytt build. Vises øverst på App Store-siden.

```
Strukturert bakgrunnssjekk for rekruttering: generer søkelenker til Proff, Brreg og Lovdata, kjør automatiserte søk i skyen, og eksporter rapport — alltid med dokumentert samtykke.
```

(169 tegn)

---

## Description (beskrivelse)

```
Nordic OSINT er et verktøy for samtykkebasert bakgrunnsundersøkelse (OSINT) rettet mot det nordiske arbeidsmarkedet. Appen hjelper rekrutterere, HR og andre profesjonelle med å samle offentlig tilgjengelig informasjon på en strukturert og sporbar måte.

VIKTIG: Appen skal kun brukes når kandidaten har gitt skriftlig samtykke i tråd med GDPR og norsk personopplysningslov. Du er ansvarlig for lovlig bruk.

FUNKSJONER

• Kandidatskjema — navn, e-post, telefon og notater
• Obligatorisk samtykkebekreftelse før hver undersøkelse
• Manuelle søkelenker — Proff.no, Brønnøysundregistrene, Lovdata, markedsplasser, kataloger og sosiale medier
• Automatiserte søk (valgfritt) — Brreg, Proff, Lovdata, e-postanalyse, brukernavn-søk (Maigret) via sikker sky-API
• Grupperte resultater — lenker, analyse og metadata i oversiktlige kategorier
• PDF-rapport — eksporter undersøkelse for arkivering
• Historikk — lagre og gjenåpne undersøkelser (krever innlogging)

NORDISK FOKUS

Lenker og søk er tilpasset norske og nordiske kilder: Finn.no, 1881, Gulesider, Brreg, Proff, Lovdata og tilsvarende tjenester i Sverige, Danmark og Finland.

SLIK FUNGERER DET

1. Logg inn med e-post
2. Fyll inn kandidat og bekreft samtykke
3. Start undersøkelse — appen genererer lenker lokalt og kan supplere med sky-søk
4. Åpne lenker i Safari for manuell gjennomgang, eller les automatiske funn i appen
5. Eksporter rapport ved behov

PERSONVERN OG SIKKERHET

• Undersøkelser knyttes til din brukerkonto
• Data lagres kryptert i skyen (Firebase) og lokalt på enheten
• Ingen annonser eller sporing til tredjeparts reklamenettverk
• Sky-API bruker HTTPS og autentisering

MÅLGRUPPE

Rekrutterere, HR, nøkkelpersoner i små og mellomstore bedrifter, og andre som trenger strukturert, samtykkebasert bakgrunnsinformasjon — ikke for privat stalking eller ulovlig overvåking.

KREVER

iOS 17 eller nyere. Internettforbindelse for innlogging, sky-søk og eksterne lenker.

SUPPORT

Se support-URL i App Store-listen eller kontakt oss på e-post (oppgitt under Support URL).
```

---

## Keywords (maks 100 tegn)

Kommaseparert, **uten mellomrom** etter komma. Ikke gjenta app-navnet.

```
osint,bakgrunnssjekk,rekruttering,hr,brreg,proff,lovdata,samtykke,norge,rekrutterer,granskning
```

(99 tegn)

Alternativ (mer nordisk):

```
osint,bakgrunnssjekk,rekruttering,brreg,proff,lovdata,norge,sweden,denmark,finland,samtykke,hr
```

---

## Support URL

App Store **krever** en gyldig URL (ikke bare e-post). Host `PrivacyPolicy.html` og en enkel support-side, f.eks.:

```
https://jkprofoto.no/nordicosint/support
```

Eller GitHub Pages / Netlify om du ikke har eget domene ennå.

**Support-side — minimumstekst:**

> **Nordic OSINT — brukerstøtte**  
> E-post: ketil.fossum@gmail.com (eller bedriftens support-adresse)  
> Svar innen 2 virkedager.  
> For personvern: se Personvernerklæring på samme nettsted.

---

## Marketing URL (valgfritt)

```
https://jkprofoto.no
```

---

## Privacy Policy URL (påkrevd)

```
https://jkprofoto.no/nordicosint/personvern
```

Se `PrivacyPolicy-no.md` i samme mappe — publiser denne som HTML på URL-en over.

---

## Copyright

```
© 2026 Ketil Fossum / JK ProFoto
```

---

## What's New (versjon 1.0)

```
Første versjon av Nordic OSINT:
• Samtykkebasert kandidatskjema
• Søkelenker til norske registre og kilder
• Valgfri sky-undersøkelse med PDF-rapport
• Innlogging og lagring av undersøkelseshistorikk
```

---

## App Review Notes (for Apple — ikke synlig i butikken)

```
Nordic OSINT is a consent-based OSINT tool for professional recruitment background checks in the Nordic region.

The app REQUIRES the user to confirm written candidate consent (GDPR) before any investigation runs. It does not scrape private data silently — it generates links to public search pages (Proff.no, Brreg, Lovdata, Google, etc.) and optionally calls our backend API for automated public-source lookups.

Test account (if needed): [legg inn testbruker e-post/passord]
Backend API: https://nordic-osint-api-7t7i64yxja-ew.a.run.app (authenticated via Firebase ID token)

The app is not intended for stalking or surveillance without consent. Target users: recruiters and HR professionals.
```

---

## TestFlight — What to Test (beta)

```
Test consent flow, link opening (Proff/Brreg/Lovdata), cloud investigation if backend URL is configured, PDF export, and login/history. Report any broken search links with the candidate name used.
```
