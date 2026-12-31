"""Interaktywna demonstracja serwera MCP przez lokalny transport stdio."""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.exceptions import McpError

WYCENA = {
    "model_id": "PAST-P-1000",
    "opcje": ["OPT-CIP", "OPT-MONTAZ", "OPT-GWAR3"],
    "ilosc": 4,
}
PRZYKLADY = {
    "szukaj_pasteryzatora": {"typ": "plytowy", "wydajnosc_l_h": 1000},
    "sprawdz_dostepnosc_i_czas": {"model_id": WYCENA["model_id"]},
    "wylicz_wycene": WYCENA,
    "sprawdz_status_zamowienia": {"nr_zamowienia": "DEMO-001"},
    "generuj_oferte_csv_lub_pdf": {"dane_wyceny": WYCENA},
    "dobor_i_wycena_b2b": {
        "typ_produktu": "mleko", "wydajnosc_l_h": "1000", "budzet_pln": "250000"
    },
    "raport_statusu_zamowienia": {"order_id": "DEMO-001"},
    "analiza_zgodnosci_sanitarnej": {"branza": "mleczarstwo"},
}


def _argumenty(nazwa: str) -> dict[str, Any] | None:
    przyklad = json.dumps(PRZYKLADY[nazwa], ensure_ascii=False)
    print(f"Przykład: {przyklad}")
    tekst = input("Argumenty JSON [Enter = przykład, 0 = wróć]: ").strip()
    if tekst == "0":
        return None
    dane = json.loads(tekst or przyklad)
    if not isinstance(dane, dict):
        raise ValueError("Wymagany obiekt JSON.")
    return dane


def _pokaz(tekst: str) -> None:
    try:
        print(json.dumps(json.loads(tekst), ensure_ascii=False, indent=2))
    except json.JSONDecodeError:
        print(tekst)


async def _menu(sesja: ClientSession) -> None:
    narzedzia = (await sesja.list_tools()).tools
    zasoby = (await sesja.list_resources()).resources
    prompty = (await sesja.list_prompts()).prompts
    print(f"Tools: {len(narzedzia)}, Resources: {len(zasoby)}, Prompts: {len(prompty)}")
    while True:
        for i, narzedzie in enumerate(narzedzia, 1):
            print(f"{i}. {narzedzie.name}")
        print("R. Resources   P. Prompts   0. Zakończ")
        wybor = input("Wybór: ").strip().lower()
        if wybor == "0":
            return
        try:
            if wybor in ("r", "p"):
                lista = zasoby if wybor == "r" else prompty
                for i, element in enumerate(lista, 1):
                    print(f"{i}. {getattr(element, 'uri', element.name)}")
                numer = int(input("Numer [0 = wróć]: "))
                if numer == 0:
                    continue
                if not 1 <= numer <= len(lista):
                    raise ValueError
                if wybor == "r":
                    wynik = await sesja.read_resource(zasoby[numer - 1].uri)
                    for czesc in wynik.contents:
                        _pokaz(czesc.text)
                else:
                    nazwa = prompty[numer - 1].name
                    argumenty = _argumenty(nazwa)
                    if argumenty is None:
                        continue
                    prompt = await sesja.get_prompt(nazwa, arguments=argumenty)
                    for wiadomosc in prompt.messages:
                        print(wiadomosc.content.text)
                continue

            numer = int(wybor)
            if not 1 <= numer <= len(narzedzia):
                raise ValueError
            nazwa = narzedzia[numer - 1].name
            argumenty = _argumenty(nazwa)
            if argumenty is None:
                continue
            wynik = await sesja.call_tool(nazwa, argumenty)
            if wynik.isError:
                print("Odmowa lub błąd narzędzia:")
            for czesc in wynik.content:
                _pokaz(czesc.text)
        except ValueError:
            print("Sprawdź numer lub argumenty JSON.")
        except McpError:
            print("Serwer odrzucił żądanie MCP.")


async def main() -> None:
    """Uruchom serwer interpreterem klienta i obsłuż jedną sesję demonstracyjną."""
    env = {
        k: os.environ[k]
        for k in ("THERMOPAST_KLIENT", "THERMOPAST_STALY_KLIENT")
        if k in os.environ
    }
    parametry = StdioServerParameters(
        command=sys.executable,
        args=["-m", "server.main"],
        cwd=str(Path(__file__).resolve().parents[1]),
        env=env,
    )
    async with stdio_client(parametry) as (odczyt, zapis):
        async with ClientSession(odczyt, zapis) as sesja:
            await sesja.initialize()
            print("Tożsamość demo:", "ustawiona" if env.get("THERMOPAST_KLIENT") else "brak")
            try:
                await _menu(sesja)
            except EOFError:
                return


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nKoniec demonstracji.")
