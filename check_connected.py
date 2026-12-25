"""Runs station.py --server as it runs beside a scale, with readings on its standard input, against a small server here.
Needs the package cryptography."""
import base64
import hashlib
import json
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
A, B = '01020305', '01020306'


def moment(seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


class Server(ThreadingHTTPServer):
    """answers is {tag: (answer, label, words)}. down cuts every connection."""

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Calls)
        self.state, self.answers, self.events, self.refuse, self.down = 'waiting', {}, {}, False, False
        self.url = f'http://127.0.0.1:{self.server_port}'
        threading.Thread(target=self.serve_forever, daemon=True).start()


class Calls(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        s, what = self.server, self.path.removeprefix('/api/stations/v1')
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or 'null')
        if s.down:
            return self.connection.shutdown(socket.SHUT_RDWR)
        status = 200
        if what == '/enrol':
            id = hashlib.sha256(base64.b64decode(body['public_key'])).hexdigest()[:16]
            status, answer = 202, {'state': 'waiting', 'fingerprint': ' '.join(id[i:i + 4] for i in (0, 4, 8, 12)), 'station': {'id': 'st-1', 'name': body['name']}}
        elif what == '/me':
            answer = {'state': s.state, 'station': {'id': 'st-1', 'name': 'Scale'}, 'place': {'site': 'Unit 4', 'bench': 'ASM-02'}, 'heartbeat_seconds': 5,
                      'offers': ['status'], 'send_again_after': None, 'server_time': moment()}
        elif what == '/events':
            s.events.update({e['id']: e for e in body['events']})
            result = ('refused', 'job_unknown', 'No job has this tag.') if s.refuse else ('accepted', None, None)
            answer = {'results': [{'id': e['id'], 'result': result[0], 'code': result[1], 'words': result[2]} for e in body['events']], 'server_time': moment()}
        else:
            value, label, words = s.answers.get(body['code']['value'], ('unknown', None, 'No job has this code.'))
            answer = {'id': 'an-1', 'answer': value, 'words': words, 'job': label and {'label': label, 'lines': []},
                      'as_of': moment(), 'valid_until': moment(6), 'ask_again_seconds': 5}
        answer = json.dumps(answer).encode()
        self.send_response(status)
        self.send_header('Content-Length', str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    do_POST = do_GET


class Box:
    """The program as its own process."""

    def __init__(self, store, server, *more):
        self.lines, self.said = [], []
        self.process = subprocess.Popen([sys.executable, HERE / 'station.py', '-', '--server', server, '--store', store, *more],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.threads = [threading.Thread(target=lambda: self.lines.extend(map(json.loads, self.process.stdout)), daemon=True),
                        threading.Thread(target=lambda: self.said.extend(self.process.stderr), daemon=True)]
        for thread in self.threads:
            thread.start()
        self.reads('box,gross_g,state')

    def reads(self, *rows):
        for row in rows:
            self.process.stdin.write(row + '\n')
        self.process.stdin.flush()

    @property
    def views(self):
        return [line for line in list(self.lines) if 'recorded' not in line]

    @property
    def view(self):
        return self.views[-1] if self.views else {}

    @property
    def recorded(self):
        return [(e['type'], (e['code'] or {}).get('value'), e['data'].get('net_g'), e['data'].get('gross_g'), e['data'].get('tare_g'))
                for e in (line['recorded'] for line in list(self.lines) if 'recorded' in line)]

    def end(self, how=None):
        if how:
            self.process.send_signal(how)
        else:
            self.process.stdin.close()
        self.process.wait(30)
        for thread in self.threads:
            thread.join(5)


class ConnectedBox(unittest.TestCase):
    def setUp(self):
        self.folder, self.server, self.boxes = Path(tempfile.mkdtemp(prefix='of-box-')), Server(), []
        self.server.answers = {A: ('held', 'Job 14283', 'Inspection hold'), B: ('ready', 'Job 14284', 'Cut the frame rails')}
        self.addCleanup(shutil.rmtree, self.folder)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.close)

    def close(self):
        for box in self.boxes:
            if box.process.poll() is None:
                box.end(signal.SIGKILL)
            for pipe in (box.process.stdin, box.process.stdout, box.process.stderr):
                try:
                    pipe.close()
                except BrokenPipeError:
                    pass

    def box(self, *more):
        self.boxes.append(Box(self.folder / 'store', self.server.url, *more))
        return self.boxes[-1]

    def until(self, test, words, seconds=20):
        end = time.monotonic() + seconds
        while not test():
            self.assertLess(time.monotonic(), end, words)
            time.sleep(.05)

    def shows(self, box, seconds=20, **what):
        self.until(lambda: what.items() <= box.view.items(), f'not shown: {what}', seconds)

    def joined(self):
        self.server.state = 'active'
        box = self.box('--code', '7K3M-Q2X9-RT4V')
        self.shows(box, state='active', status='NO BOX')
        return box

    def test_from_the_code_to_a_lost_connection(self):
        box = self.box('--code', '7K3M-Q2X9-RT4V')
        self.shows(box, status='WAITING FOR APPROVAL')
        box.reads(f'{B},860,empty')
        time.sleep(1)
        self.assertEqual(box.recorded, [])  # nothing before it was approved
        self.server.state = 'active'
        self.shows(box, status='READY', name='Job 14284', words='Cut the frame rails', net_g=0, tare_g=860, confirmed=True)
        box.reads(f'{B},1500,moving')
        self.shows(box, scale='SETTLING', net_g=None)
        box.reads(f'{B},1520,stable', f'{B},1521,stable', f'{B},1520,stable')
        self.shows(box, scale='STEADY', net_g=660)
        self.assertEqual(box.recorded, [('job.presented', B, None, None, None), ('weight.read', B, 0, 860, 860), ('weight.read', B, 660, 1520, 860)])
        self.until(lambda: len(self.server.events) == 3, 'the three events were not sent')
        box.reads(f'?,1520,stable')
        self.shows(box, status='TAG NOT READ', job=None, answer=None)  # an unread tag never keeps the job before it
        box.reads('-,0,stable', f'{A.lower()},900,stable')
        self.shows(box, status='HOLD', name='Job 14283', words='Inspection hold')
        self.assertEqual(box.recorded[3:], [('job.presented', A, None, None, None), ('weight.read', A, 900, 900, 0)])
        self.server.down = True
        self.shows(box, status='HOLD', confirmed=False)  # still a hold
        self.assertRegex(box.view['words'], r'^Inspection hold\. Last answer at \d\d:\d\d\.$')
        self.until(lambda: any(line.startswith('HOLD  |  NOT CONFIRMED  |  Box') for line in box.said), 'NOT CONFIRMED is not beside it')
        self.server.answers[A] = ('not_confirmed', 'Job 14283', 'Not known now.')
        self.server.down = False
        self.shows(box, 40, status='HOLD', answer='not_confirmed')
        self.server.answers[A] = ('ready', 'Job 14283', 'Cut the frame rails')
        self.shows(box, status='READY')
        self.server.down = True
        self.shows(box, status='NOT CONFIRMED', confirmed=False)
        self.assertRegex(box.view['words'], r'^Last answer at \d\d:\d\d: ready\. ')
        self.shows(box, connection='NO ANSWER')
        box.reads(f'{A},1000,stable')
        self.shows(box, connection='NO ANSWER  1 TO SEND', net_g=1000)
        for view in box.views:
            self.assertFalse({'parts', 'target', 'qty'} & set(view))  # it weighs, and counts nothing
        box.end(signal.SIGTERM)

        # A new start without the server: never READY, and nothing twice. What waited is sent when the server is back.
        again = self.box()
        again.reads(f'{A},1000,stable')
        self.shows(again, status='NOT CONFIRMED', scale='STEADY')
        self.assertFalse([v for v in again.views if v['status'] == 'READY' or v['confirmed']])
        self.server.down = False
        self.shows(again, 40, status='READY')
        self.until(lambda: len(self.server.events) == 6, 'the event that waited was not sent', 40)
        self.assertEqual(again.recorded, [])
        self.assertEqual(sorted(e['number'] for e in self.server.events.values()), list(range(1, 7)))

    def test_a_finished_file_is_sent_and_the_program_ends(self):
        box = self.joined()
        box.reads(f'{B},1520,stable', '-,0,stable')
        box.end()
        self.assertEqual((box.process.returncode, len(self.server.events)), (0, 2))

    def test_what_could_not_be_sent_is_said_at_the_end(self):
        box = self.joined()
        self.server.down = True
        box.reads(f'{B},1520,stable')
        box.end()
        self.assertIn('2 events are kept for the next run.\n', box.said)

    def test_wrong_lines_are_said_and_left_out(self):
        box = self.joined()
        box.reads('007x,1520,stable', f'{B},heavy,stable', f'{B},1520,settled', f'{B},1520', f'{B},1520,stable')
        self.shows(box, status='READY', gross_g=1520)
        self.assertEqual([line.split(' - ')[0] for line in box.said if line.startswith('Line')], ['Line 2', 'Line 3', 'Line 4', 'Line 5'])
        self.assertEqual(len(box.recorded), 2)

    def test_a_revoked_station_says_so_and_records_nothing(self):
        box = self.joined()
        box.reads(f'{B},1520,stable')
        self.shows(box, status='READY')
        self.server.state = 'revoked'
        self.shows(box, status='NOT CONFIRMED', connection='REVOKED', words='The server revoked this station.')
        box.reads(f'{B},1900,stable')
        self.shows(box, scale='NOT RECORDED', gross_g=1900)
        self.assertEqual(len(box.recorded), 2)

    def test_refused_events_are_listed_and_cleared(self):
        self.server.refuse = True
        box = self.joined()
        box.reads(f'{B},1520,stable')
        self.shows(box, connection='CONNECTED  2 REFUSED')

        def run(*more):
            return subprocess.run([sys.executable, HERE / 'station.py', '--server', self.server.url, '--store', self.folder / 'store', *more], capture_output=True, text=True)
        held = run('--refused')
        self.assertEqual((held.returncode, held.stderr), (1, 'This station is already open in another program.\n'))
        box.end(signal.SIGTERM)
        self.assertRegex(run('--clear-refused').stdout, r'weight\.read  01020306  .*No job has this tag\.')
        self.assertEqual(run('--refused').stdout, '')

    def test_long_words_leave_the_status_first(self):
        import connected
        view = {'status': 'HOLD', 'confirmed': True, 'box': B, 'name': 'Job ' + 'W' * 200, 'words': 'x' * 200, 'net_g': 660, 'scale': 'STEADY', 'connection': 'NO ANSWER'}
        self.assertTrue(connected.line(view).startswith('HOLD  |  Box 01020306  |  Job WW'))


if __name__ == '__main__':
    unittest.main(warnings='ignore')
