"""The box program as the station in the connection tests of openfact-core.

check.cjs starts this with the server's address and an empty folder; README.md has the whole command. It runs
station.py as it is, gives it readings as a scale and a reader would, and reads what it prints. A box that is
presented again is taken off the scale first, because one that stays there is not presented twice.
"""
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
import station

server, store = sys.argv[1], Path(sys.argv[2]) / 'store'
view, recorded, start, answers = {}, [], queue.Queue(), sys.stdout
source, readings = os.pipe()


class Printed:
    """What station.py prints, line by line."""
    rest = ''

    def write(self, text):
        global view
        *lines, self.rest = (self.rest + text).split('\n')
        for line in map(json.loads, filter(None, lines)):
            if 'recorded' in line:
                recorded.append(line['recorded'])
            else:
                view = line

    def flush(self):
        pass


def until(test):
    for _ in range(100):
        if test():
            return {}
        time.sleep(.1)
    return {'error': 'the box station did not do it'}


def enrol(code):
    start.put(['--code', code])
    return until(lambda: view.get('state') == 'waiting')


def present(code, bay):
    if bay is not None:
        return {'cannot': 'this station has no bays'}
    if code['kind'] != 'tag':
        return {'cannot': 'this station cannot read a barcode'}
    before = len(recorded)
    os.write(readings, f'-,0,stable\n{code["value"]},1520,moving\n'.encode())
    return until(lambda: any(e['type'] == 'job.presented' and e['code'] == code for e in recorded[before:]))


def look(bay):
    if bay is not None:
        return {'cannot': 'this station has no bays'}
    return {**{k: view.get(k) for k in ('state', 'fingerprint', 'waiting', 'refused', 'answer', 'job', 'confirmed', 'status')}, 'person': None}


def obey():
    for line in sys.stdin:
        asked = json.loads(line)
        do = asked.pop('do')
        can = {'enrol': enrol, 'present': present, 'look': look}.get(do)
        print(json.dumps(can(**asked) if can else {'cannot': 'this station cannot ' + do}), file=answers, flush=True)
    os._exit(0)


sys.stdout = Printed()
os.write(readings, b'box,gross_g,state\n')
threading.Thread(target=obey, daemon=True).start()
station.main([f'/dev/fd/{source}', '--server', server, '--store', str(store), *([] if store.exists() else start.get())])
