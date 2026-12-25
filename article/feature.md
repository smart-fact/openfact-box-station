# Can a box count its own brackets?

An operator needs 24 pivot brackets for a kit. The first handful is already in the tote. Is it quicker to tip them out and start again, or can a scale tell us how many more to pick?

Start with box 007. The display reads 1,520 g with the empty deck zeroed. The tote itself weighs 640 g. That leaves 880 g of parts. At 80 g per bracket, there should be eleven. Choose **Look inside** and count them.

## A twelfth bracket

Choose **Reset view** and **+ 1 part**. The gross weight rises to 1,600 g. One display still identifies job 14286. The other shows 960 g net, an increase of 80 g and a count of 12 out of 24. The two screens answer different questions. Am I picking for the correct job? How many more do I need?

Select **Unexpected extra 24 g**. The extra weight could be a loose fixing or a label roll resting on the deck. A simple rounding rule would still report twelve brackets. The example checks the difference from the nearest whole count. The reading is 24 g away from 960 g, well outside our illustrative 5 g allowance, so the count disappears and CHECK takes its place.

Restore a stable reading. Choose **Look inside**, then **Fill to target**. There are four rows of six. The display can tell us that the mass fits the order. It cannot tell us whether somebody substituted a different part of the same weight.

## Swap the tote

Choose box 008. It belongs to job 14287 and uses 50 g light brackets. The scale reads 990 g. Subtracting this tote’s 590 g gives 400 g, or eight parts. The change field is blank. Comparing gross readings across the swap would invent a stock movement.

Empty the tote and confirm its tare. Tare means recording the weight of the empty container. Doing that with parts inside would hide them from the count. In the simulation the software knows when the tote is empty. On a real bench a person has to check.

## Run the experiment on a Raspberry Pi

Use Python 3.9 or newer on Raspberry Pi OS. Extract the box station source, open a terminal in the folder containing station.py and run

```sh
python3 -m unittest
python3 station.py trial.csv > run.csv
cat run.csv
```

The replay starts with an empty platform. Read down to the 1,573 g row. The input is marked moving. At 1,544 g it has settled, but 904 g of contents fails the tolerance check. Neither row replaces the last accepted 880 g. The next accepted reading of 960 g shows a change of +80 g. Compare your results with [the worked CSV](results.csv).

The browser and Python examples share the same tote profiles. The browser simulates placing parts. The Python script accepts measured or synthetic observations through a CSV file or standard input. The programme expects another component to supply identity, calibrated gross grams and a stability flag. It does not talk directly to a load cell.

## Where the load goes

Choose **Explode view**. Follow the weight from the tote through the deck and spacer to the free end of the load cell. The other end sits on a fixed support. Even a small contact between the deck and the outer rim can carry some of the force around the sensor. A tight cable can do the same.

Check the rated capacity against the deck, fixtures, tote and maximum contents together. Taring the display cannot reduce that physical load. Start with an unloaded check, then put the same reference mass in the centre and at each corner. Record the results on the [bench sheet](record.html).

Weigh several independently counted batches, including the heaviest expected batch. If real parts vary enough for adjacent counts to overlap, show a weight and ask for a manual count. A tighter software threshold cannot make overlapping batches distinguishable.

## One last test

Place a known good batch on the scale and exchange two 80 g brackets for a single 160 g test mass. The estimate stays unchanged. That is a useful failure to demonstrate before anyone treats a matching weight as proof that a kit is complete.
