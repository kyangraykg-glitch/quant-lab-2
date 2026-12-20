import pytest
import gate

A = gate.allocation()


def test_enabled_ok():
    gate.check_bars("XLF", "2016-01-04", "2016-12-31 23:00", "30Min", "raw", "sip", A)


@pytest.mark.parametrize("sym", ["GLD", "TLT", "XLE", "DIA", "AAPL", "MSFT", "XOM", "BRK.B", "XLK"])
def test_refused_symbols(sym):
    with pytest.raises(gate.Refused):
        gate.check_bars(sym, "2016-01-04", "2016-02-01", "30Min", "raw", "sip", A)


@pytest.mark.parametrize("s,e", [("2015-12-31", "2016-02-01"), ("2021-06-01", "2022-01-01 00:00"),
                                 ("2022-01-03", "2022-02-01"), ("2025-01-02", "2025-02-01")])
def test_refused_periods(s, e):
    with pytest.raises(gate.Refused):
        gate.check_bars("SPY", s, e, "30Min", "split", "sip", A)


@pytest.mark.parametrize("tf,adj,feed", [("1Min", "raw", "sip"), ("30Min", "all", "sip"), ("30Min", "raw", "iex")])
def test_refused_kinds(tf, adj, feed):
    with pytest.raises(gate.Refused):
        gate.check_bars("SPY", "2016-01-04", "2016-02-01", tf, adj, feed, A)


def test_corporate_actions():
    gate.check_corporate_actions(["XLF"], "2016-01-01", "2021-12-31", ["cash_dividend"], A)
    with pytest.raises(gate.Refused):
        gate.check_corporate_actions(["XLF"], "2016-01-01", "2022-06-30", ["cash_dividend"], A)
    with pytest.raises(gate.Refused):
        gate.check_corporate_actions(["GLD"], "2016-01-01", "2021-12-31", ["cash_dividend"], A)


def test_amendment_1():
    gate.check_dividend_daily("XLF", "2016-01-04", "2021-12-31 23:59:59", "1Day", "dividend", "sip")
    for args in [("GLD", "2016-01-04", "2021-12-31", "1Day", "dividend", "sip"),
                 ("XLF", "2016-01-04", "2022-03-01", "1Day", "dividend", "sip"),
                 ("XLF", "2016-01-04", "2021-12-31", "1Day", "all", "sip"),
                 ("XLF", "2016-01-04", "2021-12-31", "30Min", "dividend", "sip")]:
        with pytest.raises(gate.Refused):
            gate.check_dividend_daily(*args)
    with pytest.raises(gate.Refused):     # amendment does not widen the 30-minute gate
        gate.check_bars("XLF", "2016-01-04", "2016-02-01", "30Min", "dividend", "sip")


def test_amendment_2_paper_observation():
    now = "2027-01-05 18:00"
    gate.check_paper_bars("SPY", "2026-07-01", "2027-01-05 17:00", "30Min", "raw", "sip", now)
    gate.check_paper_bars("QQQ", "2027-01-05 09:30", "2027-01-05 17:00", "30Min", "raw", "sip", now)
    for args in [("IWM", "2026-07-01", "2027-01-05 17:00", "30Min", "raw", "sip", now),
                 ("TLT", "2026-07-01", "2027-01-05 17:00", "30Min", "raw", "sip", now),
                 ("SPY", "2026-06-30", "2027-01-05 17:00", "30Min", "raw", "sip", now),   # before the warm-up
                 ("SPY", "2025-03-01", "2025-04-01", "30Min", "raw", "sip", now),         # holdout outside warm-up
                 ("SPY", "2026-07-01", "2027-01-05 17:50", "30Min", "raw", "sip", now),   # inside the SIP delay
                 ("SPY", "2026-07-01", "2026-12-31", "30Min", "raw", "sip", "2026-12-21"),  # before observation start
                 ("SPY", "2026-07-01", "2027-01-05 17:00", "1Min", "raw", "sip", now),
                 ("SPY", "2026-07-01", "2027-01-05 17:00", "30Min", "split", "sip", now),
                 ("SPY", "2026-07-01", "2027-01-05 17:00", "30Min", "raw", "iex", now),
                 ("SPY", "2032-01-01", "2032-01-02", "30Min", "raw", "sip", "2032-01-03")]:
        with pytest.raises(gate.Refused):
            gate.check_paper_bars(*args)
