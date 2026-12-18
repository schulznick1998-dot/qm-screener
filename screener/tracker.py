"""Theme Tracker (wie Deepvue): feste, gleichgewichtete Aktienkörbe je Thema.

Je Thema: Ø-Performance der Mitglieder heute, seit Eröffnung, 1 Woche, 1 Monat, 3 Monate, seit Jahresbeginn.
„Top 5 in 5 T“ zählt, an wie vielen der letzten 5 Handelstage das Thema unter den 5 besten des Tages war.
Symbole, die in den Kursdaten fehlen (z. B. übernommen), werden still übersprungen.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# key, Name, Symbole (8–15 liquide Aktien, gleich gewichtet)
BASKETS = [
    ("cyber", "Cybersecurity", "CRWD PANW ZS FTNT NET OKTA S QLYS TENB RBRK VRNS CHKP"),
    ("software", "Software", "MSFT ORCL CRM NOW ADBE INTU SNOW DDOG MDB TEAM HUBS WDAY APP SHOP"),
    ("ki", "KI", "NVDA AMD AVGO PLTR AI SOUN BBAI TEM CRWV NBIS ALAB CRDO SMCI"),
    ("semis", "Halbleiter", "NVDA AMD AVGO MU TSM ASML AMAT LRCX KLAC MRVL ARM INTC QCOM TXN ON"),
    ("quantum", "Quantencomputer", "IONQ RGTI QBTS QUBT ARQQ LAES"),
    ("robotics", "Robotik", "ISRG SYM TER ROK SERV RR PDYN ZBRA CGNX TSLA"),
    ("space_def", "Raumfahrt & Rüstung", "RKLB ASTS LUNR PL RDW KTOS AVAV LMT NOC GD LHX RTX KRMN FLY"),
    ("nuclear", "Nuklear & Uran", "CCJ UEC NXE DNN UUUU LEU OKLO SMR NNE BWXT CEG LTBR"),
    ("solar", "Solar", "FSLR ENPH SEDG RUN NXT ARRY SHLS CSIQ JKS BE PLUG"),
    ("oil", "Öl & Gas", "XOM CVX COP OXY EOG DVN FANG HAL SLB MPC VLO PSX"),
    ("gold", "Gold-Miner", "NEM AEM GOLD KGC AU GFI AGI EGO IAG BTG HMY"),
    ("silver", "Silber-Miner", "PAAS AG HL CDE EXK FSM SVM SSRM USAS ASM"),
    ("crypto", "Bitcoin & Krypto", "MSTR COIN HOOD GLXY CRCL BMNR SBET BLSH GEMI BTCS"),
    ("btc_miner", "Bitcoin-Miner", "MARA RIOT CLSK HUT IREN CIFR WULF BTDR CORZ HIVE"),
    ("biotech", "Biotech", "VRTX REGN AMGN GILD BIIB ALNY INSM MRNA ARGX BMRN NTRA EXEL UTHR"),
    ("genomics", "Genomics", "CRSP NTLA BEAM EDIT TWST PACB ILMN TXG RXRX ABSI"),
    ("medtech", "Medizintechnik", "ISRG BSX SYK MDT ABT EW DXCM PODD GEHC TMDX PEN GMED"),
    ("glp1", "Abnehmmittel (GLP-1)", "LLY NVO VKTX AMGN HIMS GPCR ALT"),
    ("china", "China Internet", "BABA PDD JD BIDU NTES TCOM BILI TME IQ VIPS BEKE YMM"),
    ("social", "Social Media", "META SNAP PINS RDDT MTCH BMBL GRND DJT"),
    ("fintech", "Fintech", "HOOD SOFI AFRM UPST PYPL XYZ NU TOST DAVE CHYM KLAR FOUR"),
    ("banks", "Banken", "JPM BAC WFC C GS MS USB PNC TFC SCHW COF"),
    ("insurance", "Versicherungen", "PGR ALL TRV CB AIG MET PRU HIG ACGL AFL CINF"),
    ("retail", "Einzelhandel", "WMT COST TGT HD LOW TJX ROST BURL DKS ANF AEO URBN"),
    ("restaurants", "Restaurants", "MCD SBUX CMG CAVA WING DPZ YUM DRI TXRH SHAK BROS"),
    ("homes", "Hausbau", "DHI LEN PHM NVR TOL KBH MTH MHO CCS"),
    ("airlines", "Airlines", "DAL UAL AAL LUV ALK JBLU SKYW ULCC"),
    ("travel", "Reisen & Freizeit", "BKNG EXPE ABNB CCL RCL NCLH VIK MAR HLT LVS WYNN MGM"),
    ("utilities", "Versorger", "NEE DUK SO D AEP EXC XEL SRE PCG ED PEG"),
    ("dc_power", "Rechenzentrum & Strom", "VRT ETN GEV VST CEG TLN NRG POWL MOD ANET DLR EQIX APLD"),
    ("materials", "Stahl & Rohstoffe", "NUE STLD CLF MT FCX SCCO AA CMC RS MP TECK"),
    ("transport", "Transport", "UPS FDX UNP CSX NSC ODFL JBHT XPO SAIA CHRW KNX"),
]
MEGA = "AAPL MSFT NVDA GOOGL AMZN META AVGO TSLA"


def _f(x, nd=2):
    return round(float(x), nd) if x is not None and pd.notna(x) and np.isfinite(x) else None


def tracker(df: pd.DataFrame, lm: pd.DataFrame | None = None) -> dict:
    syms = sorted({s for _k, _n, ss in BASKETS for s in ss.split()} | set(MEGA.split()))
    sub = df[df["symbol"].isin(syms)]
    C = sub.pivot_table(index="date", columns="symbol", values="close", aggfunc="last").sort_index()
    O = sub.pivot_table(index="date", columns="symbol", values="open", aggfunc="last").sort_index().reindex_like(C)
    H = sub.pivot_table(index="date", columns="symbol", values="high", aggfunc="last").sort_index().reindex_like(C)
    if len(C) < 30:
        return {"themes": [], "error": "Zu wenig Kursdaten"}
    last = C.iloc[-1]
    n = len(C)
    ret = lambda k: (last / C.iloc[-1 - k] - 1) * 100 if n > k else pd.Series(np.nan, index=C.columns)
    yr = C.index[-1].year
    prev_year = C[C.index.year < yr]
    ytd = (last / prev_year.iloc[-1] - 1) * 100 if len(prev_year) else pd.Series(np.nan, index=C.columns)
    per = pd.DataFrame({
        "d1": ret(1), "open": (last / O.iloc[-1] - 1) * 100, "w1": ret(5), "m1": ret(21), "m3": ret(63), "ytd": ytd,
        "from_high": (last / H.iloc[-252:].max() - 1) * 100, "close": last,
    })
    per = per[last.notna()]
    daily = C.pct_change(fill_method=None) * 100
    # Tages-Ø je Thema für die letzten 5 Tage
    day_avg = pd.DataFrame({k: daily[[s for s in ss.split() if s in daily.columns]].iloc[-5:].mean(axis=1)
                            for k, _n, ss in BASKETS})
    top5 = day_avg.apply(lambda r: r.rank(ascending=False, method="min") <= 5, axis=1)
    hot = top5.sum()
    extra = {}
    if lm is not None:
        for col in ("rs_rating", "market_cap", "adr_pct", "rmv"):
            if col in lm.columns:
                extra[col] = lm[col]
    def mrow(s):
        r = per.loc[s]
        d = {"symbol": s, **{k: _f(r[k]) for k in ("d1", "open", "w1", "m1", "m3", "ytd", "from_high", "close")}}
        for col, ser in extra.items():
            v = ser.get(s)
            d[col] = _f(v / 1e6, 0) if col == "market_cap" and v is not None and pd.notna(v) else (_f(v, 1) if v is not None else None)
        return d
    rows = []
    for key, name, ss in BASKETS:
        mem = [s for s in ss.split() if s in per.index]
        if not mem:
            continue
        m = per.loc[mem]
        rows.append({"key": key, "name": name, "n": len(mem),
                     **{k: _f(m[k].mean()) for k in ("d1", "open", "w1", "m1", "m3", "ytd")},
                     "up": int((m["d1"] > 0).sum()), "hot5": int(hot.get(key, 0)),
                     "members": [mrow(s) for s in mem]})
    # Rang aus 1W + 1M (wie Branchen), heute und vor 5 Tagen -> Plätze gewonnen
    def theme_rank(L):
        if n <= 22 + L:
            return None
        lc = C.iloc[-1 - L]
        w = (lc / C.iloc[-6 - L] - 1) * 100
        m = (lc / C.iloc[-22 - L] - 1) * 100
        tw = pd.Series({r["key"]: w[[x["symbol"] for x in r["members"]]].mean() for r in rows})
        tm = pd.Series({r["key"]: m[[x["symbol"] for x in r["members"]]].mean() for r in rows})
        return ((tw.rank(pct=True) + tm.rank(pct=True)) / 2).rank(ascending=False, method="min")
    # Wochen-Hitze: in wie vielen der letzten 4 Wochen (je 5 Handelstage) unter den Top 5 Themen der Woche
    if rows and n > 21:
        wk = []
        for w in range(4):
            r_ = (C.iloc[-1 - 5 * w] / C.iloc[-6 - 5 * w] - 1) * 100
            wk.append(pd.Series({r["key"]: r_[[x["symbol"] for x in r["members"]]].mean() for r in rows}).rank(ascending=False, method="min") <= 5)
        hotw = pd.concat(wk, axis=1).sum(axis=1)
        for r in rows:
            r["hot4w"] = int(hotw.get(r["key"], 0))
    if rows:
        now, before = theme_rank(0), theme_rank(5)
        for r in rows:
            k = r["key"]
            r["rank"] = int(now[k]) if now is not None and pd.notna(now.get(k)) else None
            r["chg_5"] = int(before[k] - now[k]) if now is not None and before is not None and pd.notna(now.get(k)) and pd.notna(before.get(k)) else None
    mega = [mrow(s) for s in MEGA.split() if s in per.index]
    return {"themes": rows, "mega": mega, "last_date": str(C.index[-1].date()),
            "days": [str(d.date()) for d in day_avg.index]}
