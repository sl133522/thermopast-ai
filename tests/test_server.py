"""Testy jednostkowe narzędzi serwera MCP."""

import csv
import json
import os
import unittest
from codecs import BOM_UTF8
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import mock_open, patch

from server.main import (
    _czytaj_json,
    generuj_oferte_csv_lub_pdf,
    mcp,
    sprawdz_dostepnosc_i_czas,
    sprawdz_status_zamowienia,
    szukaj_pasteryzatora,
    wylicz_wycene,
)


class TestDane(unittest.TestCase):
    def test_brak_pliku_i_uszkodzony_json(self) -> None:
        for blad in (FileNotFoundError("TEST-PRYWATNE"), PermissionError("TEST-PRYWATNE")):
            with self.subTest(blad=type(blad)), patch.object(Path, "open", side_effect=blad):
                with self.assertRaisesRegex(ValueError, "^Nie można odczytać danych katalogowych[.]$"):
                    sprawdz_dostepnosc_i_czas("TEST")
        for tekst in ("{", "null", "[{}]", "[]", '[{"id": "TEST-PRYWATNE"}]'):
            with self.subTest(tekst=tekst), patch.object(Path, "open", mock_open(read_data=tekst)):
                with self.assertRaisesRegex(ValueError, "^Nie można odczytać danych katalogowych[.]$"):
                    szukaj_pasteryzatora("rurowy", 1)

    def test_uszkodzone_opcje_i_polityka(self) -> None:
        for plik, dane in (("data/options.json", [{"option_id": "TEST"}]),
                           ("resources/rabaty_b2b.json", {}),
                           ("resources/rabaty_b2b.json", {"warunki": None})):
            with self.subTest(plik=plik), patch.object(
                Path, "open", mock_open(read_data=json.dumps(dane))
            ), self.assertRaisesRegex(ValueError, "danych katalogowych"):
                _czytaj_json(plik, liczby=Decimal)

    def test_ujemny_vat(self) -> None:
        plik = "resources/rabaty_b2b.json"
        polityka = _czytaj_json(plik)
        polityka["warunki"]["vat"] = -0.01
        with patch.object(Path, "open", mock_open(read_data=json.dumps(polityka))):
            with self.assertRaisesRegex(ValueError, "danych katalogowych"):
                _czytaj_json(plik, liczby=Decimal)

    def test_zduplikowany_numer_zamowienia(self) -> None:
        rekord = dict(order_id="TEST", company_name="Demo A", product_id="MODEL",
                      quantity=1, status="Test", order_date="2026-01-01",
                      expected_delivery_date="2026-01-02")
        dane = json.dumps([rekord, rekord | {"company_name": "Demo B"}])
        with patch.dict(os.environ, THERMOPAST_KLIENT="Demo A"), patch.object(
            Path, "open", mock_open(read_data=dane)
        ), self.assertRaisesRegex(ValueError, "danych katalogowych"):
            sprawdz_status_zamowienia("TEST")

    def test_dodatkowe_pole_poza_katalogiem_publicznym(self) -> None:
        produkt = _czytaj_json("data/products.json")[0]
        produkt["prywatne"] = "TEST-PRYWATNE"
        with patch("server.main._produkty", return_value=[produkt]):
            wynik = szukaj_pasteryzatora(produkt["type"], 1)
        self.assertNotIn("prywatne", wynik[0])


