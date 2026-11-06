# battery-anomaly-chamber

IoT-based battery environmental test chamber: a low-cost ESP32 climate chamber that holds a single 18650 lithium-ion cell at a chosen temperature and humidity while logging voltage, current, surface temperature, swelling and gas venting over Wi-Fi. The work adds weather replay (real hourly climate data from a chosen city and day replayed inside the chamber), in-chamber health monitoring, a thermal fingerprint from the chamber's own heat steps, and a first-order Thevenin ghost curve that raises an alert when measured voltage drifts from the model.

Deliverables here are the IEEE paper, the project report and the presentation deck, each with its full source tree. Hardware validation is described as under way; figures that need real V1 measurements are left as neutral frames, listed in [PLACEHOLDERS.md](PLACEHOLDERS.md).

## Authors

Francis Reuben R, Avaneesh Rajesh Shetty, Mohammed Affan Khan, Vivek Gowda BN.
School of Computer Science and Engineering, RV University, Bengaluru 560059, India.
Guide: Dr. Sheela S, Assistant Professor, SoCSE, RVU.

## Repository layout

| Path | Contents |
| --- | --- |
| `docs/paper/` | IEEE conference paper, built PDF |
| `docs/report/` | Project report, built `.docx` and `.pdf` |
| `docs/presentation/` | Project deck, built `.pptx` and `.pdf` |
| `src/paper/` | LaTeX source (`paper.tex`, `refs.bib`, IEEEtran class/bst), simulation code (`paper_sims.py`), vector figures, `results.json` |
| `src/report/` | Report generator: `content.js` (all text), `refs.js`, `build.js` (docx layout), `figs.py` (figures), `make.py` (two-pass TOC/page-number pipeline), real NASA POWER weather in `data/` |
| `src/presentation/` | `build_ppt.py` (native shapes, no images for diagrams), template art in `tpl/` |
| `archives/` | Original source zip bundles, kept unmodified for provenance |

Documents under `docs/` are build output. Edit the sources under `src/` and rebuild; do not hand-edit the `.docx`, `.pptx` or `.pdf` files.

## Build

Paper, from `src/paper/`:

```
python3 paper_sims.py      # regenerates figures and results.json
pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper
```

Report, from `src/report/`:

```
python3 figs.py            # figures into figs/
python3 make.py            # docx -> pdf, iterates until TOC page numbers are stable
```

`build.js` needs the `docx` module (`npm install docx`); `make.py` shells out to `node`, `soffice`, `pdfinfo` and `pdftotext`; `figs.py` needs numpy and matplotlib with a Liberation Serif font installed.

Presentation, from `src/presentation/`:

```
python3 build_ppt.py       # writes Battery_Test_Chamber_Presentation.pptx and placeholders.json
```

Needs `python-pptx` and `lxml`; figures are read from `../report/figs/` and paper numbers from `../paper/results.json`.

## Results quoted in the documents

All quantitative claims are simulation output from the stated lumped models in Table III of the paper, with real NASA POWER (MERRA-2) hourly weather for Delhi (28 May 2024) and Bengaluru (29 April 2024). No hardware measurement is reported. Key numbers: split-range PID held 40 C with 0.03 K RMS error against 0.46 K for on/off control; overshoot rose to 2.7 K when the plant was twice as slow as assumed; weather replay stayed under 1 K RMS error up to four-fold time compression; a single load-step resistance estimate carried about 10.6 mOhm noise at 3 mV voltage noise, needing roughly 15 averaged pulses to resolve the 25 C to 40 C resistance change.

## License

No license is granted for reuse. Contact the authors for permission.
