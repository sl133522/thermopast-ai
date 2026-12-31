"""Lokalny serwer MCP projektu ThermoPast AI."""

import csv
import json
import os
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import GetPromptResult, PromptMessage
from pydantic import StrictInt, StrictStr

from data.mcp_content import register_prompts, register_resources


class _BladNarzedzia(ValueError):
    """Komunikat bez danych wejściowych, bezpieczny do pokazania klientowi."""


class Serwer(FastMCP):
    """Sprawdza argumenty narzędzi przed automatyczną konwersją w SDK."""

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Odrzuć nadmiarowe pola i opcje przesłane jako tekst JSON."""
        if name == "szukaj_pasteryzatora" and arguments.keys() != {
            "typ", "wydajnosc_l_h"
        }:
            raise ValueError("Podaj wyłącznie typ i wydajnosc_l_h.")
        if name == "sprawdz_dostepnosc_i_czas" and arguments.keys() != {"model_id"}:
            raise ValueError("Podaj wyłącznie model_id.")
        if name == "generuj_oferte_csv_lub_pdf":
            if arguments.keys() != {"dane_wyceny"} or not isinstance(
                arguments["dane_wyceny"], dict
            ):
                raise ValueError("Podaj wyłącznie obiekt dane_wyceny.")
        if name == "sprawdz_status_zamowienia" and arguments.keys() != {"nr_zamowienia"}:
            raise ValueError("Podaj wyłącznie nr_zamowienia.")
        if name == "wylicz_wycene":
            if arguments.keys() != {"model_id", "opcje", "ilosc"}:
                raise ValueError("Wycena wymaga wyłącznie model_id, opcje i ilosc.")
            if not isinstance(arguments["opcje"], list):
                raise ValueError("Opcje muszą być listą identyfikatorów.")
        try:
            return await super().call_tool(name, arguments)
        except ToolError as exc:
            # SDK dołącza do błędów walidacji oryginalną wartość argumentu.
            if isinstance(exc.__cause__, _BladNarzedzia):
                raise ValueError(str(exc.__cause__)) from None
            raise ValueError("Sprawdź parametry wywołania narzędzia.") from None

    async def get_prompt(
        self, name: str, arguments: dict[str, Any] | None = None
    ) -> GetPromptResult:
        """Renderuj bez logowania argumentów przez obsługę wyjątków FastMCP."""
        prompt = self._prompt_manager.get_prompt(name)
        if prompt is None:
            raise ValueError("Nieznany prompt.")
        try:
            messages = await prompt.render(arguments, context=self.get_context())
            return GetPromptResult(
                description=prompt.description,
                messages=[PromptMessage(role=m.role, content=m.content) for m in messages],
            )
        except ValueError:
            raise ValueError("Sprawdź parametry promptu.") from None


mcp = Serwer("ThermoPast AI")
register_resources(mcp)
register_prompts(mcp)


def _sprawdz_polityke(dane: dict) -> None:
    progi = dane["rabaty_ilosciowe"]
    dodatkowe = dane["rabaty_dodatkowe"]
    warunki = dane["warunki"]
    granice = [int(k.split("_")[0]) for k in progi]
    minimum = dodatkowe["pakiet_opcji_min_ilosc"]
    if min(granice) != 1 or len(set(granice)) != len(granice):
        raise ValueError
    if type(minimum) is not int or minimum < 1 or warunki["waluta"] != "PLN":
        raise ValueError
    for stawka in (
        *progi.values(), dodatkowe["staly_klient_bonus"],
        dodatkowe["pakiet_opcji_rabat"], warunki["vat"],
        warunki["maksymalny_rabat_bez_zgody_dyrektora"],
    ):
        if type(stawka) not in (int, float, Decimal) or not 0 <= stawka <= 1:
            raise ValueError


def _sprawdz_rekordy(sciezka: str, dane: list[dict]) -> None:
    klucz, teksty, liczby = {
        "data/products.json": (
            "id", ("name", "type", "certifications", "recommended_for"),
            ("capacity_l_h", "stock_qty", "lead_time_days"),
        ),
        "data/options.json": ("option_id", ("name", "description"), ()),
        "data/orders.json": (
            "order_id", ("company_name", "product_id", "status", "order_date",
                         "expected_delivery_date"), ("quantity",),
        ),
    }[sciezka]
    if not isinstance(dane, list) or (not dane and klucz == "id"):
        raise ValueError
    identyfikatory = set()
    for rekord in dane:
        for pole in (klucz, *teksty):
            if not isinstance(rekord[pole], str) or not rekord[pole].strip():
                raise ValueError
        if rekord[klucz] in identyfikatory:
            raise ValueError
        identyfikatory.add(rekord[klucz])
        for pole in liczby:
            if type(rekord[pole]) is not int or rekord[pole] < 0:
                raise ValueError
        if klucz != "order_id":
            cena = rekord["price_net_pln"]
            if type(cena) not in (int, float, Decimal) or not 0 <= cena < float("inf"):
                raise ValueError


def _czytaj_json(sciezka: str, *, liczby: type = float) -> Any:
    try:
        with Path(sciezka).open(encoding="utf-8") as plik:
            dane = json.load(plik, parse_float=liczby)
        if sciezka == "resources/rabaty_b2b.json":
            _sprawdz_polityke(dane)
        else:
            _sprawdz_rekordy(sciezka, dane)
        return dane
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        raise _BladNarzedzia("Nie można odczytać danych katalogowych.") from None


def _produkty() -> list[dict]:
    return _czytaj_json("data/products.json")


def _model(model_id: str) -> dict:
    if not isinstance(model_id, str) or not model_id.strip():
        raise _BladNarzedzia("Podaj identyfikator modelu.")
    model_id = model_id.strip()
    for produkt in _czytaj_json("data/products.json", liczby=Decimal):
        if produkt["id"] == model_id:
            return produkt
    raise _BladNarzedzia("Nieznany identyfikator modelu.")


@mcp.tool()
def szukaj_pasteryzatora(typ: str, wydajnosc_l_h: StrictInt) -> list[dict]:
    """Zwróć modele wskazanego typu o wydajności co najmniej wydajnosc_l_h w l/h."""
    if not isinstance(typ, str):
        raise _BladNarzedzia("Typ pasteryzatora musi być tekstem.")
    typ = typ.strip().casefold().replace("ł", "l")
    if typ not in ("plytowy", "rurowy", "tunelowy"):
        raise _BladNarzedzia("Wybierz typ płytowy, rurowy lub tunelowy.")
    if type(wydajnosc_l_h) is not int or wydajnosc_l_h <= 0:
        raise _BladNarzedzia("Wydajność musi być dodatnią liczbą całkowitą w l/h.")

    pola = (
        "id", "name", "type", "capacity_l_h", "price_net_pln", "stock_qty",
        "lead_time_days", "certifications", "recommended_for",
    )
    return [
        {pole: produkt[pole] for pole in pola}
        for produkt in _produkty()
        if produkt["type"].casefold().replace("ł", "l") == typ
        and produkt["capacity_l_h"] >= wydajnosc_l_h
    ]


@mcp.tool()
def sprawdz_dostepnosc_i_czas(model_id: str) -> dict[str, str | int]:
    """Zwróć liczbę sztuk w magazynie i szacowany czas realizacji w dniach."""
    produkt = _model(model_id)
    return {
        "model_id": produkt["id"],
        "stock_qty": produkt["stock_qty"],
        "lead_time_days": produkt["lead_time_days"],
    }


def _grosze(kwota: Decimal) -> Decimal:
    return kwota.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _rabat_ilosciowy(progi: dict[str, Decimal], ilosc: int) -> Decimal:
    # Klucze JSON zaczynają się od dolnej granicy przedziału.
    stawki = {int(klucz.split("_")[0]): stawka for klucz, stawka in progi.items()}
    return stawki[max(prog for prog in stawki if prog <= ilosc)]


@mcp.tool()
def wylicz_wycene(
    model_id: str, opcje: list[StrictStr], ilosc: StrictInt
) -> dict[str, Any]:
    """Wylicz cenę netto, VAT i brutto dla modelu i listy unikalnych ID opcji na sztukę."""
    if type(ilosc) is not int or ilosc <= 0:
        raise _BladNarzedzia("Ilość musi być dodatnią liczbą całkowitą.")
    if not isinstance(opcje, list) or not all(isinstance(o, str) for o in opcje):
        raise _BladNarzedzia("Opcje muszą być listą identyfikatorów tekstowych.")
    if len(set(opcje)) != len(opcje):
        raise _BladNarzedzia("Każdą opcję można wybrać tylko raz.")

    model = _model(model_id)
    katalog = _czytaj_json("data/options.json", liczby=Decimal)
    ceny = {o["option_id"]: Decimal(o["price_net_pln"]) for o in katalog}
    if any(o not in ceny for o in opcje):
        raise _BladNarzedzia("Nieznany identyfikator opcji.")

    polityka = _czytaj_json("resources/rabaty_b2b.json", liczby=Decimal)
    dodatkowe = polityka["rabaty_dodatkowe"]
    warunki = polityka["warunki"]
    limit = warunki["maksymalny_rabat_bez_zgody_dyrektora"]
    stawka = _rabat_ilosciowy(polityka["rabaty_ilosciowe"], ilosc)
    bonus = Decimal(0)
    if os.getenv("THERMOPAST_STALY_KLIENT") == "1":
        bonus = dodatkowe["staly_klient_bonus"]
    pakiet = Decimal(0)
    if len(opcje) >= dodatkowe["pakiet_opcji_min_ilosc"]:
        pakiet = dodatkowe["pakiet_opcji_rabat"]

    cena = Decimal(model["price_net_pln"])
    urzadzenia = cena * ilosc
    dodatki = sum((ceny[o] for o in opcje), Decimal(0)) * ilosc
    # Rabat ilościowy ma pierwszeństwo. Bonus wykorzystuje pozostały limit.
    stawka = min(stawka, limit)
    bonus = min(bonus, limit - stawka)
    rabat_ilosciowy = _grosze(urzadzenia * stawka)
    rabat_urzadzen = _grosze(urzadzenia * (stawka + bonus))
    rabat_opcji = _grosze(dodatki * min(pakiet, limit))
    netto = urzadzenia + dodatki - rabat_urzadzen - rabat_opcji
    vat = _grosze(netto * warunki["vat"])
    return {
        "model_id": model["id"],
        "ilosc": ilosc,
        "opcje": opcje,
        "przed_rabatami": {
            "cena_jednostkowa_netto": str(_grosze(cena)),
            "urzadzenia_netto": str(_grosze(urzadzenia)),
            "opcje_netto": str(_grosze(dodatki)),
        },
        "rabaty": {
            "ilosciowy": str(rabat_ilosciowy),
            "staly_klient": str(rabat_urzadzen - rabat_ilosciowy),
            "pakiet_opcji": str(rabat_opcji),
        },
        "netto": str(_grosze(netto)),
        "vat": str(vat),
        "brutto": str(_grosze(netto + vat)),
        "waluta": warunki["waluta"],
    }


@mcp.tool()
def sprawdz_status_zamowienia(nr_zamowienia: StrictStr) -> dict[str, str | int]:
    """Zwróć status i przewidywaną dostawę zamówienia klienta sesji demonstracyjnej."""
    if not isinstance(nr_zamowienia, str) or not nr_zamowienia.strip():
        raise _BladNarzedzia("Podaj niepusty numer zamówienia.")

    klient = os.getenv("THERMOPAST_KLIENT")
    if klient and klient.strip():
        for zamowienie in _czytaj_json("data/orders.json"):
            if (
                zamowienie["order_id"] == nr_zamowienia
                and zamowienie["company_name"] == klient
            ):
                return {
                    "order_id": zamowienie["order_id"],
                    "product_id": zamowienie["product_id"],
                    "quantity": zamowienie["quantity"],
                    "status": zamowienie["status"],
                    "order_date": zamowienie["order_date"],
                    "expected_delivery_date": zamowienie["expected_delivery_date"],
                }
    raise _BladNarzedzia("Brak dostępu do zamówienia.")


def _pole_csv(wartosc: str) -> str:
    if wartosc.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + wartosc
    return wartosc


def _wiersze_oferty(numer: str, wycena: dict[str, Any]) -> list[tuple[str, str]]:
    ceny = wycena["przed_rabatami"]
    rabaty = wycena["rabaty"]
    return [
        ("Numer oferty", numer),
        ("Data oferty", date.today().isoformat()),
        ("Rodzaj oferty", "Wstępna"),
        ("Model", wycena["model_id"]),
        ("Liczba urządzeń", str(wycena["ilosc"])),
        ("Opcje na urządzenie", ", ".join(wycena["opcje"]) or "Brak"),
        ("Cena jednostkowa netto przed rabatami", ceny["cena_jednostkowa_netto"]),
        ("Urządzenia netto przed rabatami", ceny["urzadzenia_netto"]),
        ("Opcje netto przed rabatami", ceny["opcje_netto"]),
        ("Rabat ilościowy", rabaty["ilosciowy"]),
        ("Bonus stałego klienta", rabaty["staly_klient"]),
        ("Rabat pakietowy", rabaty["pakiet_opcji"]),
        ("Netto po rabatach", wycena["netto"]),
        ("VAT", wycena["vat"]),
        ("Brutto", wycena["brutto"]),
        ("Waluta", wycena["waluta"]),
    ]


@mcp.tool()
def generuj_oferte_csv_lub_pdf(dane_wyceny: dict[str, Any]) -> dict[str, Any]:
    """Zapisz wstępną ofertę CSV. Podaj model_id, opcje i ilosc lub cały wynik wyceny."""
    wymagane = {"model_id", "opcje", "ilosc"}
    dozwolone = wymagane | {
        "przed_rabatami", "rabaty", "netto", "vat", "brutto", "waluta"
    }
    if not isinstance(dane_wyceny, dict) or not (
        wymagane <= dane_wyceny.keys() <= dozwolone
    ):
        raise _BladNarzedzia("Podaj model_id, opcje i ilosc w formacie wyniku wyceny.")

    wycena = wylicz_wycene(
        dane_wyceny["model_id"], dane_wyceny["opcje"], dane_wyceny["ilosc"]
    )
    numer = f"OF-{uuid4().hex}"
    katalog = Path("outputs")
    sciezka = katalog / f"{numer}.csv"
    if katalog.is_symlink():
        raise _BladNarzedzia("Katalog ofert nie może być dowiązaniem symbolicznym.")
    wiersze = _wiersze_oferty(numer, wycena)
    try:
        katalog.mkdir(exist_ok=True)
        plik = sciezka.open("x", encoding="utf-8-sig", newline="")
    except OSError:
        raise _BladNarzedzia("Nie udało się zapisać oferty CSV.") from None

    try:
        with plik:
            zapis = csv.writer(plik, delimiter=";")
            for nazwa, wartosc in wiersze:
                zapis.writerow([nazwa, _pole_csv(wartosc)])
    except (OSError, csv.Error, UnicodeError):
        # Usuwamy tylko plik utworzony przez bieżące wywołanie.
        try:
            sciezka.unlink(missing_ok=True)
        except OSError:
            pass
        raise _BladNarzedzia("Nie udało się zapisać oferty CSV.") from None

    return {
        "numer_oferty": numer,
        "sciezka": sciezka.as_posix(),
        "wycena": wycena,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
