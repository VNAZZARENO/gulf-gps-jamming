"""Textes de la page. Chaque chiffre vient de output/results.json."""
import numpy as np
import pandas as pd

import config as C

ZN = [("gulf", "Gulf and Hormuz"), ("hormuz", "Hormuz alone"), ("redsea", "Red Sea"), ("eastmed", "Eastern Mediterranean"), ("baltic", "Baltic"), ("blacksea", "Black Sea"), ("texas", "Texas")]
MON = "January February March April May June July August September October November December".split()


def words(R):
    s = lambda x, k=1: ("\u2212" if round(100 * x, k) < 0 else "+") + f"{abs(100 * x):.{k}f}%"
    p = lambda x, k=0: f"{100 * x:.{k}f}%"
    pv = lambda x: "below 0.001" if x < .001 else f"{x:.2f}"
    day = lambda t: f"{pd.Timestamp(t).day} {MON[pd.Timestamp(t).month - 1]}"
    yn = lambda b: "Pass" if b else "Fail"
    k2, k3, on, bl, sc, rx = R["k2"]["5"], R["k3"]["5"], R["onsets"], R["blind"], R["score"], R["reaction"]
    lo, hi = k2["gain"] - 1.96 * k2["gain_se"], k2["gain"] + 1.96 * k2["gain_se"]
    eve = [o["J"][13] for o in on]
    e5, eo = R["events"]["ab5"], R["events"]["abopen"]
    sw = R["switch_on"]
    L = R["leadlag"]
    L["max"] = 0.2
    out = sum(1 for a, l, h in zip(L["r"], L["lo"], L["hi"]) if a < l or a > h)
    i0 = L["k"].index(0)
    ovx = {h: 1 - R["k2"][h]["qlike0"] / R["vs_har"][h]["qlike0"] for h in ("1", "5", "22")}      # mêmes séances
    rev = R["reverse"]["22"]
    sh = R["shocks"]

    facts = [(p(eve[1], 1), f"of Gulf aircraft jammed on {day('2026-02-27')} 2026, the eve of the strikes on Iran. On {day('2025-06-12')} 2025, the eve of the previous war: {p(eve[0], 1)}"),
             (s(k2["gain"]), f"accuracy lost or gained when Gulf jamming joins a five-session forecast of Brent variance: slightly worse (95% interval {s(lo)} to {s(hi)})"),
             (f"{bl['longest']} days", f"with too few aircraft over the Gulf to read the index, from {day(bl['start'])} to {day(bl['end'])} 2026. The emptiest day kept {p(bl['traffic_min'])} of normal traffic"),
             (str(R["events"]["n"]), "independent jumps in Gulf jamming in almost five years, against the eight needed to judge what follows one")]
    zone = {k: v["5"]["gain"] for k, v in R["zones"].items()}
    best = max((z for z in C.CONTROLS), key=lambda z: zone[z])
    rows = "\n".join("<tr><td>" + n + "</td>" + "".join(f"<td>{s(R['zones'][z][h]['gain'])} <span class='pv'>({R['zones'][z][h]['cw_p']:.2f})</span></td>" for h in ("1", "5", "22")) + "</tr>" for z, n in ZN)
    rows += "\n<tr><td>For scale: OVX added to past volatility</td>" + "".join(f"<td>{s(ovx[h])}</td>" for h in ("1", "5", "22")) + "</tr>"
    k1 = R["k1"]
    k10 = k1["sens"]["10"]
    crit = [("The index sees Gulf interference incidents dated by public sources", "70% of incidents, p below 0.05", f"{int(round(k1['share'] * k1['n']))} of {k1['n']} ({p(k1['share'])}), p {pv(k1['p'])}; {k10['hits']} of {k10['n']}, p {pv(k10['p'])}, on a looser history rule", sc["K1"]),
            ("Five-session Brent variance forecast, on top of past volatility and OVX", "error down 2%, corrected p below 0.05", f"error up {p(-k2['gain'], 1)}, p {pv(k2['holm'])} ({int(k2['n'])} sessions)", sc["K2"]),
            ("Same forecast without the 2026 crisis", "error down, p below 0.10", f"error up {p(-k3['gain'], 1)}, p {pv(k3['cw_p'])}", sc["K3"]),
            ("Gulf beats time-shifted copies of itself and every other region", f"above {s(R['placebo']['q95'])} and above each region", f"{s(k2['gain'])}; {dict(ZN)[best]} reaches {s(zone[best])}", sc["K4"]),
            ("Excess Brent variance in the five sessions after a jump in jamming", "interval above zero, 8 episodes", f"log excess {e5['mean']:+.2f} ({e5['ci'][0]:+.2f} to {e5['ci'][1]:+.2f}), {e5['n']} episodes".replace("-", "\u2212"), sc["K5"])]
    assert len(sw) == 2
    j = [x for x in sw if x["date"] == "2026-07-01"]
    others = [x for x in sw if x["date"] != "2026-07-01"]
    t = dict(
        facts="\n".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in facts),
        question="<p>A jammer has to be switched on before it can protect a base or blind a drone. If that happens ahead of an attack, the sky over the Gulf would show it before the oil market does, and anyone quoting Brent options would want to know.</p>"
                 "<p>The alternative is that markets and jammers react to the same news, and that OVX, the implied volatility of oil, already carries everything the map can say.</p>",
        method=f"<p>Each day gives, for every hexagon about 45 km across, how many aircraft reported a good or a bad position. The index is the share of bad readings over the Gulf, after removing one bad aircraft per hexagon as a guard against false alarms. A sky with under {p(C.MIN_TRAFFIC)} of its normal traffic counts as missing.</p>"
               f"<p>The forecast target is Brent variance from daily price ranges. The benchmark uses past volatility over 1, 5 and 22 sessions plus OVX, refitted each day on the past alone, over {int(k2['n'])} sessions from 2023 to 2026. Each file appears just after midnight UTC, so a forecast made at the close uses the previous day's map.</p>",
        onsalt="Bar charts around 13 June 2025, 28 February 2026 and 8 July 2026. Jamming is near zero before the two wars and rises from the first day. It rises a week before the truce collapses.",
        onstext=f"Both wars began under a clean sky: over the seven days before, the index averaged {p(on[0]['before'], 2)} and {p(on[1]['before'], 2)}. On 13 June 2025 Brent had traded {p(rx['june_high_pct'])} above its last close before that day's map was public. "
                f"In 2026 Brent reopened {p(rx['mar_open_pct'])} higher while the map went dark, because airliners had left. July 2026 is the exception: jamming returned on 1 July, a week before the truce collapsed and six days before Brent jumped. "
                f"Brent variance then ran at {np.exp(j[0]['ab5']):.1f} times its five-session forecast. The only other switch-on of that size, on {day(others[0]['date'])} 2026, was followed by {np.exp(others[0]['ab5']):.2f} times the forecast.",
        leadalt=f"Correlogram from 15 sessions of volatility lead to 15 sessions of jamming lead. All correlations lie between {min(L['r']):.2f} and {max(L['r']):.2f}.",
        leadtext=f"<p>No gap stands out. The same-session correlation is {L['r'][i0]:.2f}. {out} of {len(L['r'])} bars leave the band, by a hair: the tallest reaches {max(abs(v) for v in L['r']):.2f}, and in one chance draw out of twenty the tallest of {len(L['r'])} passes {L['joint95']:.2f}.</p>"
                 f"<p>Running the forecast the other way, with volatility and OVX predicting jamming, cuts the error by {p(rev['gain'], 1)} at 22 sessions (p {pv(rev['cw_p'])}), which is also too weak to call.</p>"
                 f"<p>Among the {sh['n']} largest surprises in Brent volatility since June 2022, {sh['q90_before']['n']} have readable jamming data for the three days before. Jamming was unusually high ahead of {sh['q90_before']['k']}, about {round(sh['q90_before']['base'] * sh['q90_before']['n'])} would be expected by luck.</p>",
        oos=rows,
        oostext=f"Adding Gulf jamming makes every horizon worse. OVX alone improves on past volatility by {p(ovx['5'])} at five sessions, on the same dates: the option market already holds the useful part. Across the full grid of {R['grid']['n']} variants (regions, index versions, horizons, Brent and WTI), {R['grid']['bh05'] or 'none'} survive{'s' if R['grid']['bh05'] == 1 else ''} a 5% false-discovery correction.",
        crit="\n".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{yn(d)}</td></tr>" for a, b, c, d in crit),
        verdict={"KILL": "Kill as a volatility signal. Jamming over the Gulf arrives with the war, and OVX already prices the tension.", "CONDITIONNEL": "Conditional.", "GO": "Go."}[sc["verdict"]],
        desk=f"<p>For someone quoting oil options with inventory, a jump on this map is no reason to widen beyond what OVX implies. The news reaches the price within hours; the map follows a day later and goes dark when the airspace closes.</p>"
             f"<p>The test could detect a gain of about {p(R['power']['mde'], 1)} with 80% power, so a true gain at the 2% bar could be missed. Two wars and one truce are too few to rule out a warning next time.</p>",
        limits="\n".join(f"<li>{x}</li>" for x in [
            f"The file for 28 February 2026, the first day of the war, is incomplete at the source: it holds about a fifth of a normal day worldwide. The index is missing on {bl['days']} of {bl['total']} days.",
            "Bad position reports have several causes, and spoofing that gives a confident false position can pass as good. The data show aircraft at altitude, while maritime alerts describe ships.",
            "Coverage depends on volunteer receivers, and is thin over the Red Sea and southern Iran.",
            "Gulf jamming stayed near zero from 2022 to May 2025, so those years teach the model little about jamming.",
            f"Traffic was first compared with its 60-day median, which let a month of empty sky become normal. A one-year median was added after the first run; the original rule gives {s(R['ref60']['5']['gain'])}, against {s(k2['gain'])} here.",
            f"The incident test turns on 8 July 2026. After two months of near-empty sky, its 60-day history holds about twenty readable days. Asking for 20 of them scores a miss, asking for 10 scores a hit and the test passes. The volatility tests are unaffected.",
            "The day-by-day charts, the two switch-ons and the list of volatility surprises were added after seeing the data. They play no part in the outcome.",
            "Brent prices are the CME-listed Brent future from a free daily feed, checked against hourly WTI (correlation of log variance " + f"{R['vol_check']['gk_brent~h_wti']:.2f}).",
        ]),
        sources="Sources: aircraft navigation accuracy from <a href='https://gpsjam.org'>GPSJAM</a>, built on ADS-B Exchange and airplanes.live; prices and OVX from Yahoo Finance; ship transits from IMF PortWatch; coastlines from Natural Earth; incidents from UKMTO, JMIC, gCaptain, Inside GNSS, Safety4Sea and TheOpsCon. Period: 14 February 2022 to 22 December 2026.")
    opts = dict(open="2026-07-08", clip=dict(
        range=["2026-01-01", "2026-12-21"], jmax=.3, vmax=2.4, fs=43, fade=.955,
        title=[["GPS jamming gave ", 0], ["no warning", 1], [" of war", 0]],
        keys=[[0, "2026-01-29"], [.17, "2026-02-26"], [.21, "2026-02-27"], [.29, "2026-02-27"], [.40, "2026-03-12"], [.58, "2026-07-01"], [.63, "2026-07-08"], [.68, "2026-07-10"], [.88, "2026-12-21"], [1, "2026-12-21"]],
        caps=[["2022-01-01", "Before the war"], ["2026-02-27", "Eve of the strikes on Iran"], ["2026-02-28", "War: airliners leave the Gulf"], ["2026-04-08", "Ceasefire, few aircraft"], ["2026-06-17", "Truce signed"], ["2026-07-01", "Jamming returns"], ["2026-07-08", "The truce collapses"], ["2026-08-01", "Jamming stays"]]))
    return t, opts