class TestArgumentyMCP(unittest.IsolatedAsyncioTestCase):
    async def test_blad_promptu_bez_argumentow_w_odpowiedzi_i_logach(self) -> None:
        dane = {"typ_produktu": "test", "wydajnosc_l_h": "TEST-PRYWATNE", "budzet_pln": "1"}
        with self.assertNoLogs(level="ERROR"), self.assertRaises(ValueError) as blad:
            await mcp.get_prompt("dobor_i_wycena_b2b", dane)
        self.assertNotIn("TEST-PRYWATNE", str(blad.exception))

    async def test_sdk_nie_ujawnia_wartosci_w_bledzie(self) -> None:
        for nazwa, argumenty in (
            ("sprawdz_status_zamowienia", {"nr_zamowienia": ["TEST-PRYWATNE"]}),
            ("wylicz_wycene", {"model_id": "TEST", "opcje": [1], "ilosc": "TEST-PRYWATNE"}),
            ("sprawdz_dostepnosc_i_czas", {"model_id": "X", "extra": "TEST-PRYWATNE"}),
            ("szukaj_pasteryzatora", {"typ": "rurowy", "wydajnosc_l_h": 1, "x": 1}),
        ):
            with self.subTest(nazwa=nazwa), self.assertRaises(ValueError) as blad:
                await mcp.call_tool(nazwa, argumenty)
            self.assertNotIn("TEST-PRYWATNE", str(blad.exception))


class TestOfertaCSV(unittest.TestCase):
    def setUp(self) -> None:
        self.katalog = Path(self.enterContext(TemporaryDirectory()))
        self.dane = {
            "model_id": "PAST-P-1000",
            "opcje": ["OPT-CIP", "OPT-MONTAZ", "OPT-GWAR3"],
            "ilosc": 4,
        }
        # Tylko zapisy kierujemy do katalogu tymczasowego.
        def sciezka(nazwa: str) -> Path:
            return self.katalog / nazwa if nazwa == "outputs" else Path(nazwa)

        self.enterContext(patch("server.main.Path", side_effect=sciezka))

    def test_pelna_oferta_i_zgodnosc_z_kalkulatorem(self) -> None:
        wycena = wylicz_wycene(**self.dane)
        oferta = generuj_oferte_csv_lub_pdf(wycena)
        self.assertEqual(oferta["wycena"], wycena)
        plik = Path(oferta["sciezka"])
        self.assertEqual(plik.parent, self.katalog / "outputs")
        self.assertEqual(plik.name, oferta["numer_oferty"] + ".csv")
        self.assertTrue(plik.read_bytes().startswith(BOM_UTF8))
        with plik.open(encoding="utf-8-sig", newline="") as f:
            pola = dict(csv.reader(f, delimiter=";"))
        self.assertEqual(pola["Numer oferty"], oferta["numer_oferty"])
        date.fromisoformat(pola["Data oferty"])
        self.assertEqual(pola["Rodzaj oferty"], "Wstępna")
        self.assertEqual(pola["Model"], wycena["model_id"])
        self.assertEqual(pola["Liczba urządzeń"], "4")
        self.assertEqual(pola["Opcje na urządzenie"], ", ".join(wycena["opcje"]))
        self.assertEqual(pola["Waluta"], wycena["waluta"])
        self.assertEqual(pola["Netto po rabatach"], wycena["netto"])
        self.assertEqual(pola["VAT"], wycena["vat"])
        self.assertEqual(pola["Brutto"], wycena["brutto"])
        for grupa in ("przed_rabatami", "rabaty"):
            for kwota in wycena[grupa].values():
                self.assertIn(kwota, pola.values())

    def test_podmienione_kwoty_i_rabaty(self) -> None:
        oryginal = wylicz_wycene(**self.dane)
        falszywa = dict(oryginal, netto="0.01", brutto="0.01", waluta="=TEST()",
                        rabaty={"ilosciowy": "999999.00"}, przed_rabatami={})
        oferta = generuj_oferte_csv_lub_pdf(falszywa)
        self.assertEqual(oferta["wycena"], oryginal)
        tekst = Path(oferta["sciezka"]).read_text(encoding="utf-8-sig")
        self.assertIn("Brutto;" + oryginal["brutto"], tekst)
        self.assertNotIn("999999.00", tekst)
        self.assertNotIn("=TEST()", tekst)

    def test_odrzucenie_blednych_danych_i_sciezek(self) -> None:
        for dane in (None, [], {}, "tekst", {"ilosc": 1},
                     self.dane | {"ilosc": True}, self.dane | {"model_id": "X"},
                     self.dane | {"opcje": ["=TEST()"]},
                     self.dane | {"sciezka": "../test.csv"},
                     self.dane | {"format": "pdf"}):
            with self.subTest(dane=dane), self.assertRaises(ValueError):
                generuj_oferte_csv_lub_pdf(dane)
        self.assertFalse(any(self.katalog.iterdir()))

    def test_unikalnosc_i_brak_nadpisania(self) -> None:
        with patch("server.main.uuid4") as identyfikator:
            identyfikator.return_value.hex = "test"
            pierwsza = generuj_oferte_csv_lub_pdf(self.dane)
            plik = Path(pierwsza["sciezka"])
            zawartosc = plik.read_bytes()
            with self.assertRaises(ValueError):
                generuj_oferte_csv_lub_pdf(self.dane)
            self.assertEqual(plik.read_bytes(), zawartosc)
        druga = generuj_oferte_csv_lub_pdf(self.dane)
        self.assertNotEqual(pierwsza["sciezka"], druga["sciezka"])
        self.assertNotEqual(pierwsza["numer_oferty"], druga["numer_oferty"])

    def test_przerwany_zapis_usuwa_niepelna_oferte(self) -> None:
        with patch("server.main.csv.writer") as zapis:
            zapis.return_value.writerow.side_effect = OSError("TEST-PRYWATNE")
            with self.assertRaisesRegex(ValueError, "^Nie udało się zapisać oferty CSV[.]$"):
                generuj_oferte_csv_lub_pdf(self.dane)
        self.assertFalse(any((self.katalog / "outputs").iterdir()))

    def test_blad_zapisu(self) -> None:
        (self.katalog / "outputs").touch()
        with self.assertRaisesRegex(ValueError, "zapisać"):
            generuj_oferte_csv_lub_pdf(self.dane)

    def test_neutralizacja_formul(self) -> None:
        dane = self.dane | {"opcje": []}
        for znak in ("=", "+", "-", "@"):
            model = {"id": " \t" + znak + "TEST()", "price_net_pln": Decimal("12")}
            with self.subTest(znak=znak), patch("server.main._model", return_value=model):
                oferta = generuj_oferte_csv_lub_pdf(dane)
                with Path(oferta["sciezka"]).open(encoding="utf-8-sig", newline="") as f:
                    pola = dict(csv.reader(f, delimiter=";"))
                self.assertEqual(pola["Model"], "'" + model["id"])
                self.assertEqual(pola["Opcje na urządzenie"], "Brak")


