# Changelog

Tutte le modifiche notevoli a VYNEX. Formato: [Keep a Changelog](https://keepachangelog.com/it/1.1.0/).

> **Stato delle release:** il repository **non ha ancora alcun tag né release pubblica**
> (verificato su GitHub: 0 tag, 0 release al 2026-08-15). Le sezioni qui sotto
> documentano lo **stato funzionale del codice** così come esiste su `main`, ma non
> corrispondono a versioni semver pubblicate. Il primo tag (es. `v0.1.0`) verrà creato
> **solo** quando avremo deciso la LICENSE e il processo di release OSS — e le sue note
> rifletteranno esclusivamente ciò che è realmente nel tag.

## [Unreleased]

> Lavori di hardening OSS in corso sul branch `chore/oss-hardening`. Nessun commit
> ancora effettuato su `main`; nessun tag creato.

### Aggiunto (pronto nel branch, non ancora su main)
- **Supply chain:** GitHub Actions pinnate a commit SHA immutabile
  (`actions/checkout`, `actions/setup-python`, `github/codeql-action`) — verificate
  contro l'API GitHub il 2026-08-15
- **CI gating:** rimosso `continue-on-error` dai check reali (syntax/import/unit);
  E2E è un gate reale quando è presente `ANTHROPIC_API_KEY` reale, altrimenti si
  auto-salta in modo onesto (non passa su risultato fasullo)
- **CI permissions:** `permissions: contents: read` esplicito per job
- **SAST:** workflow CodeQL (Python) su push/PR/schedule settimanale
- **Governance:** `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `PULL_REQUEST_TEMPLATE.md`
- **SECURITY.md:** migliorata (pre-release, acknowledgments, scope)
- **Docker:** `HEALTHCHECK` su `/health` coerente con Railway
- **Test:** corretto assunto obsoleto in `tests_e2e.py` (redirect signup → `/benvenuto`)

### In sospeso (decisione richiesta)
- **LICENSE:** NON aggiunta ancora. Decisione sulla licenza (e copyright holder)
  rimandata finché non concordata — nessun file LICENSE creato.

### Cambiato
- Nessun cambiamento di comportamento applicativo (comportamento commerciale VYNEX
  intatto, per istruzione esplicita).

---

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
