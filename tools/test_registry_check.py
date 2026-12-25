"""Tests ديال registry_check.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import registry_check as rc  # noqa: E402

PINS_H = {"NRF_CSN": 5, "CC_CSN": 15, "SPI_SS": 5, "CC_GDO0": 14}


def reg(*devices):
    return {"boards": {"#1": {}}, "devices": list(devices)}


def dev(**kw):
    d = {"id": "nrf-ping", "board": "#1", "status": "IMPLEMENTED", "pins": {}}
    d.update(kw)
    return d


def test_real_registry_is_clean():
    assert rc.main([]) == 0


def test_shared_csn_is_caught():
    # الحالة ديال قبل v0.7.1: NRF24 و CC1101 بجوج على GPIO 5
    errs = rc.check(reg(dev(pins={"NRF_CSN": 5, "CC_CSN": 5})), PINS_H)
    assert any("GPIO 5 مستعمل جوج مرات" in e for e in errs)
    assert any("pins.h كيقول 15" in e for e in errs)


def test_forbidden_and_input_only_pins():
    errs = rc.check(reg(dev(pins={"LED": 7, "RELAY": 12, "NRF_CE": 35, "HCSR04_ECHO": 34})), {})
    text = "\n".join(errs)
    assert "flash" in text and "GPIO 12" in text and "NRF_CE على GPIO 35 = input ghir" in text
    assert "ECHO" not in text                     # ECHO = input → مسموح على 34


def test_ids_status_and_board():
    errs = rc.check(reg(dev(id="ingest"), dev(id="sim-nrf"), dev(id="Bad_ID"),
                        dev(id="nrf-ping"), dev(id="nrf-ping", status="PROVEN", board="#9")), {})
    text = "\n".join(errs)
    for needle in ("محجوز", "synthetic", "ماشي صالح", "id معاود", "PROVEN", "#9"):
        assert needle in text


def test_parse_pins_h_resolves_aliases(tmp_path):
    p = tmp_path / "pins.h"
    p.write_text("#define PIN_SPI_SS 5\n#define PIN_NRF_CSN PIN_SPI_SS\n#define PIN_CC_CSN 15\n#define SERIAL_BAUD 115200\n")
    assert rc.parse_pins_h(p) == {"SPI_SS": 5, "NRF_CSN": 5, "CC_CSN": 15}


def test_repo_pins_h_has_separate_csn():
    pins = rc.parse_pins_h(rc.ROOT / "shared" / "include" / "pins.h")
    assert pins["NRF_CSN"] != pins["CC_CSN"]
