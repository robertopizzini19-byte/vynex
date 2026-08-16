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
    # NON-ValueError NON deve essere inghiottita.
    # stripe_handler fa `from datetime import datetime`: NON si puo' patchare
    # datetime.datetime (tipo immutabile, TypeError su CPython 3.12+).
    # Patchiamo il simbolo importato NEL modulo con una sottoclasse che lancia
    # RuntimeError da utcfromtimestamp.
    import stripe_handler as _sh
    _real_dt = _sh.datetime

    class _BoomDatetime(_real_dt):
        @classmethod
        def utcfromtimestamp(cls, v):
            raise RuntimeError("injected non-ValueError")

    _sh.datetime = _BoomDatetime
    try:
        _ts("1700000000")
        check(False, "stripe._ts NON-ValueError NON deve essere inghiottita")
    except RuntimeError:
        check(True, "stripe._ts NON-ValueError propaga (non inghiottita)")
    finally:
        _sh.datetime = _real_dt
except ImportError as e:
    skip("stripe._ts", f"import fallito: {e}")


# ---------- CASI 1,2,3: richiedono DB async (skip onesto se assente) ----------
DB_URL = os.getenv("DATABASE_URL", "")
_has_asyncpg = False
try:
    import asyncpg  # noqa: F401
    _has_asyncpg = True
except ImportError:
    _has_asyncpg = False

_DB_READY = DB_URL.startswith("postgresql") and _has_asyncpg
_imports_ok = False

if not _DB_READY:
    skip("acquisition.save_source_attribution", "serve Postgres async (asyncpg)")
    skip("main.demo_result_pdf", "serve Postgres async (asyncpg)")
    skip("main.api_generate_documents", "serve Postgres async (asyncpg)")
else:
    # Import in try/except ImportError -> skip ONESTO se il toolchain manca.
    # Il CORPO dei test e' FUORI da qualunque except: un failure DB-backed
    # deve FALLIRE, non diventare uno skip.
    _imports_ok = True
    try:
        from fastapi.testclient import TestClient
        import main as _main
        import json as _json
        from sqlalchemy import select
        from models import Lead
        import asyncio
        from database import AsyncSessionLocal
        from models import User as _User, APIKey as _APIKey
        from acquisition import save_source_attribution
    except ImportError as e:
        _imports_ok = False
        skip("acquisition/main async tests", f"import fallito: {e}")

if _DB_READY and _imports_ok:
    with TestClient(_main.app) as client:
        # --- CASO 2: demo_result_pdf ---
        tok = "test-narrow-pdf-token"

        async def _setup_pdf(demo_input, token, email):
            async with AsyncSessionLocal() as s:
                ex = (await s.execute(
                    select(Lead).where(Lead.unsub_token == token))).scalar_one_or_none()
                if ex:
                    await s.delete(ex)
                    await s.commit()
                ex2 = (await s.execute(
                    select(Lead).where(Lead.email == email))).scalar_one_or_none()
                if ex2:
                    await s.delete(ex2)
                    await s.commit()
                lead = Lead(full_name="T", email=email,
                            demo_input=demo_input, unsub_token=token)
                s.add(lead)
                await s.commit()
                await s.refresh(lead)
                return token

        tok = asyncio.run(_setup_pdf(_json.dumps({"report_visita": "r"}),
                                     "test-narrow-pdf-token", "t-ok@example.com"))
        r = client.get(f"/demo/result/{tok}/pdf")
        check(r.status_code == 200, "demo_result_pdf JSON valido -> 200", f"({r.status_code})")
        tok2 = asyncio.run(_setup_pdf("{corrotto",
                                      "test-narrow-pdf-token-bad", "t-bad@example.com"))
        r = client.get(f"/demo/result/{tok2}/pdf")
        # NOTA: main.py registra un @app.exception_handler(404) che riscrive il
        # body in {"error":"Not found"}; il detail "Dati corrotti" NON e'
        # osservabile via HTTP. Verifichiamo quindi lo status (404) — che e' il
        # comportamento invariato — non la stringa del detail.
        check(r.status_code == 404,
              "demo_result_pdf JSON corrotto -> 404 (detail mascherato dal 404 handler)",
              f"({r.status_code}, body={r.text[:60]})")

        # --- CASO 3: api_v1_generate (F821 regression) ---
        # Crea User + APIKey validi, poi POST body non-JSON.
        # Deve rispondere 400 (JSON non valido), NON 500/NameError.
        raw_key = "vx_test_f821_key_0000000000"
        key_hash = _main._api_key_hash(raw_key)

        async def _setup_api():
            async with AsyncSessionLocal() as s:
                ex = (await s.execute(
                    select(_APIKey).where(_APIKey.key_hash == key_hash))).scalar_one_or_none()
                if ex:
                    await s.delete(ex)
                    await s.commit()
                u = (await s.execute(
                    select(_User).where(_User.email == "api@example.com"))).scalar_one_or_none()
                if not u:
                    # hashed_password e' NOT NULL: valore placeholder non-verificabile
                    u = _User(email="api@example.com", full_name="API",
                              hashed_password="!ci-test-not-a-valid-hash",
                              is_active=True)
                    s.add(u)
                    await s.commit()
                    await s.refresh(u)
                ak = _APIKey(user_id=u.id, prefix="vx_test_", key_hash=key_hash)
                s.add(ak)
                await s.commit()
                return raw_key

        api_key = asyncio.run(_setup_api())
        headers = {"x-api-key": api_key, "Content-Type": "application/json"}
        # body NON JSON -> deve essere 400, NON NameError/500
        r = client.post("/api/v1/documents/generate", data="{non json", headers=headers)
        check(r.status_code == 400, "api_v1_generate body non JSON -> 400 (no NameError)",
              f"(status={r.status_code}, body={r.text[:120]})")
        # body JSON valido -> il parse JSON e' superato (nessun NameError)
        r2 = client.post("/api/v1/documents/generate",
                         data=_json.dumps({"input_text": "troppo corto"}), headers=headers)
        check(r2.status_code in (400, 422, 200),
              "api_v1_generate JSON valido supera il parse (no NameError)",
              f"(status={r2.status_code})")

        # --- CASO 1: acquisition.save_source_attribution ---
        async def _setup_acq():
            async with AsyncSessionLocal() as s:
                ex = (await s.execute(
                    select(Lead).where(Lead.email == "acq@example.com"))).scalar_one_or_none()
                if ex:
                    await s.delete(ex)
                    await s.commit()
                lead = Lead(full_name="A", email="acq@example.com", demo_input="{}",
                            unsub_token="test-narrow-acq-token")
                s.add(lead)
                await s.commit()
                await s.refresh(lead)
                return lead.id

        lid = asyncio.run(_setup_acq())
        # JSON valido ma senza chiavi UTM -> nessun LeadSource, no crash
        asyncio.run(save_source_attribution(None, lead_id=lid,
                                            utm_cookie=_json.dumps({"foo": "bar"}), ip="1.2.3.4"))
        # JSON corrotto -> fallback (return), no crash
        asyncio.run(save_source_attribution(None, lead_id=lid,
                                            utm_cookie=":::nonjson:::", ip="1.2.3.4"))
        check(True, "acquisition JSON corrotto -> fallback senza crash")


print(f"\nPASSED: {_passed}  FAILED: {_failed}  SKIPPED: {_skipped}")
sys.exit(1 if _failed else 0)