class TestDobor(unittest.TestCase):
    def test_minimum_wlacznie_i_typ(self) -> None:
        for typ in ("płytowy", "plytowy", " PŁYTOWY ", "PLYTOWY"):
            with self.subTest(typ=typ):
                wyniki = szukaj_pasteryzatora(typ, 5000)
                self.assertCountEqual(
                    [p["id"] for p in wyniki], ["PAST-P-5000", "PAST-P-10000"]
                )

    def test_pozostale_typy(self) -> None:
        for typ, model in (("rurowy", "PAST-R-8000"), ("tunelowy", "PAST-T-10000")):
            with self.subTest(typ=typ):
                self.assertEqual([p["id"] for p in szukaj_pasteryzatora(typ, 8000)], [model])

    def test_powyzej_maksimum(self) -> None:
        self.assertEqual(szukaj_pasteryzatora("rurowy", 8001), [])

    def test_bledny_typ(self) -> None:
        for typ in ("", " ", "parowy", None, 1):
            with self.subTest(typ=typ), self.assertRaises(ValueError):
                szukaj_pasteryzatora(typ, 1000)

    def test_bledna_wydajnosc(self) -> None:
        for wartosc in (0, -1, True, 1.5, "1000", None):
            with self.subTest(wartosc=wartosc), self.assertRaises(ValueError):
                szukaj_pasteryzatora("rurowy", wartosc)


