"""The cases of scale.json on scale.py."""
import json
import unittest
from pathlib import Path
from scale import Scale


class ScaleTest(unittest.TestCase):
    def test_cases(self):
        for case in json.loads(Path(__file__).resolve().with_name('scale.json').read_text()):
            with self.subTest(case['about']):
                recorded, full, kept = [], [False], ['null']

                def record(type, tag, weights):
                    if not full[0]:
                        recorded.append([type, tag, *(weights or {}).values()])
                    return not full[0]

                def start():
                    return Scale(record, lambda tag: None, lambda: None, json.loads(kept[0]), lambda now: kept.__setitem__(0, json.dumps(now)))
                scale = start()
                for step in case['steps']:
                    if step == 'restart':
                        scale = start()
                    elif isinstance(step, str):
                        full[0] = step == 'full'
                    else:
                        scale.observe(*step)
                        self.assertEqual(scale.owed, full[0])
                self.assertEqual(recorded, case['recorded'])

    def test_readings_as_shown(self):
        see = Scale(lambda *_: True, lambda tag: None, lambda: None).observe
        self.assertEqual(see('01020306', 640, 'empty'), {'box': '01020306', 'gross_g': 640, 'tare_g': 640, 'net_g': 0, 'scale': 'STEADY'})
        self.assertEqual(see('01020306', 600)['scale'], 'CHECK TARE')
        self.assertEqual(see('?', 1760)['box'], '?')
        self.assertEqual(see('-', 0)['scale'], 'NO BOX')
        for wrong in [('01020306', -1), ('01020306', 1.5), ('01020306', 5, 'still')]:
            with self.assertRaises(ValueError):
                see(*wrong)


if __name__ == '__main__':
    unittest.main()
