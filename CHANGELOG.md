# Changelog

Tutte le modifiche notevoli a VYNEX. Formato: [Keep a Changelog](https://keepachangelog.com/it/1.1.0/).

> **Stato delle release:** questa sezione documenta la release `v0.1.0` preparata
> nel branch OSS hardening; la data e il contenuto corrispondono alla release
> prevista per questo commit.

## [0.1.0] - 2026-08-15

- **MIT License:** VYNEX è distribuito sotto MIT License (Copyright (c) 2026
  Roberto Pizzini).
- **Open-source boundary:** codice applicativo, test, documentazione tecnica,
  CI, documentazione di sicurezza e documentazione di deploy rilasciati sotto
  MIT. I materiali commerciali di go-to-market sono mantenuti separatamente e
  non fanno parte della distribuzione OSS.
- **CI / test hardening:** GitHub Actions pinnate a commit SHA; PostgreSQL
  service per i test integration; test e guard anti-skip / F821; CodeQL SAST;
  permissions esplicite.
- **Repository governance:** `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`,
  `PULL_REQUEST_TEMPLATE.md`, `SECURITY.md`.

Nessun cambiamento di comportamento applicativo (comportamento commerciale VYNEX
intatto, per istruzione esplicita).



Le sezioni seguenti descrivono lo stato funzionale storico del codice **così come
esiste oggi su `main`**, ma non sono (ancora) release taggate. Verranno spostite
sotto la relativa versione semver solo al momento del tag reale.

## Stato funzionale — acquisizione & operazioni (sul main)
### Aggiunto
- **Motore di acquisizione autonoma:** landing `/demo` con generazione 3 documenti senza account
- **Drip email engine** APScheduler (5 min cycle): sequenza 5-step lead + 3-step user onboarding
- **Cold outreach** admin-gated via `POST /api/admin/leads/import` (CSV bearer token)
- **Referral loop:** codice per utente, `/r/{code}`, Stripe `trial_end +30d` ogni 2 conversioni
- **Tracking HMAC** open/click pixel, unsubscribe GDPR
- **Maintenance jobs** (6h cycle): cleanup token scaduti, purge soft-deleted docs, cleanup dead email jobs
- **Stripe reconciliation** (12h cycle): sync stato paganti locale ↔ Stripe
- **Retry logic email** con exponential backoff (15min → 1h → 4h)
- **AuditLog** per eventi sensibili
- **CI** via GitHub Actions: py_compile + import check + E2E tests
- **Dependabot** weekly updates

### Cambiato
- URL canonical e JSON-LD ora usano `canonical_base` Jinja global (BASE_URL env)
- `.env.example`, documentazione, GTM: rebrand VYNEX

### Fixed
- Stats funnel distingue `sent_24h` da `failed_24h`

## Stato funzionale — pipeline LIVE in produzione
### Aggiunto
- Pipeline LIVE in produzione: signup → checkout → webhook firmato → DB → dashboard
- Stripe Checkout + Customer Portal
- Claude Haiku 4.5 per generazione documenti
- Supabase Postgres via asyncpg (session pooler 5432)
- JWT auth, Google OAuth, email verification
- GDPR completo: privacy/termini/cookie/export/delete
- Rate limiting slowapi
- Security headers + CSRF origin check
- Cookie banner GDPR-compliant
