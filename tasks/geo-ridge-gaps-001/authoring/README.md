# Recovering disjoint panorama columns

## Source audit

The NPS panorama and USGS 3DEP tile are attributed in NOTICE. The photograph is 16382 × 3748 pixels. Source SHA-256 digests in photo, tile order are

```text
0cea83885e72a64cfb52f4caae92e8849fd2a246d5b7d42b68ad320bf7732b41
4aa4673c9cfc33139c020462c06700c5b7fb2bfd7e4c2cbb39c2287a5a98df3e
```

The tile at the USGS current URL can change. Use the included raster for evaluation. Each integer sample is a decimetre, derived by bilinear resampling in UTM zone 10N onto a 25 m grid. The 28 candidates are the local maxima in 11 × 11 neighbourhoods above 1800 m within the defined search window. The source device fix, with recorded horizontal error of 5 m, lies 10.17 m from one candidate and 335.22 m from the next. The label is determined by the recorded fix. This is a site identification task, with no claim of survey precision.

The six windows are disjoint, full-resolution crops. crops.json gives half-open bounds in original pixel coordinates. Subtraction of left columns supplies the five exact offsets independently of any terrain fit. Seed 340729 shuffles the target order, shuffles the stations and varies the vertical crops. This VLE design uses a different photo from an earlier ALE station-recovery project. It supplies a new raster, a discrete set of camera sites and five missing spacings. No ALE evaluation data or grader are used.

## Reproduction

From the task directory, use Python 3.11, NumPy 1.26.4, SciPy 1.14.1 and Pillow 11.3.0. Only the optional extraction from the original georeferenced tile needs pyproj 3.7.1.

```sh
python authoring/extract.py /path/to/original.jpg /path/to/USGS_1_n47w122.tif /tmp/ridge-rebuild
diff -qr /tmp/ridge-rebuild/assets environment/assets
cmp /tmp/ridge-rebuild/gt.json tests/gt.json
python authoring/recover.py environment/assets > /tmp/ridge-prediction.json
VLE_PRED_FILE=/tmp/ridge-prediction.json VLE_LOG_DIR=/tmp/ridge-log bash tests/test.sh
```

## Evidence from solver inputs alone

Use the dark ridge below the distant pale ranges and cloud bank. For each candidate site, form a profile of maximum apparent elevation from 200 m to 18 km. Search every 0.05 degrees of centre bearing across the stated interval. For each crop, remove its unknown vertical shift and fit a small linear tilt. The six independently minimized, clipped mean absolute residuals sum to 16.64 pixels at the best station, against 20.69 for the runner-up. The script also prints the best alternative residual beyond 1.2 degrees for each fragment. At the winning site, each local fit beats its separated alternative.

Multiplying relative bearing by the stated approximate sampling rate recovers every displacement to within 19 pixels. The rate is a local calibration for this sector of a stitched panorama. Absolute compass metadata is not used. A 25 m terrain cell at 5 km spans about 17 image pixels at this scale. The 48-pixel allowance covers terrain sampling, error in both bearings, stitching and scale uncertainty. It is less than one sixth of a crop width.

The table reports one change per run to the corresponding keyword of recover(). All twelve variants recovered the same correct site.

| Parameter | Values tested | Worst absolute offset error (px) |
| --- | --- | ---: |
| Height bias (m) | -10, +10 | 19 |
| Range step (m) | 10, 40 | 19 |
| Sampling scale (px/degree) | 57, 59 | 41 |
| Grayscale threshold | 108, 140 | 19 |
| East shift (m) | -10, +10 | 19 |
| North shift (m) | -10, +10 | 19 |

The shifts keep the nominal observer height fixed. These checks cover this recording and these perturbations. They give no guarantee for a different panorama.

## Independent trials

Fresh GPT-6 (Codex) sessions attempted the same final question separately. The full trial received the seven images and site list. The text control received the instruction alone. Both reported zero searches and no network use in the restricted local environment. This was not a certified air-gapped Harbor run. Neither received source files, crop bounds, grader or solution.

The full trial fitted terrain profiles across all 28 sites and checked sensitivity to angular scale and tilt. It found the correct camera site and obtained absolute horizontal errors of 2, 7, 5, 16 and 5 pixels, reward 1. The text control missed the site and all five offsets, reward 0. Predictions are in trials.json. An earlier, easier pilot with the site supplied also passed. One success leaves saturation across other models unmeasured.
