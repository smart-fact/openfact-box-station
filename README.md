# OpenFACT | Box station

A proposed USB-powered base identifies a tote, applies its tare and estimates how many identical parts it holds. This repository contains a calculation example only. The load platform, RFID placement, display, CAD and firmware are still to be developed.

## Try box 007

Run with Python 3.9 or newer. No packages or hardware are required.

```sh
python3 count.py 880 960 904
python3 -m unittest
```

The first two readings represent 11 and 12 brackets. The third prints CHECK because it falls outside the example tolerance of 5 g. To change the part mass and tolerance, try `python3 count.py --unit 50 --tolerance 3 100 104`.

## Bench plan

1. Check the full load including the deck and box against sensor capacity. Route all forces through the cell and leave cables slack.
2. Test zero and reference masses at the centre and corners. Identify the tote and measure its empty tare.
3. Weigh a counted batch of identical parts. Repeat across batches and measure drift before choosing a tolerance.
4. Compare settled readings only for the same identified box. Stop if identity changes or weight is unstable. A mass match alone cannot establish which parts were added or removed.

[Illustrated concept](https://openfact.co.uk/box-station/) · [Prototype parts estimate](https://openfact.co.uk/parts/)

## Release status

Local development material. No open licence has been assigned yet. [OpenFACT project guide](https://openfact.co.uk/)
