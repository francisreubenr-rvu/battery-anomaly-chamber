<p align="center">
  <img src="docs/images/banner.webp" alt="Battery Anomaly Chamber. A small box that puts one battery cell through a real day's weather, and watches for trouble. The chart shows Delhi on 28 May 2024 reaching 48.5 °C, with the chamber holding at its 45 °C limit." width="100%">
</p>

This is a low-cost test chamber for a single 18650 lithium-ion cell. An ESP32 holds the box at a chosen temperature and humidity, or replays a real day's weather from a chosen city. While it does, it logs the cell's voltage, current, surface temperature, swelling and gas venting over Wi-Fi.

A simple battery model runs alongside as a ghost of the healthy cell. When the measured voltage drifts away from the ghost, the chamber raises an alert.

**Read it:** [IEEE paper](docs/paper/Battery_Test_Chamber_IEEE_Paper.pdf) · [project report](docs/report/Battery_Test_Chamber_Report.pdf) · [slides](docs/presentation/Battery_Test_Chamber_Presentation.pdf)

## How it's built

| The chamber | The system |
|---|---|
| ![Cross-section of the insulated box with heater, fan, sensors, cell and ice store](docs/images/chamber.webp) | ![Block diagram of the power path, cell bay, sensors, ESP32 and dashboard](docs/images/system.webp) |

## What the simulations show

Every number here is **simulated**. The physical chamber is still being validated, and no hardware measurement is reported yet.

| Question | Result |
|---|---|
| How steady is it at 40 °C? | 0.03 °C RMS error, against 0.46 °C for simple on-off control |
| What if the box is twice as slow as assumed? | It overshoots by up to 2.7 °C |
| Can a day be replayed faster than real time? | Up to four times faster, with under 1 °C RMS error |
| Can one reading spot a worn cell? | No. It takes about 15 averaged pulses to see the resistance change between 25 °C and 40 °C |

| Replaying a Delhi day | Catching a bad contact |
|---|---|
| ![Chamber air following the recorded temperature, limited to 45 °C](docs/images/replay.webp) | ![Share of faults caught within 120 seconds, by fault size and sensor noise](docs/images/detection.webp) |

Weather comes from NASA POWER (MERRA-2): Delhi on 28 May 2024 and Bengaluru on 29 April 2024.

## Rebuild the documents

The files in `docs/` are generated. Edit the sources in `src/` and build again.

**Paper,** from `src/paper/`. Needs numpy, matplotlib, scipy, Graphviz and LaTeX. Run `figs.py` in `src/report/` first, because two diagrams come from there.

```bash
python3 paper_sims.py      # figures and results.json
pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper
```

**Report,** from `src/report/`. Needs numpy, matplotlib, Graphviz, the Liberation Serif font, Node with `npm install docx`, LibreOffice and Poppler.

```bash
python3 figs.py            # figures
python3 make.py            # Word, then PDF, until the page numbers settle
```

**Slides,** from `src/presentation/`. Needs `python-pptx` and `lxml`.

```bash
python3 build_ppt.py
```

## Files

```text
docs/           finished paper, report and slides, plus pictures
src/paper/      LaTeX source, simulations and results
src/report/     report text, layout, figures and weather data
src/presentation/   slide builder
archives/       the original source bundles, unchanged
```

[docs/open-items.md](docs/open-items.md) lists what still waits for the real hardware.

## Authors

Francis Reuben R, Avaneesh Rajesh Shetty, Mohammed Affan Khan and Vivek Gowda BN, School of Computer Science and Engineering, RV University, Bengaluru. Guide: Dr. Sheela S, Assistant Professor.

No license is granted for reuse. Contact the authors for permission.
