# VYNEX — Documenti commerciali in 30 secondi

SaaS italiano per agenti di commercio: da una descrizione informale della visita (testo) genera in 30 secondi **report di visita + email di follow-up + offerta commerciale** pronti da inviare. Pensato per i ~220.000 *agenti di commercio* italiani.

> **Nome:** VYNEX (con la Y) — breve, memorizzabile, pronunciabile ovunque.
> **Posizionamento:** zero concorrenza verticale in Italia. AI commerciale pensata per chi vende, non per chi programma.

## Stack
- **Backend:** FastAPI 0.115 + SQLAlchemy 2.0 async
- **DB:** Supabase Postgres via asyncpg (session pooler 5432) · fallback SQLite locale
- **AI:** Claude Haiku 4.5 via Anthropic SDK
- **Pagamenti:** Stripe (checkout, billing portal, webhooks idempotenti)
- **Auth:** JWT in cookie HttpOnly + bcrypt · password reset via email
- **Email:** Resend (transazionali) con fallback no-op se chiave assente
- **Rate limiting:** slowapi su endpoint pubblici
- **GDPR:** privacy/termini/cookie policy, cookie banner, accept_terms in registrazione
- **Deploy:** Railway via Dockerfile multi-stage Python 3.11

## Pricing
| Piano | Prezzo | Limite |
|-------|-------|-------|
| Free  | €0 | 10 documenti/mese |
| Pro   | €49/mese | Documenti illimitati + Affina con AI |
| Team  | €89/agente/mese (min 3 agenti) | Dashboard team + brandizzazione |

Prova 10 giorni inclusa su Pro e Team.

## Features
- Descrizione naturale → 3 documenti professionali in < 30s
- Affina con istruzioni AI ("rendi più formale", "aggiungi sconto 10%", ecc.)
- Storico documenti per cliente
- Stripe subscription + billing portal self-service
- Password reset via email
- Email transazionali (welcome, reset, pagamento ok/ko)
- Cookie banner + pagine legali conformi GDPR

## Run locale
```bash
pip install -r requirements.txt
cp .env.example .env    # aggiungi ANTHROPIC_API_KEY, Stripe, Resend
uvicorn main:app --reload
```

## Deploy
```bash
railway up --ci
```

Production: <https://vynex.it> (canonical via BASE_URL env, hosted su Railway)

## Architecture overview

```
                 ┌────────────┐
  Browser ──────▶│  FastAPI   │  Jinja2 templates + static assets
                 │  (main)   │
                 └─────┬──────┘
        ┌──────────────┼──────────────────────────────┐
        ▼              ▼                               ▼
   Auth (JWT+      AI engine          Stripe (checkout,
   bcrypt,         (Claude Haiku      billing portal,
   Google OAuth)   4.5 via SDK)       webhooks idempotenti)
        │              │                               │
        ▼              ▼                               ▼
   ┌──────────────────────────┐              Resend (email
   │  SQLAlchemy 2.0 async    │              transazionali +
   │  Postgres(asyncpg)/      │              webhook bounce/
   │  SQLite fallback          │              complaint)
   └──────────────────────────┘
        ▼
   APScheduler: drip email, referral, maintenance jobs, Stripe reconciliation
```

Componenti principali:
- `main.py` — app FastAPI, routing, middleware (security headers, CSRF origin check, gzip)
- `ai_engine.py` — generazione documenti via Anthropic SDK
- `auth.py` — JWT cookie httpOnly, bcrypt, OAuth Google, reset password
- `database.py` / `models.py` — ORM async, schema
- `stripe_handler.py` / `setup_stripe.py` — pagamenti e webhook firmati HMAC
- `resend_webhook.py` — gestione bounce/complaint (testata da `test_resend_webhook.py`)
- `emailer.py`, `newsletter.py`, `acquisition.py`, `scheduler.py`, `maintenance.py`
- `observability.py` — Sentry (no-op se DSN assente, PII scrub)

## API

Endpoint principali (non esaustivo):
- `GET /health`, `GET /health/deep`, `GET /api/v1/health`
- `POST /auth/...` — login, register, reset password, Google verify
- `POST /genera` — genera i 3 documenti da descrizione
- `GET/POST /api/admin/*` — gated da `X-Admin-Token` (timing-safe compare)
- `POST /webhook/resend` — webhook firmato Svix (bounce + complaint)
- `POST /webhook/stripe` — webhook Stripe con verifica firma HMAC + idempotency

Vedi `main.py` per la lista completa e le firme.

## Security

Politica di divulgazione e misure in campo: [SECURITY.md](SECURITY.md).
In sintesi: HSTS/CSP/X-Frame-Options, rate limiting, CSRF origin check,
bcrypt 12 round, JWT httpOnly, webhook con verifica firma, SQL parametrizzata.

## License

VYNEX is released under the MIT License.

Copyright (c) 2026 Roberto Pizzini.

See [LICENSE](LICENSE) for the full license text.

## Open-source boundary

The VYNEX application code, tests, technical documentation, CI configuration,
security documentation, and deployment documentation in this repository are
released under the MIT License.

Commercial go-to-market materials are maintained separately and are not part
of the open-source distribution.

## Contributing

Vedi [CONTRIBUTING.md](CONTRIBUTING.md) per setup, test e workflow delle PR.
Codice di condotta: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).



- Primo tag semver OSS (`v0.1.0`) con release notes basate su funzionalità reali
- Maggior copertura di test (oggi: 9 unit test offline su webhook Resend)
- Eventuale lockfile con hash (pip-tools) per reproducibility
---

*Zero concorrenti verticali in Italia. Costruito da Roberto Pizzini.*
