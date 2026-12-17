"""Tagesbericht: Ampel, Breite, führende Sektoren, Branchen und Themen je Handelstag.

Wird nach jedem Scan unter data/marktbericht/<Kursdatum>.json gespeichert (ein Bericht pro Handelstag,
ein späterer Scan desselben Tages überschreibt ihn). Daraus baut das Markt-Cockpit den Wochenverlauf.
"""
from __future__ import annotations

import json
import os


def make(res: dict, groups: dict | None, tracker: dict | None) -> dict:
    m = res.get("market") or {}
    b = res.get("breadth") or {}
    rep = {"date": res.get("last_date"), "ampel": m.get("state"),
           "best": b.get("best_now"), "tt": b.get("tt_now"),
           "best_new": b.get("best_new", []), "best_out": b.get("best_out", [])}
    if groups and not groups.get("error"):
        sec = [s for s in groups.get("sectors", []) if s.get("rank") is not None]
        sec.sort(key=lambda s: s["rank"])
        rep["sectors"] = [{"name": s["sector"], "rank": s["rank"], "p1w": s.get("p1w"), "p1m": s.get("p1m")} for s in sec[:3]]
        ind = [s for s in groups.get("industries", []) if s.get("rank") is not None]
        ind.sort(key=lambda s: s["rank"])
        rep["industries"] = [{"name": s["industry"], "rank": s["rank"], "chg_5": s.get("chg_5"), "p1w": s.get("p1w"),
                              "p1m": s.get("p1m"), "n": s.get("n")} for s in ind[:5]]
    if tracker and tracker.get("themes"):
        th = tracker["themes"]
        rep["themes_w1"] = [t["name"] for t in sorted(th, key=lambda t: -(t.get("w1") if t.get("w1") is not None else -999))[:5]]
        rep["themes_m1"] = [t["name"] for t in sorted(th, key=lambda t: -(t.get("m1") if t.get("m1") is not None else -999))[:5]]
    return rep


def save(folder: str, rep: dict) -> None:
    if not rep.get("date"):
        return
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f"{rep['date']}.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False)


def load(folder: str, n: int = 10) -> list[dict]:
    if not os.path.isdir(folder):
        return []
    out = []
    for f in sorted(x for x in os.listdir(folder) if x.endswith(".json"))[-n:]:
        try:
            with open(os.path.join(folder, f), encoding="utf-8") as fh:
                out.append(json.load(fh))
        except Exception:
            pass
    return out
