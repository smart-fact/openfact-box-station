"""Process identified, deck-zeroed gross readings. No hardware driver required."""
import argparse
import csv
import json
import sys
from pathlib import Path
import connect
from count import estimate

ROOT = Path(__file__).resolve().parent
PROFILES = json.loads((ROOT / 'profiles.json').read_text())
FIELDS = 'box job gross_g tare_g net_g parts target change_g status'.split()


class Station:
    def __init__(self):
        self.tares = {k: v['tare'] for k, v in PROFILES.items()}
        self.active = self.previous = None

    def observe(self, box, gross, state='stable'):
        if type(gross) is not int or gross < 0 or state not in ('stable', 'moving', 'empty'):
            raise ValueError('Expected non-negative whole grams and stable, moving or empty')
        if box != self.active:
            self.active, self.previous = box, None
        if box not in PROFILES:
            return [box if box in ('-', '?') else '?', '', gross, '', '', '', '', '',
                    'NO BOX' if box == '-' else 'UNKNOWN']
        profile = PROFILES[box]
        if state == 'empty':
            # An operator must separately confirm an empty, stable tote.
            self.tares[box] = gross
            self.previous = None
        tare = self.tares[box]
        net = gross - tare
        target = profile['target']
        result = delta = ''
        if state == 'moving':
            status = 'SETTLING'
        elif net < 0:
            status = 'CHECK TARE'
        else:
            qty = estimate(net, profile['unit'], profile['tolerance'])
            if qty is None:
                status = 'CHECK'
            else:
                result = qty
                if self.previous is not None:
                    delta = net - self.previous
                self.previous = net
                status = 'TARED' if state == 'empty' else (
                    'OVER' if qty > target else 'TARGET' if qty == target else 'ACTIVE')
        return [box, profile['job'], gross, tare, net, result, target, delta, status]


def replay(stream, output):
    rows = csv.reader(stream)
    if next(rows, None) != ['box', 'gross_g', 'state']:
        raise ValueError('Expected box,gross_g,state header')
    station = Station()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(FIELDS)
    for line, row in enumerate(rows, 2):
        try:
            box, grams, state = row
            writer.writerow(station.observe(box, int(grams), state))
            output.flush()
        except ValueError as exc:
            raise ValueError(f'Line {line} - {exc}') from exc


def main(given=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', default=str(ROOT / 'trial.csv'))
    connect.options(parser, 'box-station')
    args = parser.parse_args(given)
    if args.server:
        import connected
        process = connected.main
    else:
        def process(_, source):
            replay(source, sys.stdout)
    try:
        if args.source == '-':
            process(args, sys.stdin)
        else:
            with open(args.source, newline='', encoding='utf-8-sig') as source:
                process(args, source)
    except (OSError, ValueError) as err:
        parser.error(str(err))


if __name__ == '__main__':
    main()
