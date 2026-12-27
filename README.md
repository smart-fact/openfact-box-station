# OpenFACT | Box station

## Core mounting

Reuse the [OpenFACT Core face and rear mount](https://github.com/smart-fact/openfact-core/tree/main/cad) on the stationary frame. Keep cable loops and fixings clear of the loaded deck. Run [Core diagnostics](https://openfact.co.uk/core/) before adding the scale. The compact box display remains a simulation. The Python replay below does not run on Core and there is no scale profile yet.

[Try the interactive station](https://openfact.co.uk/assets/lab/box.html) · [Article](article/feature.md) · [Print the bench sheet](article/record.html) · [Parts estimate](https://openfact.co.uk/parts/)

Estimate a count from the settled weight of a known tote. The example uses synthetic readings and two sample jobs. The 3D study and dual e-paper previews illustrate a USB-powered station. Physical load paths, power, reader placement and display interfaces still need validation.

## Shared display option

[Try the box display](https://openfact.co.uk/assets/lab/display.html?station=box) · [Drivers and dimensions in OpenFACT Core](https://github.com/smart-fact/openfact-core/tree/main/display)

The compact proposal pairs one U218 with a landscape WAV-12956. The browser starts with 960 g net in tote 007. Add 80 g to reach 13 parts, then add 24 g to see the count withheld. Reset restores 12 parts. The display simulates a stable reading after a short delay. The existing dual-screen CAD remains a separate study.

Mount the display on the stationary base, clear of the load path. A physical scale adapter, a revised mount and calibration are still required. The [Pico dock example](https://github.com/smart-fact/openfact-clipboard-dock/tree/main/Pico) demonstrates the shared drivers with RFID inputs.

## Run on Raspberry Pi OS or a desktop

Use Python 3.9 or newer. No external packages or network connection are needed for these commands.

```sh
python3 -m unittest
python3 count.py 880 960 904
python3 station.py trial.csv > run.csv
diff article/results.csv run.csv
python3 station.py - < trial.csv
```

The single-reading example takes net grams. It returns 11, 12 and CHECK. The station replay takes gross grams above the zeroed deck. Keep leading zeroes on box IDs when editing CSV files. The two replay commands should yield identical data.

## Supply your own observations

Provide a CSV header of `box,gross_g,state` and one observation per line. Use `007` or `008` from [profiles.json](profiles.json), `-` for no box or `?` for unknown identity. Only a known ID enables counting. Unknown IDs are redacted in output. Supply non-negative integer grams and one of these states.

| State | Meaning |
| --- | --- |
| stable | Use the configured tare and check the residual against the sample tolerance. |
| moving | Show SETTLING and withhold the count. |
| empty | The operator has confirmed a stable, empty tote. Replace its tare for this session and start a new reference. |

Pass a filename or use `python3 station.py -` to read standard input. Identity and stability must come from the operator or an upstream adapter. The Python example includes no GPIO, RFID, ADC or display drivers. Never flag a loaded tote as empty. A changed or missing identity clears the comparison. For the same tote the change is relative to the last accepted net mass. A dash in the browser or blank CSV field means the comparison is unavailable.

The browser uses the two supplied profiles and a 24-position illustrative tray. Select a different tote to change the part mass and target. The browser, replay and quick calculator are independent. Do not use these examples to release kits or operate machinery.

## Rebuild the offline simulator

The bundled HTML is available on the website. To build from the repository root with Python 3 and Node.js, run

```sh
npm install --prefix bench --no-save three@0.180.0 esbuild@0.25.10
python3 bench/build.py
```

Open `bench/dist/index.html` in a recent WebGL 2 browser. It embeds the model, profiles and Three.js with its licence. Export your CSV before resetting or leaving.

## Assembly study

[Assembled view](cad/renders/station.png) · [Exploded view](cad/renders/exploded.png)

The STEP solids in `cad/models` use millimetres. The GLB models include added labels and illustrative leads. The deck and tote are separated vertically in the exploded view. The 400 × 300 mm design is a layout study. Module shapes and part masses are illustrative. Mounting details and tolerances are incomplete. Do not fabricate directly.

To regenerate, run `python3 cad/source/model.py` with CadQuery 2.6.1 and then `python3 cad/source/studio.py 1900 station exploded` with bpy 4.3. Adjust the macOS Arial paths in studio.py for other environments.

No open licence has been assigned to the project yet. Third-party components retain their own licences.
