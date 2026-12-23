# Gulf GPS Jamming

<p align="center"><a href="output/clip.mp4"><img src="output/clip.gif" width="640" alt="Map of GPS jamming over the Gulf during 2026, with oil volatility below"></a></p>

Does the GPS jamming suffered by aircraft over the Gulf announce oil volatility, or does it arrive with the news? Daily jamming maps from
February 2022 to December 2026, tested against Brent variance and OVX with thresholds fixed in advance.

## Result
**Kill as a volatility signal.** The four volatility tests fail. The measurement test fails by one incident and passes under a looser history rule.

| Test | Required | Obtained | Outcome |
|---|---|---|---|
| Index above its 60-day 90th percentile during dated GNSS incidents | 70% of incidents, p below 0.05 | 4 of 7 (57%), p 0.10; 5 of 7, p 0.02, if ten readable days of history are enough | Fail, borderline |
| Five-session Brent variance forecast on top of past volatility and OVX, 848 sessions out of sample | QLIKE down 2%, Holm p below 0.05 | up 2.6% (95% interval of the gain: -5.3% to +0.2%), p 1.00 | Fail |
| Same forecast without the 2026 crisis | gain above zero, p below 0.10 | up 3.3%, p 0.84 | Fail |
| Gulf against time-shifted copies and five other regions | above +1.2% and above each region | -2.6%, eastern Mediterranean +0.5% | Fail |
| Excess variance in the five sessions after a jump in jamming | interval above zero, 8 episodes | +0.24 log points (-0.03 to +0.69), 3 episodes | Fail |

What the data show:
- **Both wars began under a clean sky.** Share of Gulf readings degraded: 0.12% on 12 June 2025 and 0.01% on 27 February 2026, the eve of each.
- **The instrument goes blind when it matters.** From 28 February to 28 April 2026 too few airliners flew over the Gulf to read the index
  (2% of normal traffic on the emptiest day). The source file for 28 February is itself incomplete.
- **One counter-example.** Jamming returned on 1 July 2026, a week before the truce collapsed and six days before Brent jumped. It was found after
  seeing the data; the only other switch-on of that size, on 16 October 2026, was followed by variance in line with its forecast.
- **OVX holds the useful part.** On the same dates it cuts the error of a past-volatility forecast by 27% at five sessions.
- None of 336 variants survives a 5% false-discovery correction.

Power: the test detects a gain of about 3.5% four times out of five, so a true gain at the 2% bar could be missed.

## How it works
1. `data/gpsjam.py` downloads one file per day, one request at a time, and keeps the hexagons of seven regions plus the map frame.
2. `analysis/index.py` builds the index: bad aircraft (less one per hexagon) over all aircraft. Under 30% of usual traffic, or under half of the
   usual hexagons in use, the day is missing. Usual traffic is the higher of the past 60-day and 365-day medians.
3. `analysis/vol.py` turns daily ranges into Garman-Klass variance; checked against hourly WTI.
4. `analysis/forecast.py` runs expanding-window HAR forecasts, QLIKE, Clark-West and Newey-West errors.
5. `analysis/run.py` runs every test and writes `output/results.json` and `output/grid.csv`. A forecast at the close of session T uses the map of
   day T-1, because each map is published just after midnight UTC.

## Run
```
uv venv .venv && source .venv/bin/activate && uv pip install -r requirements.txt
python3 main.py fetch      # about 45 minutes the first time, resumes if stopped
python3 main.py analyze    # about 3 minutes
python3 main.py viz        # visualization/index.html
python3 main.py clip       # output/clip.mp4, output/poster.png
python3 -m pytest -q
```

## Sources
- GPSJAM (gpsjam.org), built on ADS-B Exchange and airplanes.live. The site states no licence and no restriction; raw files
  are kept out of this repository's deliverables. The single-source series is used throughout.
- Yahoo Finance (BZ=F, CL=F, ^OVX, tanker and Gulf equity tickers), IMF PortWatch (Hormuz transits), Natural Earth (coastlines).
- Incident dates: UKMTO, JMIC, gCaptain, Inside GNSS, Safety4Sea, TheOpsCon, with links in `data/incidents.csv` and `data/timeline.csv`.

The plan and its thresholds were written before the history was downloaded: `initial_plan.md`. Deviations are dated in `CHANGELOG.md`. Both are in French.

## Published files

Code, tests, results, clip and poster. The daily maps of GPSJAM and the interactive page that embeds them stay local; `main.py` rebuilds them. Map data in the clip: GPSJAM.

---

One of fifteen projects on public data. The others: [vincent.nazzareno.fr](https://vincent.nazzareno.fr/en/#numbers).
