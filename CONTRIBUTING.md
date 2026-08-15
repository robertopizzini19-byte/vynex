# Contributing to VYNEX

Grazie per il interesse nel contribuire a VYNEX. Questo documento descrive come
lavorare sul repository in modo sicuro e riproducibile.

> **Stato LICENSE:** il repository **non ha ancora una LICENSE**. La decisione
> sulla licenza (e sul copyright holder) è pendente. Finché non viene aggiunta
> una `LICENSE`, i contributi sono accettati con la premessa che il codice resti
> di proprietà dell'autore originario fino a nuova comunicazione. Non fare
> assunzioni sulla licenza futura.

## Come iniziare

```bash
pip install -r requirements.txt
cp .env.example .env    # aggiungi ANTHROPIC_API_KEY, Stripe, Resend
uvicorn main:app --reload
```

## Test

- **Unit test (offline, nessun servizio esterno):**
  ```bash
  DATABASE_URL="sqlite+aiosqlite:///./vynex_webhook_test.db" python test_resend_webhook.py
  ```
  Copertura attuale: 9 test sul webhook Resend (firma, replay, bounce, complaint,
  idempotenza). Tutti passano offline.

- **E2E (`tests_e2e.py`):** richiede un `ANTHROPIC_API_KEY` reale e gira contro
  l'app locale. In CI è un **gate reale** quando il segreto è presente; se assente
  si auto-salta onestamente (non "passa" su un risultato fasullo). Per eseguirlo
  in locale servono le stesse env del `.env` di produzione (Anthropic/Stripe).

- **Syntax / import check:** `python -m py_compile $(git ls-files '*.py')` e
  `python -c "import main"`.

## Workflow delle PR

1. Fork / branch dal `main`: `git checkout -b fix/breve-descrizione`.
2. Mantieni il cambiamento **minimo e mirato**; non mescolare refactor e fix.
3. Aggiungi o aggiorna i test pertinenti.
4. Usa il template PR (`.github/PULL_REQUEST_TEMPLATE.md`): riempi Summary,
   Motivation, Tests, Breaking changes, Security implications.
5. Il CI deve passare (syntax, import, unit). L'E2E passa se hai configurato i
   segreti reali; altrimenti si auto-salta.
6. Non forzare il merge su `main`: `main` sarà protetto (required review + CI
   verde) una volta completato l'hardening OSS.

## GitHub Actions: pinning a SHA immutabile

Le action sono pinnate a **commit SHA**, non a tag mobili:

```yaml
- uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
```

**Quando Dependabot propone un update** (es. `actions/checkout` da `v4` a `v5`):
1. Il PR di Dependabot aggiorna il commento al tag (es. `# v5`) ma **non** lo SHA.
2. Tu devi risolvere lo SHA reale e aggiornare la riga:
   ```bash
   gh api repos/actions/checkout/commits/v5 --jq .sha
   ```
   poi sostituisci lo SHA nel file e aggiorna il commento `# v5`.
3. Verifica che lo SHA risolto corrisponda davvero alla versione dichiarata prima
   di mergiare. Un tag mobile senza SHA reale ripristina la superficie di
   supply-chain attack.

Mantieni sempre `permissions: contents: read` (o il minimo necessario) in cima al
workflow e per-job.

## Sicurezza

Scopri una vulnerabilità? Vedi [SECURITY.md](SECURITY.md) — **non** aprire issue
pubbliche.

## Codice di condotta

Comportati secondo il [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
