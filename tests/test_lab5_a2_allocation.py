"""Amendment A2: every inferential test accounted for, inside the ceiling and both budgets."""
import pytest

from lab5 import allocation as al
from lab5 import config as c5
from lab5 import ledgers as lg

CFG = c5.load()


def test_counts_and_ceiling():
    c = al.counts()
    assert c["total"] == 101 <= CFG["ledgers.test_ceiling"]
    assert c["base"] == {"A": 12, "B": 10}
    assert c["A"] == {"P": 12, "I": 18, "T2": 24} and c["B"] == {"P": 10, "I": 16, "T2": 21}
    assert c["ema_base_tests"] <= 3
    assert len({r["test_id"] for r in al.tests()}) == c["total"]


def test_budgets():
    led = lg.from_config(CFG)
    assert CFG["ledgers.A.fwer"] == CFG["ledgers.B.fwer"] == pytest.approx(0.025)
    assert sum(f.alpha for L in led.values() for f in L.families.values()) == pytest.approx(0.05)


def test_reservation_and_levels_kept():
    for k in ("A", "B"):
        bases = [b[0] for b in al.BASE[k]]
        assert sum("RESERVED" in b for b in bases) == 1
        assert sum("-LVL-" in b for b in bases) == 4