class TestDostepnosc(unittest.TestCase):
    def test_stan_i_czas(self) -> None:
        for model, stan, dni in (("PAST-P-1000", 3, 5), ("PAST-R-3000", 0, 28)):
            with self.subTest(model=model):
                self.assertEqual(
                    sprawdz_dostepnosc_i_czas(model),
                    {"model_id": model, "stock_qty": stan, "lead_time_days": dni},
                )

    def test_nieznany_model(self) -> None:
        with self.assertRaisesRegex(ValueError, "Nieznany"):
            sprawdz_dostepnosc_i_czas("PAST-X-999")

    def test_bledny_id(self) -> None:
        for model in ("", "  ", None, 42):
            with self.subTest(model=model), self.assertRaises(ValueError):
                sprawdz_dostepnosc_i_czas(model)


class TestStatusZamowienia(unittest.TestCase):
    def setUp(self) -> None:
        env = patch.dict(os.environ, THERMOPAST_KLIENT="Demo A")
        env.start()
        self.addCleanup(env.stop)
        self.wynik = {
            "order_id": "TEST-1",
            "product_id": "MODEL-1",
            "quantity": 2,
            "status": "Produkcja",
            "order_date": "2026-11-01",
            "expected_delivery_date": "2026-12-01",
        }
        dane = [
            dict(self.wynik, company_name="Demo A", prywatne="ukryte"),
            dict(self.wynik, order_id="TEST-2", company_name="Demo B"),
        ]
        odczyt = patch("server.main._czytaj_json", return_value=dane)
        self.odczyt = odczyt.start()
        self.addCleanup(odczyt.stop)

    def test_wlasne_zamowienie_tylko_dozwolone_pola(self) -> None:
        self.assertEqual(sprawdz_status_zamowienia("TEST-1"), self.wynik)
        self.odczyt.assert_called_once_with("data/orders.json")

    def test_cudze_i_nieznane_zamowienie(self) -> None:
        for numer in ("TEST-2", "TEST-3"):
            with self.subTest(numer=numer), self.assertRaisesRegex(
                ValueError, "^Brak dostępu do zamówienia[.]$"
            ):
                sprawdz_status_zamowienia(numer)

    def test_brak_tozsamosci(self) -> None:
        os.environ.pop("THERMOPAST_KLIENT")
        with self.assertRaisesRegex(ValueError, "Brak dostępu"):
            sprawdz_status_zamowienia("TEST-1")
        self.odczyt.assert_not_called()

    def test_dokladne_dopasowanie_klienta(self) -> None:
        for nazwa in ("", " ", "demo a", "Demo A ", "Demo"):
            os.environ["THERMOPAST_KLIENT"] = nazwa
            with self.subTest(nazwa=nazwa), self.assertRaises(ValueError):
                sprawdz_status_zamowienia("TEST-1")

    def test_bledny_numer(self) -> None:
        for numer in ("", "   ", None, 1, True, [], {}):
            with self.subTest(numer=numer), self.assertRaises(ValueError):
                sprawdz_status_zamowienia(numer)
        self.odczyt.assert_not_called()


