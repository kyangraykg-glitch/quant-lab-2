"""Fixed, earliest filled example per pathway, for recognition review only."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
import pandas as pd


def main(root,out):
    with PdfPages(out/"chart_checks.pdf") as pdf:
        for path in ("immediate","retest","continuation"):
            trades=pd.read_csv(out/f"{path}_setup.csv.gz")
            r=trades.sort_values(["t","instrument","opp"]).iloc[0]
            utc=pd.Timestamp(int(r.t),tz="UTC")
            et=utc.tz_convert("America/New_York")
            raw=pd.read_csv(root/"data/cache/lab5"/f"{r.instrument}_sip_split_1m_{et.year}.csv.gz",index_col="start")
            raw.index=pd.to_datetime(raw.index,utc=True).tz_convert("America/New_York")
            # Same day RTH, completed candles only; context EMAs are recorded
            # from the full native engine history rather than regenerated here.
            piv=raw.loc[(raw.index>=et.normalize()+pd.Timedelta(hours=9,minutes=30)) & (raw.index<et)]
            bars=piv.resample("15min",closed="left",label="right").agg(
                {"open":"first","high":"max","low":"min","close":"last"}).dropna()
            assert bars.index[-1]==et and abs(bars.close.iloc[-1]-r["close"])<1e-8
            fig,ax=plt.subplots(figsize=(9,5))
            for i,b in enumerate(bars.itertuples()):
                col="#167671" if b.close>=b.open else "#bb5353"
                ax.vlines(i,b.low,b.high,color=col,lw=.9)
                ax.add_patch(Rectangle((i-.28,min(b.open,b.close)),.56,max(abs(b.open-b.close),.004),color=col))
            ax.axhline(r["T"],linestyle="--",color="#4b7294",label="Arm trigger")
            ax.axhline(r["I"],linestyle=":",color="#a26e21",label="Structural invalidation")
            if pd.notna(r.boundary):
                ax.axhline(r.boundary,linestyle="-.",color="#735888",label="Origin boundary")
            ax.scatter(len(bars)-1,r["close"],color="#172d46",zorder=5,label="Confirmed close")
            ticks=list(range(0,len(bars),max(1,len(bars)//6)))
            ax.set_xticks(ticks,[bars.index[i].strftime("%H:%M") for i in ticks])
            ax.set_title(f"{path.title()} | {r.instrument} | {et:%Y-%m-%d %H:%M} ET",loc="left",fontweight="bold")
            ax.set_xlabel(f"Completed candles  •  1H {r.structure_1h}  •  4H {r.structure_4h}")
            ax.set_ylabel("USD")
            ax.legend(loc="best",fontsize=8)
            fig.text(.10,.013,f"EMA5/9/20 at decision: {r.ema5:.2f} / {r.ema9:.2f} / {r.ema20:.2f}    |    {r.opp}",fontsize=8)
            fig.tight_layout(rect=[0,.06,1,1])
            pdf.savefig(fig)
            plt.close(fig)

if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
