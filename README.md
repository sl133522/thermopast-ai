# ThermoPast AI

Akademicki prototyp asystenta B2B dla branży pasteryzatorów przemysłowych.
Lokalny serwer MCP pozwala dobrać urządzenie, sprawdzić dostępność,
przeliczyć wycenę, odczytać status zamówienia i zapisać wstępną ofertę CSV.
Klient terminalowy działa przez MCP stdio. Do demonstracji wystarczy Python
z zależnościami projektu. Node.js, Docker, LLM i płatne API są zbędne.

## Stan wersji demonstracyjnej

Lokalnie przygotowano 15 plików do publikacji w kroku 07.4. Instrukcja dotyczy
kompletnego zestawu lokalnego. Do tego czasu sam klon z GitHub jest niewystarczający.
W zestawie jest 30 syntetycznych zamówień. Generowanie ich od nowa również
korzysta wyłącznie z danych syntetycznych.

## Struktura

- `server/` — serwer FastMCP i klient demonstracyjny.
- `data/` — katalog produktów, opcje, syntetyczne zamówienia, generatory i rejestracja zasobów oraz promptów.
- `resources/` — zasady handlowe, normy i warunki serwisu w JSON.
- `tests/` — testy jednostkowe serwera.
- `outputs/` — lokalne oferty CSV tworzone podczas eksportu.

## Instalacja

Zainstaluj [Python 3.13.x](https://www.python.org/downloads/) dla swojego systemu.
Otwórz terminal w katalogu głównym projektu. Przed pierwszym uruchomieniem
utwórz środowisko i zainstaluj zależności.

**macOS (zsh)**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export THERMOPAST_KLIENT=DEMO-A
```

**Windows (PowerShell)**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:THERMOPAST_KLIENT = "DEMO-A"
```

W kolejnych sesjach aktywuj środowisko i ustaw klienta demonstracyjnego.
Procedurę sprawdzono na macOS. Weryfikacja na Windows jest otwarta.
Dane JSON są gotowe do użycia. Ponowne uruchomienie generatorów nadpisuje dane.

## Demonstracja

W aktywnym środowisku uruchom klienta, który sam uruchomi serwer.

```bash
python -m server.demo
```

Wybierz numer narzędzia i naciśnij Enter, aby użyć przykładu, lub wpisz własny JSON.
Jako `DEMO-A` wybierz 4 i Enter dla `DEMO-001`. Wybierz 4 ponownie i wpisz
`{"nr_zamowienia":"DEMO-002"}`, aby sprawdzić odmowę. Narzędzie 5 zapisuje CSV.
Litery R i P otwierają 5 zasobów i 3 prompty. Wpisz 0 w menu głównym, aby zakończyć.

## Testy

```bash
python -m unittest discover -s tests -v
```

Na lokalnej kopii 15 plików z syntetycznymi zamówieniami przeszło 36/36 testów
jednostkowych. Demonstracja potwierdziła działanie wszystkich pięciu narzędzi.

## Ograniczenia prototypu

Zamówienia i klienci są syntetyczni. Uwierzytelnianie jest symulacją demonstracyjną.
Zmienna `THERMOPAST_KLIENT` określa wspólną tożsamość całego procesu.
Bez niej serwer odmawia dostępu do zamówień. Dane są lokalne i statyczne.
Oferty są wstępne. Docelowa integracja z klientem LLM stanowi osobny etap.

**Otwarte zadanie Osoby 2.** Prompt `raport_statusu_zamowienia` prosi o nazwę
firmy i rozróżnienie nieistniejącego zamówienia od niedostępnego. Do czasu
dostosowania promptu korzystaj bezpośrednio z narzędzia 4. Zwraca ono sześć
pól biznesowych i tę samą odmowę dla cudzego oraz nieznanego numeru.

Wersja tymczasowa do uzupełnienia przez Osobę 2.
