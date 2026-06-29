# Nordic OSINT — iOS (lokal app)

Fristående SwiftUI-app for samtykkebasert bakgrunnssjekk. **Lokale lenker** genereres på enheten; **automatiserte søk** (Maigret, Brreg, HIBP) kjøres via Cloud Run når sky-API er konfigurert.

## Hva appen gjør

1. Du fyller inn kandidat (navn, e-post, telefon) og bekrefter samtykke
2. **Hybrid-modus (standard):** Lokale søkelenker + automatiserte funn fra Python API i skyen
3. Du gjennomgår lenker, analyse og **funn** i appen
4. Rapport kan **eksporteres som JSON** og lagres i Firebase

## Sky-API (Cloud Run)

1. Deploy backend: se [cloud/README.md](../../cloud/README.md)
2. I appen: **Innstillinger → Sky-API** → lim inn URL (f.eks. `https://nordic-osint-api-….run.app`)
3. **Test tilkobling** verifiserer helse og Firebase Auth-token

| Modus | Beskrivelse |
|-------|-------------|
| Hybrid | Lokale lenker + sky (anbefalt) |
| Kun sky | Maigret, Brreg, e-postkontosjekk m.m. |
| Kun lokalt | Ingen nettverkskall til Python API |

## Hva som kun kjører lokalt (uten sky)

Disse modulene krever Python-backenden i skyen:

| Modul | Krever sky |
|-------|------------|
| Maigret (automatisert) | Ja |
| E-postkontosjekk (Holehe) | Ja |
| Brønnøysund / Proff / Lovdata | Ja |
| HIBP / Google CSE | Ja (+ API-nøkler) |
| Manuelle søkelenker | Nei (lokalt) |
| E-post/telefon-analyse (metadata) | Nei (lokalt) |

## Kjør appen

1. Åpne `ios/NordicOSINT/NordicOSINT.xcodeproj` i Xcode
2. **⌘R** i Simulator eller på enhet
3. Ingen backend trengs

## Filstruktur

```
NordicOSINT/
├── Investigation/       # Skjema og resultatvisning
├── Services/
│   ├── LocalInvestigationEngine.swift
│   ├── LocalSearchModules.swift   # Lenkegenerering
│   ├── NameUtils.swift
│   ├── SocintToolsData.swift
│   └── InvestigationArchive.swift # Lokal lagring
├── Settings/
└── Models/
```

## Regenerere Xcode-prosjekt (valgfritt)

```bash
brew install xcodegen
cd ios/NordicOSINT && xcodegen generate
```

## Personvern

- Kandidatdata lagres kun lokalt når du kjører en undersøkelse
- Ingen data sendes til Nordic OSINT-backend under generering
- Når du åpner en lenke, gjelder den aktuelle tjenestens personvernregler
