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

## Connect to a server

Without a server the box station works as described above. With one, the server says which job a box belongs to and whether it may go ahead. Any server that speaks the [OpenFACT station protocol](https://github.com/smart-fact/openfact-core/tree/main/station) will do. A connected station weighs and counts no parts: `profiles.json` is not used.

**On the Raspberry Pi,** with Python 3.11 or later, install `python3-cryptography`. Then give the program the address, and once the code that was made at the server for this station:

```sh
sudo apt install python3-cryptography
python3 station.py - --server https://factory.example --code XXXX-XXXX-XXXX
```

It says a fingerprint. Compare it with the one at the server and approve the station there. From then on leave `--code` out. The key and the events are in `~/.openfact/box-station`, or in the folder that `--store` names. One program at a time uses that folder.

The readings are the same CSV as above, from a file or from standard input. The box is now the tag that was read, in hexadecimal. A line that is wrong is reported and left out.

**On the browser page** choose **Connect to a server** under it and enter the same two things. The box, the reader and the scale stay simulated: enter the tag and the gross weight, and put the box on.

What the station records:

- `job.presented` once, when a box comes onto the scale. It is not recorded again while the box stays, when the tag flickers, or when the program restarts. The same box counts as new after its weight has left the scale.
- `weight.read` once for each steady weight, with net, gross and tare in grams. A change of up to 2 g is the same weight. Nothing is recorded while the scale is moving.
- The tare is 0 until an empty box is confirmed with `empty`, or with **Tare empty box** on the page. It belongs to that tag and is kept for the next start. A weight under the tare shows CHECK TARE and is not recorded.
- A steady weight whose tag is not read is recorded without a code. It never shows the job before it.

### When the connection goes

- The station says NOT CONFIRMED as soon as the last answer is no longer valid, with what that answer was and its time. READY never stays, also not after a restart.
- A hold stays HOLD, with NOT CONFIRMED beside it, until the server confirms something else or the box leaves. After a restart without the server the station says NOT CONFIRMED.
- It goes on weighing. Every event is written to the store first and sent when the server answers again. The station says how many wait.
- When the file or the standard input ends, the program takes up to ten seconds to send what is left. What it could not send is kept for the next run, and it says so.

`python3 station.py --server https://factory.example --refused` lists the events that the server refused, with the reason. `--clear-refused` lists them and takes them off. Stop the station first.

### Drive it from a test

**The program** takes its readings on standard input. This puts a box on, confirms it empty, fills it and takes it off:

```
box,gross_g,state
01020306,640,empty
01020306,1700,moving
01020306,1760,stable
-,0,stable
```

It prints a line of JSON for each change of what it shows (`state`, `connection`, `box`, `status`, `name`, `words`, `answer`, `confirmed`, `job`, `gross_g`, `tare_g`, `net_g`, `scale`), and one with `recorded` for each event. The same in words for a person goes to standard error. To pull the network, stop what answers at the server's address, or put a relay of your own between them.

**The page** has an object `openfact`. Each call returns a promise.

| Call | What it does |
| --- | --- |
| `connect({server, code})`, `disconnect()` | Joins a server, or goes back to one without a code; leaves it |
| `put(tag, grams, condition)`, `take_off()` | Puts a box with this tag and gross weight on the scale; takes it off |
| `weigh(grams)`, `tare()` | Changes the gross weight; confirms the box as empty |
| `condition(name)` | `Steady`, `Moving` or `Tag not read` |
| `look()` | What the page shows: `state`, `fingerprint`, `waiting`, `refused`, `sent`, `box`, `status`, `unsure`, `name`, `words`, `answer`, `confirmed`, `job`, `gross_g`, `tare_g`, `net_g` and `scale` |
| `network(false)`, `network(true)` | Pulls this page's network cable, and puts it back |
| `waiting()`, `refused()`, `clear_refused(id)` | The events themselves |

### Tests of the connection

`OPENFACT_CORE` is the folder of openfact-core, if it is not beside this repository. Build the page first. check_connected.py needs `python3-cryptography`.

```sh
node test-same.cjs
node bench/test-scale.cjs
python3 check_connected.py
CHROME=/path/to/chrome node bench/test-page.cjs
node ../openfact-core/station/check.cjs --driver "python3 drive.py" \
  --leave-out "two bays at once, one held and the other ready" \
  --leave-out "a tag put on a job, refused while it is in use, and replaced" \
  --leave-out "work by a person, and a finish without one never sent"
CHROME=/path/to/chrome node ../openfact-core/station/check.cjs --driver "node bench/drive.cjs" \
  --leave-out "two bays at once, one held and the other ready" \
  --leave-out "a tag put on a job, refused while it is in use, and replaced" \
  --leave-out "work by a person, and a finish without one never sent"
```

The last two run the protocol's connection tests. They leave out three cases, because a box station has no bays and nobody signs in at it. `scale.json` holds the cases for what is recorded, for the program and the page alike. client.cjs and client.py are copies of those in openfact-core. connect.py is the same in the clipboard dock, and connect.cjs and browser.cjs are the same in the three station repositories.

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

## Licence

Software is under the Apache License 2.0 and hardware designs under CERN-OHL-P-2.0. [LICENSING.md](LICENSING.md) says which covers what, and whose the other parts are. This is experimental work and comes without a warranty. [OpenFACT project guide](https://openfact.co.uk/)
