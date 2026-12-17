# Fox Point Hurricane Barrier closures (Providence, RI), 2010–2025

Will the Fox Point Hurricane Barrier close for flood control on this high tide?

`out/barrier_hw.csv` has one row per predicted high tide at NOAA tide gauge 8454000 (Providence), 2010–2025: 11,324 tides. Inputs are tide, surge, wind and pressure observed three hours before high water. The label, `closed_flood_control`, comes from the barrier's gate log: 115 tides (about 1%).

By Liam Freaney ([liamfreaney.com](https://liamfreaney.com), ORCID [0009-0006-9591-0446](https://orcid.org/0009-0006-9591-0446)).

## Sources
- **Gate log:** U.S. Army Corps of Engineers operations records for the barrier, released under FOIA and transcribed by the author: `data/fox-point-closures-2010-2025.csv`, also published at DOI [10.5281/zenodo.25019316](https://doi.org/10.5281/zenodo.25019316).
- **Water and weather:** NOAA CO-OPS, station 8454000: verified hourly heights, hourly and high/low predictions (feet, MLLW), hourly wind and air pressure. Public domain.

## How the rows are built
- One row per predicted high water (NOAA harmonic predictions, UTC).
- t0 = three hours before predicted high water. Every input is at or before t0, so it would have been known in time to act.
- Surge = observed minus predicted hourly height. Readings are matched to the nearest hour within 40 minutes, otherwise left blank (about 1–2% per column).
- `closed_flood_control` = 1 when a flood-control closure in the log overlaps the window from three hours before to three hours after the high water. Log times are local clock time (midnight is written 24:00) and are converted to UTC.
- Two flood-control closures in December 2023 were logged without gate times: the day's highest observed high water is labeled 1 and `label_note` says so.
- `closed_waterfire` marks closures for WaterFire, a downtown arts event, not flood control. Pump tests are not used.
- `obs_peak_ft` is measured after t0. It is there for checking, not as a model input.

## Suggested use
Split by time: train 2010–2021, test 2022–2025 (6 positives). Report average precision as well as ROC AUC. A logistic regression on six inputs gives ROC AUC 0.99 and average precision 0.68 on that split.

## Rebuild
```
python build.py   # fetches NOAA data into cache/, writes out/barrier_hw.csv and out/BUILD.txt
```
Needs pandas and numpy, and curl on the path.

## Columns
| Name | Description | Units |
|---|---|---|
| hw_time_utc | Predicted high water | UTC |
| pred_hw_ft | Predicted high-water height | ft MLLW |
| month, hour_local | Month and hour of high water, local | |
| obs_ft_t0, pred_ft_t0 | Observed and predicted level at t0 | ft MLLW |
| surge_ft_t0 | Observed minus predicted at t0 | ft |
| surge_ft_t0_minus6h | Surge six hours before t0 | ft |
| surge_max_ft_prev24h | Highest surge in the 24 h before t0 | ft |
| wind_speed_kn_t0, wind_dir_deg_t0, wind_gust_kn_t0 | Wind at t0 | knots, degrees |
| wind_speed_mean_kn_prev6h | Mean wind speed, 6 h before t0 | knots |
| pressure_mb_t0 | Air pressure at t0 | mb |
| pressure_change_mb_prev12h | Pressure change, 12 h before t0 | mb |
| obs_peak_ft | Observed peak within 90 min of high water (post-hoc) | ft MLLW |
| closed_flood_control | Target: gates closed for flood control | 0/1 |
| closed_waterfire | Gates closed for WaterFire | 0/1 |
| label_note | Day-level label note | text |

## License
Data: CC BY 4.0. Code: MIT.

The join, labels and this README were prepared with AI assistance (Claude, Anthropic) and checked by the author.
