import os

RESOURCES_DIR = "resources"
DATA_DIR = "data"


def _read_file(folder: str, filename: str) -> str:
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        return f"Brak pliku zasobu: {path}"
    with open(path, mode="r", encoding="utf-8") as f:
        return f.read()


def register_resources(mcp):
    """Rejestruje zasoby kontekstowe (MCP Resources) na przekazanym serwerze FastMCP."""

    @mcp.resource("thermopast://polityka/rabaty-b2b")
    def get_rabaty_b2b() -> str:
        """Zasady rabatów ilościowych i warunków handlowych B2B."""
        return _read_file(RESOURCES_DIR, "rabaty_b2b.json")

    @mcp.resource("thermopast://normy/haccp")
    def get_normy_haccp() -> str:
        """Normy sanitarne, certyfikaty i wytyczne doboru typu pasteryzatora."""
        return _read_file(RESOURCES_DIR, "normy_i_haccp.json")

    @mcp.resource("thermopast://serwis/gwarancja")
    def get_gwarancja_i_serwis() -> str:
        """Warunki gwarancji, czasu reakcji serwisu oraz obsługi opóźnień."""
        return _read_file(RESOURCES_DIR, "gwarancja_i_serwis.json")

    @mcp.resource("thermopast://katalog/produkty")
    def get_katalog_produktow() -> str:
        """Pełny katalog pasteryzatorów przemysłowych w formacie JSON."""
        return _read_file(DATA_DIR, "products.json")

    @mcp.resource("thermopast://katalog/opcje")
    def get_katalog_opcji() -> str:
        """Lista opcji dodatkowych do wyceny w formacie JSON."""
        return _read_file(DATA_DIR, "options.json")


def register_prompts(mcp):

    @mcp.prompt()
    def dobor_i_wycena_b2b(typ_produktu: str, wydajnosc_l_h: int, budzet_pln: float) -> str:
        """Scenariusz doboru pasteryzatora, sprawdzenia dostępności i przygotowania wstępnej wyceny B2B."""
        return (
            f"Jesteś asystentem sprzedaży B2B firmy ThermoPast Solutions. "
            f"Klient szuka pasteryzatora dla produktu: {typ_produktu}, "
            f"o wydajności co najmniej {wydajnosc_l_h} l/h i budżecie do {budzet_pln:.0f} PLN netto.\n\n"
            "Wykonaj następujące kroki:\n"
            "1. Dobierz najbardziej odpowiednie modele z katalogu produktów (`products.json`).\n"
            "2. Sprawdź ich dostępność magazynową (`stock_qty`) oraz czas realizacji (`lead_time_days`).\n"
            "3. Zaproponuj przydatne opcje dodatkowe z `options.json` (np. system CIP, montaż).\n"
            "4. Uwzględnij tabelę rabatów B2B (`rabaty_b2b.json`), jeśli klient zamawia więcej niż 1 sztukę.\n"
            "5. Przedstaw czytelną wstępną wycenę netto i brutto (VAT 23%) oraz podaj, czy mieści się w budżecie klienta."
        )

    @mcp.prompt()
    def raport_statusu_zamowienia(order_id: str) -> str:
        """Scenariusz sprawdzania statusu zamówienia B2B i obsługi ewentualnych opóźnień."""
        return (
            f"Sprawdź status zamówienia o numerze: {order_id} w bazie zamówień (`orders.json`).\n\n"
            "W odpowiedzi zawrzyj:\n"
            "1. Nazwę firmy klienta, zamówiony model (`product_id`) oraz liczbę sztuk.\n"
            "2. Aktualny status realizacji, datę zamówienia i planowaną datę dostawy.\n"
            "3. Jeśli status to 'Opóźnione', wyjaśnij sytuację w uprzejmym, profesjonalnym tonie "
            "i podaj ścieżkę kontaktu z działem obsługi/serwisu zgodnie z `gwarancja_i_serwis.json`.\n"
            "4. Jeśli numer zamówienia nie istnieje w bazie, jasno o tym poinformuj i poproś o weryfikację numeru."
        )

    @mcp.prompt()
    def analiza_zgodnosci_sanitarnej(branza: str) -> str:
        """Scenariusz doboru typu pasteryzatora pod kątem norm sanitarnych i wymagań branży."""
        return (
            f"Klient działa w branży: {branza}. "
            "Na podstawie katalogu produktów (`products.json`) oraz zasad z `normy_i_haccp.json`:\n\n"
            "1. Wskaż, który typ pasteryzatora (płytowy, rurowy czy tunelowy) jest najlepszy dla tej branży i dlaczego.\n"
            "2. Wymień konkretne modele z naszej oferty spełniające te wymagania wraz z ich certyfikatami.\n"
            "3. Podsumuj kluczowe wymogi higieniczne i konserwacyjne (np. zasadność dokupienia automatycznego systemu mycia CIP)."
        )