"""The box station while a server decides. station.py starts this when it is given --server.

It takes the same readings as station.py: a CSV of box, gross_g and state, from a file or from standard input. The box
is the tag that was read. The server says what the job is and whether it may go ahead. The station weighs, and
draws no conclusion about parts.

Each change of what it shows is a line of JSON on standard output, and a line for a person on standard error.
"""
import csv
import json
import os
import queue
import re
import sys
import threading
import time
from pathlib import Path

from connect import Asker, connection, join, tell
from scale import Scale

ENDING = 10  # seconds that the events of a finished file may take to be sent


def reading(row):
    box, grams, state = row
    box = box.strip().upper()
    if not re.fullmatch('[0-9A-F]+|-|[?]', box):
        raise ValueError('The box is the tag that was read, in hexadecimal, or - or ?')
    if not re.fullmatch('[0-9]+', grams.strip()) or state not in ('stable', 'moving', 'empty'):
        raise ValueError('Expected non-negative whole grams and stable, moving or empty')
    return box, int(grams), state


def readings(source, rows):
    """Reads in a thread of its own, because a line may be hours away. A line that is wrong is said and left out."""
    try:
        lines = csv.reader(source)
        if next(lines, None) != ['box', 'gross_g', 'state']:
            tell('Expected box,gross_g,state header')
        else:
            for line, row in enumerate(lines, 2):
                try:
                    rows.put(reading(row))
                except ValueError as e:
                    tell(f'Line {line} - {e}')
    finally:
        rows.put(None)


def look(station, asker, weighed):
    """What the station shows now."""
    state, place = station.state(), station.state()['place']
    made = {'station': (state['station'] or {}).get('name'), 'bench': place and place['bench'], 'connection': connection(state),
            **{k: state[k] for k in ('state', 'fingerprint', 'waiting', 'refused')}, **weighed,
            'status': {'-': 'NO BOX', '?': 'TAG NOT READ'}.get(weighed['box']), 'name': '', 'words': '', 'answer': None, 'confirmed': False, 'job': None}
    if state['state'] == 'waiting':
        return {**made, 'status': 'WAITING FOR APPROVAL', 'words': f'Fingerprint {state["fingerprint"]}'}
    return made if made['status'] else {**made, **asker.shown(weighed['box'])}


def line(view):
    """The same for a person: the status first, whatever the length of the rest."""
    weight = '' if view['box'] == '-' else view['scale'] if view['net_g'] is None or view['net_g'] < 0 else f'{view["net_g"]} g net'
    box = '' if view['box'] in ('-', '?') else f'Box {view["box"]}'
    name = view['name'] if view['name'] != view['box'] else ''
    return '  |  '.join(filter(None, [view['status'], box, name, weight, view['words'], '' if view['connection'] == 'CONNECTED' else view['connection']]))


def main(args, source):
    station = join(args, 'box-station', 'Box station')
    from client import StationError
    asker, rows = Asker(station), queue.Queue()

    def say(line):
        print(json.dumps(line, ensure_ascii=False), flush=True)

    def record(type, tag, weights):
        try:
            say({'recorded': station.record(type, code=tag and {'kind': 'tag', 'value': tag}, data=weights)})
            return True
        except StationError as e:
            tell(f'Not recorded: {e}')
            return False

    def shown(row, state='active'):
        """The reading as it is shown. Before the station is approved, and after it was revoked, nothing is recorded."""
        if state == 'active':
            return scale.observe(*row)
        box, gross, _ = row
        return {'box': box, 'gross_g': gross, 'tare_g': None, 'net_g': None, 'scale': 'NOT RECORDED'}

    where = Path(args.store) / 'scale.json'

    def save(kept):
        new = where.with_suffix('.new')
        with new.open('w') as f:
            json.dump(kept, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(new, where)

    try:
        kept = json.loads(where.read_text())
    except (OSError, ValueError):
        kept = None
    scale = Scale(record, lambda tag: asker.ask({'kind': 'tag', 'value': tag}), station.clear, kept, save)
    # Nobody has approved a station in the second after its code was used, so its first call can wait that long.
    threading.Timer(1 if station.state()['state'] == 'waiting' else 0, station.start).start()
    threading.Thread(target=readings, args=(source, rows), daemon=True).start()
    row = ('-', 0, 'stable')
    weighed, said, before, ended, again = shown(row, None), None, None, None, 0
    weighed['scale'] = 'NO BOX'
    try:
        while True:
            state, now = station.state()['state'], time.monotonic()
            try:
                new = rows.get(timeout=.2) if ended is None else time.sleep(.2) or row
            except queue.Empty:
                new = row
            else:
                if new is None:
                    ended, new = now, row
                elif ended is None:
                    row, weighed = new, shown(new, state)
            # Once the station is approved, and while something could not be recorded, the last reading counts again.
            if new is row and row[0] != '-' and ((state != before and state == 'active') or (scale.owed and now >= again)):
                weighed, again = shown(row, state), now + 5
            before = state
            view = look(station, asker, weighed)
            if view != said:
                say(view)
                if said is None or line(view) != line(said):
                    tell(line(view))
                said = view
            if ended is not None and (not view['waiting'] or state != 'active' or now - ended > ENDING):
                break
    except KeyboardInterrupt:
        pass
    finally:
        left = station.state()['waiting']
        station.close()
        if left:
            tell(f'{left} events are kept for the next run.')
