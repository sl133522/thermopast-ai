import json
import os

DATA_DIR = "data"
RESOURCES_DIR = "resources"


def save_json(folder, filename, data):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    with open(path, mode="w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init_resources():
    rabaty_b2b = {
        "firma": "ThermoPast Solutions",
        "rabaty_ilosciowe": {
            "1_szt": 0.0,
            "2_do_3_szt": 0.05,
            "4_i_wiecej_szt": 0.10,
        },
        "rabaty_dodatkowe": {
            "staly_klient_bonus": 0.03,
            "pakiet_opcji_min_ilosc": 3,
            "pakiet_opcji_rabat": 0.10,
        },
        "warunki": {
            "waluta": "PLN",
            "vat": 0.23,
            "maksymalny_rabat_bez_zgody_dyrektora": 0.13,
        },
    }

    normy_i_haccp = {
        "materialy": "Stal nierdzewna AISI 316L (kwasoodporna)",
        "certyfikaty_standardowe": ["CE", "HACCP", "ISO 22000"],
        "certyfikaty_dodatkowe": ["3-A", "EHEDG"],
        "dobor_typu_wg_branzy": {
            "plytowy": {
                "zastosowanie": "mleko, śmietanka, serwatka, soki klarowne",
                "uwagi": "Płyny o niskiej lepkości; standardowa pasteryzacja mleka HTST ok. 72-75°C przez 15-20 s",
            },
            "rurowy": {
                "zastosowanie": "soki z miąższem, nektary, przeciery, jogurty pitne, sosy",
                "uwagi": "Produkty gęste, lepkie lub z cząstkami stałymi",
            },
            "tunelowy": {
                "zastosowanie": "piwo w butelkach i puszkach, cydr, napoje gazowane",
                "uwagi": "Produkty rozlane w opakowaniach końcowych",
            },
        },
        "higiena": "Dla pracy ciągłej zaleca się automatyczny system mycia CIP (OPT-CIP).",
    }

    gwarancja_i_serwis = {
        "gwarancja": {
            "standardowa_miesiace": 12,
            "max_od_dostawy_miesiace": 15,
            "rozszerzona_opcja_id": "OPT-GWAR3",
            "rozszerzona_miesiace": 36,
        },
        "czas_reakcji_serwisu_godziny": {
            "standard": {"zdalna": 24, "przyjazd_technika": 72},
            "rozszerzona": {"zdalna": 4, "przyjazd_technika": 24},
        },
        "procedura_opoznienia": {
            "czestotliwosc_aktualizacji_godziny": 48,
            "email": "serwis@thermopast-solutions.example",
            "telefon": "DEMO — brak numeru",
            "godziny_pracy": "pon.-pt., 8:00-16:00",
        },
    }

    save_json(RESOURCES_DIR, "rabaty_b2b.json", rabaty_b2b)
    save_json(RESOURCES_DIR, "normy_i_haccp.json", normy_i_haccp)
    save_json(RESOURCES_DIR, "gwarancja_i_serwis.json", gwarancja_i_serwis)


if __name__ == "__main__":
    init_resources()