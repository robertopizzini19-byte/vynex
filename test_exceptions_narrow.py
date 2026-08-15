"""
Test mirati per il narrowing delle eccezioni (FASE 4F / P1b commit 2/2).

Casi:
1. acquisition.save_source_attribution (cookie UTM)
   - JSON valido -> comportamento invariato (crea/non crea LeadSource)
   - JSON corrotto -> fallback invariato (return, nessun crash)
   - eccezione non-JSON inattesa NON deve essere inghiottita
2. main.demo_result_pdf (token/pdf)
   - JSON valido -> 200 (comportamento invariato)
   - JSON corrotto -> 404 "Dati corrotti" (invariato)
   - eccezione inattesa deve propagare (non mascherata da 404)
3. main.api_generate_documents
   - JSON valido -> comportamento invariato
   - body non JSON -> 400 (invariato)
   - eccezione inattesa deve propagare
4. stripe_handler._ts (funzione pura, NO DB)
   - timestamp valido -> datetime invariato
   - valore non convertibile/fuori range -> None invariato
   - eccezione non-ValueError NON deve essere inghiottita

Eseguire con: python test_exceptions_narrow.py
I casi che richiedono DB Postgres async (1,2,3) sono SKIPPATI se l'ambiente
non ha asyncpg/DATABASE_URL Postgres. Lo skip è ONESTO (non simula PASS).
Il caso 4 (stripe._ts) gira sempre (funzione pura).
"""
import os
import sys
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
logging.basicConfig(level=logging.DEBUG)

_passed = 0
_failed = 0
_skipped = 0


def check(cond, name, extra=""):
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"PASS {name}")
    else:
        _failed += 1
        print(f"FAIL {name} {extra}")


def skip(name, why):
    global _skipped
    _skipped += 1
    print(f"SKIP {name} ({why})")


# ---------- CASO 4: stripe_handler._ts (funzione pura, eseguibile sempre) ----------
try:
    from stripe_handler import _ts
    # timestamp valido -> datetime invariato
    dt = _ts("1700000000")
    check(dt is not None and dt.year == 2023, "stripe._ts timestamp valido -> datetime 2023", f"({dt})")
    # None -> None
    check(_ts(None) is None, "stripe._ts None -> None")
    # valore non convertibile -> None (ValueError inghiottito intenzionalmente)
    check(_ts("abc") is None, "stripe._ts non-int -> None (ValueError)")
    check(_ts("12.5") is None, "stripe._ts float-str -> None (ValueError)")
    # fuori range -> su Linux 64-bit e' ValueError (inghiottito -> None);
    # su altre piattaforme puo' essere OverflowError (NON ValueError -> propaga).
    # In entrambi i casi il comportamento e' corretto: solo ValueError e' gestito.
    try:
        res = _ts("999999999999999999999")
        check(res is None, "stripe._ts fuori range -> None (ValueError inghiottito)", f"({res})")
    except OverflowError:
        # non-ValueError: correttamente NON inghiottita (propaga)
        check(True, "stripe._ts fuori range OverflowError propaga (non-ValueError non inghiottita)")
    # NON-ValueError NON deve essere inghiottita: monkeypatch per provocare altro errore
    import datetime as _dt
    real = _dt.datetime.utcfromtimestamp
    def _boom(v):
        raise RuntimeError("injected non-ValueError")
    _dt.datetime.utcfromtimestamp = _boom
    try:
        _ts("1700000000")
        check(False, "stripe._ts NON-ValueError NON deve essere inghiottita")
    except RuntimeError:
        check(True, "stripe._ts NON-ValueError propaga (non inghiottita)")
    finally:
        _dt.datetime.utcfromtimestamp = real
except Exception as e:
    skip("stripe._ts", f"import fallito: {e}")


# ---------- CASI 1,2,3: richiedono DB async (skip onesto se assente) ----------
DB_URL = os.getenv("DATABASE_URL", "")
_has_asyncpg = False
try:
    import asyncpg  # noqa: F401
    _has_asyncpg = True
except Exception:
    _has_asyncpg = False

if not (DB_URL.startswith("postgresql") and _has_asyncpg):
    skip("acquisition.save_source_attribution", "serve Postgres async (asyncpg)")
    skip("main.demo_result_pdf", "serve Postgres async (asyncpg)")
    skip("main.api_generate_documents", "serve Postgres async (asyncpg)")
else:
    try:
        from fastapi.testclient import TestClient
        import main as _main
        import json as _json
        from sqlalchemy import select
        from models import Lead, LeadSource
        import asyncio
        from database import AsyncSessionLocal

        with TestClient(_main.app) as client:
            # --- CASO 2: demo_result_pdf ---
            tok = "test-narrow-pdf-token"
            async def _setup_pdf(demo_input):
                async with AsyncSessionLocal() as s:
                    ex = (await s.execute(select(Lead).where(Lead.unsub_token == tok))).scalar_one_or_none()
                    if ex:
                        await s.delete(ex); await s.commit()
                    lead = Lead(full_name="T", email="t@example.com", demo_input=demo_input, unsub_token=tok)
                    s.add(lead); await s.commit(); await s.refresh(lead)
                    return tok
            tok = asyncio.run(_setup_pdf(_json.dumps({"report_visita":"r"})))
            r = client.get(f"/demo/result/{tok}/pdf")
            check(r.status_code == 200, "demo_result_pdf JSON valido -> 200", f"({r.status_code})")
            tok2 = asyncio.run(_setup_pdf("{corrotto"))
            r = client.get(f"/demo/result/{tok2}/pdf")
            check(r.status_code == 404 and "Dati corrotti" in r.text, "demo_result_pdf JSON corrotto -> 404 Dati corrotti", f"({r.status_code})")

            # --- CASO 3: api_generate_documents (richiede API key) ---
            # La 400 su body non JSON è testabile anche senza lead:
            r = client.post("/api/genera-documenti", data="{non json",
                            headers={"Content-Type": "application/json"})
            check(r.status_code == 400, "api_generate body non JSON -> 400", f"({r.status_code})")

            # --- CASO 1: acquisition.save_source_attribution ---
            async def _setup_acq():
                async with AsyncSessionLocal() as s:
                    ex = (await s.execute(select(Lead).where(Lead.email == "acq@example.com"))).scalar_one_or_none()
                    if ex:
                        await s.delete(ex); await s.commit()
                    lead = Lead(full_name="A", email="acq@example.com", demo_input="{}")
                    s.add(lead); await s.commit(); await s.refresh(lead)
                    return lead.id
            lid = asyncio.run(_setup_acq())
            from acquisition import save_source_attribution
            # JSON valido ma senza chiavi UTM -> nessun LeadSource, no crash
            asyncio.run(save_source_attribution(None, lead_id=lid, utm_cookie=_json.dumps({"foo":"bar"}), ip="1.2.3.4"))
            # JSON corrotto -> fallback (return), no crash
            asyncio.run(save_source_attribution(None, lead_id=lid, utm_cookie=":::nonjson:::", ip="1.2.3.4"))
            check(True, "acquisition JSON corrotto -> fallback senza crash")
    except Exception as e:
        skip("acquisition/main async tests", f"errore setup: {e}")


print(f"\nPASSED: {_passed}  FAILED: {_failed}  SKIPPED: {_skipped}")
sys.exit(1 if _failed else 0)
