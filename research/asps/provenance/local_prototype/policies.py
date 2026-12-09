"""Experimental rules, not promoted. No dependency on historical data."""
import math

def risk_allowed(fill, stop, atr, direction, policy):
    if direction not in (-1,1) or not all(map(math.isfinite,(fill,stop,atr))) or atr<=0:
        return False
    r=(fill-stop)*direction/atr
    if policy=='V5_A': return r>1
    if policy=='V5_B': return 1<r<=1.5
    raise ValueError(policy)

def penetration(lows, highs, edge, atr, direction):
    # Match V4 export: includes original break candle, not just active retest.
    if atr<=0 or direction not in (-1,1): raise ValueError('invalid context')
    return max(0,(edge-min(lows))/atr if direction==1 else (max(highs)-edge)/atr)

def retest_allowed(note, depth):
    return note!='retest' or (math.isfinite(depth) and depth<=.5)

def protect_scan(bars, fill, stop, target, direction, cost=0, confirmed=None):
    """Synthetic minute scanner. bars=(open,high,low). Last bar is time exit.
    Stop changes effective NEXT bar; confirmed maps minute index to already-confirmed swing stop.
    None means breakeven policy; mapping means structural policy. Original risk fixed.
    """
    risk=(fill-stop)*direction
    if risk<=0 or direction not in (-1,1) or cost<0: raise ValueError('invalid risk')
    armed=False
    for i,(o,h,l) in enumerate(bars[:-1]):
        if i and (o-stop)*direction<=0: return o,i,'stop_gap'
        if i and (o-target)*direction>=0: return o,i,'target_gap'
        if (l<=stop if direction==1 else h>=stop): return stop,i,'stop'
        if (h>=target if direction==1 else l<=target): return target,i,'target'
        armed |= ((h-fill if direction==1 else fill-l)>=.5*risk)
        if armed:
            candidate=fill+direction*cost if confirmed is None else confirmed.get(i)
            if candidate is not None and (candidate-stop)*direction>0 and (target-candidate)*direction>0:
                stop=candidate
    return bars[-1][0],len(bars)-1,'time'
