import json
import os

DATA_DIR = "data"


def save_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with open(path, mode="w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init_data():
    os.makedirs(DATA_DIR, exist_ok=True)

    # 1. Katalog pasteryzatorów (12 modeli)
    products = [
        {"id": "PAST-P-1000", "name": "ThermoFlow Plate 1000", "type": "płytowy", "capacity_l_h": 1000, "price_net_pln": 85000.0, "stock_qty": 3, "lead_time_days": 5, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "mleko, maślanka, soki klarowne"},
        {"id": "PAST-P-3000", "name": "ThermoFlow Plate 3000", "type": "płytowy", "capacity_l_h": 3000, "price_net_pln": 145000.0, "stock_qty": 2, "lead_time_days": 7, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "mleko, śmietanka, piwo"},
        {"id": "PAST-P-5000", "name": "ThermoFlow Plate 5000", "type": "płytowy", "capacity_l_h": 5000, "price_net_pln": 210000.0, "stock_qty": 1, "lead_time_days": 10, "certifications": "CE, HACCP, ISO 22000, 3-A", "recommended_for": "mleko, serwatka, napoje mleczne"},
        {"id": "PAST-P-10000", "name": "ThermoFlow Plate 10000 Pro", "type": "płytowy", "capacity_l_h": 10000, "price_net_pln": 340000.0, "stock_qty": 0, "lead_time_days": 35, "certifications": "CE, HACCP, ISO 22000, 3-A", "recommended_for": "duże mleczarnie, linie ciągłe"},
        {"id": "PAST-R-1500", "name": "TubeGuard 1500", "type": "rurowy", "capacity_l_h": 1500, "price_net_pln": 120000.0, "stock_qty": 2, "lead_time_days": 7, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "soki z miąższem, nektary"},
        {"id": "PAST-R-3000", "name": "TubeGuard 3000", "type": "rurowy", "capacity_l_h": 3000, "price_net_pln": 195000.0, "stock_qty": 0, "lead_time_days": 28, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "przeciery, jogurty pitne, sosy"},
        {"id": "PAST-R-6000", "name": "TubeGuard 6000 Max", "type": "rurowy", "capacity_l_h": 6000, "price_net_pln": 295000.0, "stock_qty": 1, "lead_time_days": 14, "certifications": "CE, HACCP, ISO 22000, EHEDG", "recommended_for": "produkty gęste i lepkie, przeciery owocowe"},
        {"id": "PAST-R-8000", "name": "TubeGuard 8000 Industrial", "type": "rurowy", "capacity_l_h": 8000, "price_net_pln": 380000.0, "stock_qty": 0, "lead_time_days": 45, "certifications": "CE, HACCP, ISO 22000, EHEDG", "recommended_for": "zakłady przetwórstwa warzyw i owoców"},
        {"id": "PAST-T-2000", "name": "TunnelPure 2000 Compact", "type": "tunelowy", "capacity_l_h": 2000, "price_net_pln": 230000.0, "stock_qty": 1, "lead_time_days": 14, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "piwo rzemieślnicze w butelkach i puszkach"},
        {"id": "PAST-T-5000", "name": "TunnelPure 5000", "type": "tunelowy", "capacity_l_h": 5000, "price_net_pln": 390000.0, "stock_qty": 0, "lead_time_days": 42, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "napoje gazowane, cydr, piwo"},
        {"id": "PAST-T-10000", "name": "TunnelPure 10000 HighLine", "type": "tunelowy", "capacity_l_h": 10000, "price_net_pln": 620000.0, "stock_qty": 0, "lead_time_days": 60, "certifications": "CE, HACCP, ISO 22000", "recommended_for": "duże browary i rozlewnie"},
        {"id": "PAST-P-500", "name": "ThermoFlow MiniLab 500", "type": "płytowy", "capacity_l_h": 500, "price_net_pln": 58000.0, "stock_qty": 4, "lead_time_days": 3, "certifications": "CE, HACCP", "recommended_for": "małe serowarnie, działy R&D"},
    ]

    # 2. Opcje dodatkowe (6 pozycji)
    options = [
        {"option_id": "OPT-CIP", "name": "Automatyczny system mycia CIP", "description": "Zintegrowany moduł mycia w obiegu zamkniętym z dozowaniem detergentów", "price_net_pln": 28000.0},
        {"option_id": "OPT-MONTAZ", "name": "Montaż i uruchomienie u klienta", "description": "Transport, podłączenie hydrauliczne/elektryczne oraz rozruch próbny", "price_net_pln": 18000.0},
        {"option_id": "OPT-GWAR3", "name": "Rozszerzona gwarancja 36 miesięcy", "description": "Wydłużenie ochrony gwarancyjnej z 12 do 36 miesięcy z priorytetem serwisu", "price_net_pln": 15000.0},
        {"option_id": "OPT-PLC", "name": "Panel zdalnego monitoringu SCADA/IoT", "description": "Dostęp do wykresów temperatur i alarmów z poziomu przeglądarki", "price_net_pln": 12500.0},
        {"option_id": "OPT-HOMO", "name": "Przygotowanie pod homogenizator", "description": "Dodatkowa sekcja przyłączy i wzmocniona pompa zasilająca", "price_net_pln": 9500.0},
        {"option_id": "OPT-SZKOL", "name": "Szkolenie personelu (1 dzień)", "description": "Przeszkolenie operatorów z obsługi, BHP i procedur HACCP", "price_net_pln": 4500.0},
    ]

    # 3. Syntetyczne zamówienia do demonstracji i testów dostępu.
    statusy = (
        "Wysłane", "Produkcja", "Testy jakości", "Dostarczone", "Opóźnione",
        "W realizacji", "Dostarczone", "Produkcja", "W realizacji",
        "Testy jakości", "Opóźnione", "Dostarczone", "Wysłane",
        "Produkcja", "W realizacji",
    )
    orders = [
        {
            "order_id": f"DEMO-{i + 1:03d}",
            "company_name": f"DEMO-{chr(65 + i % 3)}",
            "product_id": products[i % len(products)]["id"],
            "quantity": 1 + i % 4,
            "status": statusy[i % len(statusy)],
            "order_date": f"2026-03-{1 + i % 28:02d}",
            "expected_delivery_date": f"2026-06-{1 + i % 28:02d}",
        }
        for i in range(30)
    ]

    save_json("products.json", products)
    save_json("options.json", options)
    save_json("orders.json", orders)


if __name__ == "__main__":
    init_data()