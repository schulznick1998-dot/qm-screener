"""Markt-Breite nach Minervini: Wie viele Aktien erfüllen jeden Tag das Trend-Template?

Zwei Zählungen je Handelstag (rückwirkend über die gespeicherten Kurse):
- „tt“:   klassisches Trend-Template (Kurs > SMA 50 > 150 > 200, 200er steigt seit 1 Monat,
          ≥ 30 % über 52W-Tief, ≤ 25 % unter 52W-Hoch, RS-Rating ≥ 70), Kurs ≥ 10 $, ≥ 5 Mio. $ Umsatz.
- „best“: „Beste der Besten“ = Trend-Template mit RS ≥ BEST["rs"], ≤ BEST["from_high"] % unter dem Hoch,
          ≥ BEST["dvol"] $ Umsatz, ADR ≥ BEST["adr"] %. Gleiche Regeln wie die Scan-Vorlage „beste“.
Wenige Treffer = schwacher Markt unter der Haube, viele = breiter, gesunder Aufwärtsmarkt.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .scan import RS_WEIGHTS

BEST = {"rs": 95, "from_high": 10.0, "dvol": 20e6, "adr": 3.5, "price": 10.0}


def _rs_rank(C: pd.DataFrame, is_stock: pd.Series) -> pd.DataFrame:
    """RS-Rating 1–99 für jeden Tag (gleiche Formel wie im Scan)."""
    num = pd.DataFrame(0.0, index=C.index, columns=C.columns)
    den = pd.DataFrame(0.0, index=C.index, columns=C.columns)
    for k, w in RS_WEIGHTS:
        ratio = C / C.shift(k)
        ok = ratio.notna()
        num += (w * ratio).where(ok, 0.0)
        den += ok * w
    score = (num / den).where(den > 0)
    score = score.where(C.shift(63).notna())
    ref = score.loc[:, is_stock.reindex(score.columns).fillna(False).values]
    pct = ref.rank(axis=1, pct=True)
    # Nicht-Aktien (ETFs) bekommen kein Rating
    return (pct * 98 + 1).round().clip(1, 99).reindex(columns=C.columns)


def breadth_history(df: pd.DataFrame, shares: dict | None, days: int = 120) -> dict:
    w = {k: df.pivot_table(index="date", columns="symbol", values=k, aggfunc="last").sort_index()
         for k in ("high", "low", "close", "volume")}
    H, L, C, V = w["high"], w["low"], w["close"], w["volume"]
    if len(C) < 230:
        return {"error": "Zu wenig Kursgeschichte (mind. ca. 1 Jahr nötig)."}
    is_stock = pd.Series({s: (s in shares) if shares else True for s in C.columns})
    s50 = C.rolling(50).mean()
    s150 = C.rolling(150).mean()
    s200 = C.rolling(200).mean()
    hi52 = H.rolling(252, min_periods=200).max()
    lo52 = L.rolling(252, min_periods=200).min()
    enough = C.rolling(222, min_periods=222).count() >= 222
    dvol = (C * V).rolling(20).mean()
    adr = 100 * ((H / L).rolling(20).mean() - 1)
    rs = _rs_rank(C, is_stock)
    above_low = (C / lo52 - 1) * 100
    from_high = (C / hi52 - 1) * 100
    base = (enough & (C > s50) & (C > s150) & (C > s200) & (s50 > s150) & (s50 > s200) & (s150 > s200)
            & (s200 > s200.shift(22)) & (above_low >= 30))
    stock_mask = is_stock.reindex(C.columns).fillna(False).values
    tt = base & (from_high >= -25) & (rs >= 70) & (C >= 10) & (dvol >= 5e6)
    best = (base & (from_high >= -BEST["from_high"]) & (rs >= BEST["rs"]) & (C >= BEST["price"])
            & (dvol >= BEST["dvol"]) & (adr >= BEST["adr"]))
    tt_n = tt.loc[:, stock_mask].sum(axis=1).iloc[-days:]
    best_n = best.loc[:, stock_mask].sum(axis=1).iloc[-days:]
    # nur Tage, an denen die Rechnung schon vollständig war (222 Tage Vorlauf)
    valid = enough.sum(axis=1).iloc[-days:] > 0
    tt_n, best_n = tt_n[valid], best_n[valid]
    if not len(tt_n):
        return {"error": "Zu wenig Kursgeschichte."}

    # Neu dabei / rausgefallen (heute gegen den letzten Handelstag)
    bt = best.loc[:, stock_mask]
    today, prev = bt.iloc[-1].fillna(False).astype(bool), bt.iloc[-2].fillna(False).astype(bool)
    best_new = sorted(today.index[today & ~prev])
    best_out = sorted(today.index[prev & ~today])

    def chg(s, k):
        return int(s.iloc[-1] - s.iloc[-1 - k]) if len(s) > k else None

    return {"dates": [str(d.date()) for d in tt_n.index], "tt": [int(x) for x in tt_n], "best": [int(x) for x in best_n],
            "tt_now": int(tt_n.iloc[-1]), "best_now": int(best_n.iloc[-1]),
            "tt_chg5": chg(tt_n, 5), "best_chg5": chg(best_n, 5), "tt_chg21": chg(tt_n, 21), "best_chg21": chg(best_n, 21),
            "best_max": int(best_n.max()), "tt_max": int(tt_n.max()), "rules": BEST,
            "best_list": sorted(today.index[today]), "best_new": best_new, "best_out": best_out}
