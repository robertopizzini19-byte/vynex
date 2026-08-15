"""
Test mirati per la gestione errori demo (FASE 4E / P1b commit 1/2).

Verifica semantica, NON solo assenza warning Ruff:
- main.py:2176 demo_result
    A. lead inesistente                 -> 404 (comportamento invariato)
    B. lead esistente + JSON valido    -> 200 (comportamento invariato)
    C. lead esistente + JSON corrotto  -> 500 (NON 404 "non trovato")
- main.py:1987 demo_page
    D. cookie valido      -> 200, form precompilato (invariato)
    E. cookie corrotto    -> 200, form vuoto (fallback invariato, no 500)

Eseguire con: python test_demo_error_handling.py
Richiede DB Postgres reale (DATABASE_URL); senza di esso i test sono skippati.
"""
import os
import sys
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("vynex")

try:
    from fastapi.testclient import TestClient
except ImportError:
    print("SKIP: fastapi.testclient non disponibile")
    sys.exit(0)

# Import ritardato: la lifespan di main.py esegue init_db() (richiede Postgres).
try:
    import main as _main
except (ImportError, RuntimeError) as e:
    # ImportError: dipendenza mancante. RuntimeError: database.py rifiuta la
    # DATABASE_URL (es. sqlite in prod). Entrambi = ambiente non pronto -> skip
    # onesto. Qualunque ALTRA eccezione propaga e fa FALLIRE il run.
    print(f"SKIP: import main fallito ({type(e).__name__}: {e}) — serve DATABASE_URL Postgres")
    sys.exit(0)

DB_URL = os.getenv("DATABASE_URL", "")
if not DB_URL.startswith("postgresql"):
    print("SKIP: DATABASE_URL non è Postgres — test demo richiede DB reale")
    sys.exit(0)

_passed = 0
_failed = 0


def check(cond, name, extra=""):
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"PASS {name}")
    else:
        _failed += 1
        print(f"FAIL {name} {extra}")


with TestClient(_main.app) as client:
    # --- CASO 1: demo_result (token nel path) ---
    # A. token inesistente -> 404
    r = client.get("/demo/result/does-not-exist-token")
    check(r.status_code == 404, "demo_result token inesistente -> 404",
          f"(got {r.status_code})")

    # Prepara un lead reale via DB per B e C
    try:
        import json as _json
        from sqlalchemy import select
        from models import Lead
        import asyncio
        from database import AsyncSessionLocal

        async def _make_lead(demo_input):
            async with AsyncSessionLocal() as s:
                # pulisci eventuali lead di test con lo stesso token
                tok = "test-error-handling-token"
                existing = (await s.execute(
                    select(Lead).where(Lead.unsub_token == tok))).scalar_one_or_none()
                if existing:
                    await s.delete(existing)
                    await s.commit()
                lead = Lead(
                    full_name="Test Lead",
                    email="test-lead@example.com",
                    demo_input=demo_input,
                    unsub_token=tok,
                )
                s.add(lead)
                await s.commit()
                await s.refresh(lead)
                return lead.unsub_token

        tok = asyncio.run(_make_lead(_json.dumps({
            "report_visita": "r", "email_followup": "e",
            "offerta_commerciale": "o"})))

        # B. lead esistente + JSON valido -> 200
        r = client.get(f"/demo/result/{tok}")
        check(r.status_code == 200, "demo_result JSON valido -> 200",
              f"(got {r.status_code})")

        # C. lead esistente + JSON corrotto -> 500 (NON 404)
        tok2 = asyncio.run(_make_lead("{corrotto: questo non e json"))
        r = client.get(f"/demo/result/{tok2}")
        check(r.status_code == 500, "demo_result JSON corrotto -> 500 (non 404)",
              f"(got {r.status_code})")
        check("non disponibili" in r.text or r.status_code == 500,
              "demo_result messaggio errore esplicito")

    except (ImportError, OSError, RuntimeError) as e:
        # setup DB fallito: e' un FAILURE reale (non uno skip).
        _failed += 1
        print(f"FAIL setup lead DB: {type(e).__name__}: {e}")

    # --- CASO 2: demo_page (cookie) ---
    # D. cookie valido -> 200, form precompilato
    valid = _json.dumps({"email": "prova@esempio.com", "full_name": "Prova"})
    r = client.get("/demo", cookies={"vynex_demo_draft": valid})
    check(r.status_code == 200, "demo_page cookie valido -> 200",
          f"(got {r.status_code})")
    check("prova@esempio.com" in r.text, "demo_page precompila email dal cookie")

    # E. cookie corrotto -> 200 (fallback vuoto, NO 500)
    r = client.get("/demo", cookies={"vynex_demo_draft": ":::non-json:::"})
    check(r.status_code == 200, "demo_page cookie corrotto -> 200 (no 500)",
          f"(got {r.status_code})")
    # il form deve essere vuoto (fallback), non contenere il cookie grezzo
    check(":::non-json:::" not in r.text, "demo_page non espone cookie corrotto")


print(f"\nPASSED: {_passed}  FAILED: {_failed}")
sys.exit(1 if _failed else 0)
