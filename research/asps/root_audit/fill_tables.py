from pathlib import Path
import json
import sys

p = Path(sys.argv[1])
r = json.loads(Path(sys.argv[2]).read_text())
s = p.read_text()
def table(headers, rows):
    return "| " + " | ".join(headers) + " |\n| " + " | ".join(["---"] * len(headers)) + " |\n" + "\n".join("| " + " | ".join(map(str, row)) + " |" for row in rows)
def format_row(label, a):
    return label,a["n"],f'{a["win_rate"]:.1%}',f'{a["expectancy_R"]:+.4f}',f'{a["profit_factor"]:.3f}',f'{a["net_exact"]:+.2f}',f'{a["max_drawdown_R"]:.2f}'
h = ("Scenario / view","Trades","Win","Expectancy R","PF","Net R","Max DD R")
for tag, vals in [
    ("SENSITIVITY",[(label,a) for label,key in (("Frozen","original"),("Target cap","target_cap"),("Cap + 2¢ debit","cap_plus_2c_open_and_stop")) for a in [r["sensitivity"]["B1"][key]]]),
    ("BEAR",[(key,r["configuration"][key]) for key in ("F1","F2")]),
    ("CLOCK",[(label,r["configuration"][key]) for label,key in (("2.5 ATR swing","B1"),("2.5 ATR same day","duration_only"),("1.5 ATR swing","cap_only"),("1.5 ATR same day (G1)","G1"))])]:
    s=s.replace(f"<!-- {tag} -->", table(h,[format_row(f"{label} · {k}",m) for label,a in vals for k,m in a.items()]))
reg=table(("Portfolio period","Trades","Gross R","Cost R","Net R","Gap-exit net R","Median ATR/price","Overlapping trades"),[
    (a["period"],a["n"],f'{a["gross_R"]:+.2f}',f'{a["cost_R"]:.2f}',f'{a["net_exact"]:+.2f}',f'{a["gap_net"]:+.2f}',f'{a["median_atr_pct"]:.3%}',r["portfolio_overlap"][a["period"]]) for a in r["regime_portfolio"]])
family=table(("Setup period","Immediate n / R","Retest n / R","Continuation n / R"),[
    (era,*[f'{a["n"]} / {a["net_exact"]:+.2f}' for fam in ("immediate","retest","continuation") for a in r["breakdowns"]["B1"] if a["period"]==era and a["path"]==fam]) for era in ("2016–2018","2019–2021")])
p.write_text(s.replace("<!-- REGIME -->",reg+"\n\n"+family))
