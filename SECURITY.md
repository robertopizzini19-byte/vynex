# Security Policy

## Reporting a Vulnerability

Se trovi una vulnerabilità in VYNEX, **non aprire una issue pubblica**.

Invia un'email a **ciao@vynex.it** con oggetto `[SECURITY]` includendo:

- Descrizione della vulnerabilità
- Passi per riprodurla
- Impatto stimato
- Il tuo nome/handle (per riconoscerti nel changelog se vuoi)

Riceverai conferma entro **48 ore lavorative**. Le patch vengono rilasciate entro 7 giorni per vulnerabilità critiche, 30 giorni per le altre.

## Supported Versions

Solo `main` branch riceve patch di sicurezza. VYNEX è un SaaS single-tenant hosted: tutti gli utenti sono sempre sulla versione corrente.

> **Stato pre-release / OSS:** il repository non ha ancora tag o release pubbliche
> (decisione LICENSE pendente). Fino al primo tag `v0.1.0`, "versione supportata"
> coincide con l'ultimo commit su `main`.

## Security Measures Already in Place

- HSTS + CSP strict + X-Frame-Options DENY + X-Content-Type-Options nosniff
- Rate limiting su auth, registrazione, generazione
- CSRF protection via Origin/Referer check + SameSite=Lax cookies
- Password hash: bcrypt (12 rounds)
- JWT cookie-based httpOnly + Secure in produzione
- Webhook Stripe con HMAC signature verification + idempotency
- Account lockout dopo 5 login falliti
- Admin endpoints bearer token (timing-safe compare)
- Tracking HMAC-signed (no enumeration)
- SQL injection: parameterized queries via SQLAlchemy (zero raw SQL utente-fed)
- GDPR: export (art. 15), delete (art. 17), portability (art. 20)

## CI / Supply-chain Security

- GitHub Actions pinnate a commit SHA immutabile (`actions/checkout`,
  `actions/setup-python`, `github/codeql-action`)
- Workflow con `permissions: contents: read` minimo + `security-events: write`
  solo per il job CodeQL
- CodeQL (SAST, Python) su push/PR/schedule settimanale
- Dependabot attivo (pip weekly, github-actions monthly)
- CI realmente gating: syntax check, import check, unit test webhook, E2E
  (gate reale quando è presente una `ANTHROPIC_API_KEY` reale)

## Acknowledgments

Ringraziamo chi segnala responsabilmente le vulnerabilità. I nomi (previo
consenso) saranno elencati qui e nel changelog alla prossima release.
