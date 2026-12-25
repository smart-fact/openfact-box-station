import io
import unittest
from station import Station, replay


class TestStation(unittest.TestCase):
    def setUp(self):
        self.read = Station().observe

    def test_only_accepted_mass_establishes_reference(self):
        self.assertEqual(self.read('007', 1520)[5:], [11, 24, '', 'ACTIVE'])
        self.assertEqual(self.read('007', 1544)[5:], ['', 24, '', 'CHECK'])
        self.assertEqual(self.read('007', 1600, 'moving')[-1], 'SETTLING')
        self.assertEqual(self.read('007', 1600)[5:], [12, 24, 80, 'ACTIVE'])
        self.assertEqual(self.read('007', 1520)[-2], -80)

    def test_no_cross_tote_deltas(self):
        for status, box in [('UNKNOWN', '?'), ('NO BOX', '-'), ('ACTIVE', '008')]:
            self.read('007', 1600)
            self.assertEqual(self.read(box, 990)[-1], status)
            self.assertEqual(self.read('007', 1600)[-2], '')

    def test_tare_per_tote(self):
        self.assertEqual(self.read('007', 660, 'empty')[4:], [0, 0, 24, '', 'TARED'])
        self.assertEqual(self.read('007', 659)[-1], 'CHECK TARE')
        self.assertEqual(self.read('007', 740)[5], 1)
        self.assertEqual(self.read('008', 1390)[-1], 'TARGET')
        self.assertEqual(self.read('008', 1440)[-1], 'OVER')
        self.assertEqual(self.read('007', 740)[5], 1)

    def test_reject_invalid_rows(self):
        for row in ['007,123', '007,-1,stable', '007,1.2,stable', '007,123,bad']:
            with self.assertRaises(ValueError):
                replay(io.StringIO('box,gross_g,state\n' + row), io.StringIO())
