"""
Test mirati per la semantica timezone (FASE 4C / P1a).

Verifica che LinkedInCarouselGenerator usi UTC per il timestamp del documento,
coerente con la convenzione progetto VYNEX (tutti i timestamp sono naive UTC
via datetime.utcnow()), e NON il fuso orario locale del server.

Eseguire con: python test_timezone_semantics.py
"""
import sys
import os
from datetime import datetime, timezone

# previene import circolari / side-effect del package
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from carousel_pdf_generator import LinkedInCarouselGenerator


def test_carousel_timestamp_is_utc_naive():
    gen = LinkedInCarouselGenerator(
        report_visita="Cliente: Test SRL",
        email_followup="",
        offerta_commerciale="CONDIZIONI PROPOSTE:\nn/a",
        nome_agente="Mario Rossi",
    )
    ts = gen.timestamp
    # formato atteso gg.mm.aaaa
    try:
        datetime.strptime(ts, "%d.%m.%Y")
    except ValueError:
        raise AssertionError(f"timestamp non nel formato gg.mm.aaaa: {ts!r}")
    # deve coincidere con la data UTC corrente, NON con quella locale se divergono
    # must equal the current UTC date string, not the server-local date if they differ
    utc_today = datetime.now(timezone.utc).strftime("%d.%m.%Y")
    assert ts == utc_today, (
        f"timestamp={ts!r} != UTC atteso={utc_today!r}; "
        f"il codice usa ancora il fuso locale del server"
    )
    # NON deve dipendere da timezone.localtime (controllo esplicito del valore)
    # datetime.now(timezone.utc).astimezone() = "adesso" nel fuso locale del
    # server, timezone-aware (stesso istante, stessa data locale di
    # datetime.now(), ma senza il naive-datetime warning DTZ005).
    local_today = datetime.now(timezone.utc).astimezone().strftime("%d.%m.%Y")
    if local_today != utc_today:
        # se locale e UTC divergono, il test garantisce che abbiamo preso UTC
        assert ts == utc_today and ts != local_today
    print(f"PASS test_carousel_timestamp_is_utc_naive (ts={ts}, utc={utc_today})")


def test_carousel_timestamp_stable_format():
    g1 = LinkedInCarouselGenerator("c", "", "o", "a")
    g2 = LinkedInCarouselGenerator("c", "", "o", "a")
    assert g1.timestamp == g2.timestamp
    print("PASS test_carousel_timestamp_stable_format")


if __name__ == "__main__":
    passed = 0
    failed = 0
    for fn in (test_carousel_timestamp_is_utc_naive, test_carousel_timestamp_stable_format):
        try:
            fn()
            passed += 1
        except AssertionError as e:
            failed += 1
            print(f"FAIL {fn.__name__}: {e}")
    print(f"\nPASSED: {passed}  FAILED: {failed}")
    sys.exit(1 if failed else 0)