class TestWycena(unittest.TestCase):
    def test_powtarzalnosc_i_kolejnosc_opcji(self) -> None:
        wynik = wylicz_wycene(self.model, self.opcje, 3)
        self.assertEqual(wynik, wylicz_wycene(self.model, self.opcje, 3))
        odwrotnie = wylicz_wycene(self.model, self.opcje[::-1], 3)
        self.assertEqual(wynik, odwrotnie | {"opcje": self.opcje})
    def setUp(self) -> None:
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("THERMOPAST_STALY_KLIENT", None)
        self.model = "PAST-P-1000"
        self.opcje = ["OPT-CIP", "OPT-MONTAZ", "OPT-GWAR3"]

    def test_progi_ilosciowe_bez_opcji(self) -> None:
        for ilosc, rabat in [(1, "0.00"), (2, "8500.00"), (3, "12750.00"),
                             (4, "34000.00"), (5, "42500.00")]:
            with self.subTest(ilosc=ilosc):
                wynik = wylicz_wycene(self.model, [], ilosc)
                self.assertEqual(wynik["rabaty"]["ilosciowy"], rabat)
                self.assertEqual(wynik["rabaty"]["staly_klient"], "0.00")
                self.assertEqual(wynik["przed_rabatami"]["opcje_netto"], "0.00")

    def test_montaz_za_sztuke(self) -> None:
        wynik = wylicz_wycene(self.model, ["OPT-MONTAZ"], 3)
        self.assertEqual(wynik["przed_rabatami"]["opcje_netto"], "54000.00")
        self.assertEqual(wynik["netto"], "296250.00")

    def test_prog_pakietu_roznych_opcji(self) -> None:
        for opcje, rabat in [(self.opcje[:2], "0.00"), (self.opcje, "12200.00")]:
            with self.subTest(opcje=opcje):
                wynik = wylicz_wycene(self.model, opcje, 2)
                self.assertEqual(wynik["rabaty"]["pakiet_opcji"], rabat)

    def test_pelna_wycena_stalego_klienta(self) -> None:
        os.environ["THERMOPAST_STALY_KLIENT"] = "1"
        wynik = wylicz_wycene(self.model, self.opcje, 4)
        self.assertEqual(wynik, {
            "model_id": self.model,
            "ilosc": 4,
            "opcje": self.opcje,
            "przed_rabatami": {
                "cena_jednostkowa_netto": "85000.00",
                "urzadzenia_netto": "340000.00",
                "opcje_netto": "244000.00",
            },
            "rabaty": {
                "ilosciowy": "34000.00",
                "staly_klient": "10200.00",
                "pakiet_opcji": "24400.00",
            },
            "netto": "515400.00",
            "vat": "118542.00",
            "brutto": "633942.00",
            "waluta": "PLN",
        })

    def test_niepotwierdzony_bonus(self) -> None:
        os.environ["THERMOPAST_STALY_KLIENT"] = "true"
        self.assertEqual(wylicz_wycene(self.model, [], 1)["rabaty"]["staly_klient"], "0.00")

    def test_limit_po_zmianie_polityki(self) -> None:
        from server.main import _czytaj_json

        def zmien_limit(sciezka: str, **kwargs) -> object:
            dane = _czytaj_json(sciezka, **kwargs)
            if sciezka.endswith("rabaty_b2b.json"):
                dane["warunki"]["maksymalny_rabat_bez_zgody_dyrektora"] = Decimal("0.11")
            return dane

        os.environ["THERMOPAST_STALY_KLIENT"] = "1"
        with patch("server.main._czytaj_json", side_effect=zmien_limit):
            rabaty = wylicz_wycene(self.model, self.opcje, 4)["rabaty"]
        self.assertEqual(rabaty["staly_klient"], "3400.00")
        self.assertEqual(rabaty["pakiet_opcji"], "24400.00")

    def test_pol_grosza_rabatu_i_vat(self) -> None:
        with patch("server.main._model", return_value={"id": self.model,
                                                       "price_net_pln": Decimal("0.05")}):
            wynik = wylicz_wycene(self.model, [], 2)
            self.assertEqual(wynik["rabaty"]["ilosciowy"], "0.01")
            self.assertEqual(wynik["netto"], "0.09")
        with patch("server.main._model", return_value={"id": self.model,
                                                       "price_net_pln": Decimal("0.50")}):
            wynik = wylicz_wycene(self.model, [], 1)
            self.assertEqual(wynik["vat"], "0.12")
            self.assertEqual(wynik["brutto"], "0.62")

    def test_bledne_parametry(self) -> None:
        for model in (None, 42, " ", "PAST-X-999"):
            with self.subTest(model=model), self.assertRaises(ValueError):
                wylicz_wycene(model, [], 1)
        for opcje in (None, "OPT-CIP", [42], [""], ["OPT-X"], ["OPT-CIP"] * 2):
            with self.subTest(opcje=opcje), self.assertRaises(ValueError):
                wylicz_wycene(self.model, opcje, 1)
        for ilosc in (0, -1, True, 2.5, "2", None):
            with self.subTest(ilosc=ilosc), self.assertRaises(ValueError):
                wylicz_wycene(self.model, [], ilosc)
