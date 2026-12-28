"""What a connected box station records, and which tag it asks the server about.

Give observe() each reading: the tag of the box, - for no box or ? for a tag that is not read, the gross grams above
the zeroed deck, and stable, moving or empty as in station.py. Nothing here knows a job, a part or a target.
bench/scale.cjs is the same for the page; scale.json has the cases for both.
"""
JITTER = 2  # grams between two steady weights that are the same


class Scale:
    def __init__(self, record, ask, clear, kept=None, save=lambda kept: None):
        """record(type, tag, weights) says whether it was recorded. ask(tag) and clear() are the client's.
        kept is what save() was last given, so that a restart records nothing twice and keeps the tares."""
        self.record, self.ask, self.clear, self.save = record, ask, clear, save
        self.kept = kept or {'tag': None, 'weighed': None, 'loaded': None, 'presented': True, 'tares': {}}
        self.__dict__.update(self.kept)
        self.tares = dict(self.tares)  # by tag, as an operator confirmed them
        self.asked = None
        self.owed = False  # something could not be recorded: give the last reading again

    def observe(self, box, gross, state='stable'):
        """The reading as a screen shows it."""
        try:
            return self._observe(box, gross, state)
        finally:
            now = {k: getattr(self, k) for k in ('tag', 'weighed', 'loaded', 'presented')} | {'tares': dict(self.tares)}
            if now != self.kept:
                self.kept = now
                self.save(now)

    def _observe(self, box, gross, state):
        if type(gross) is not int or gross < 0 or state not in ('stable', 'moving', 'empty'):
            raise ValueError('Expected non-negative whole grams and stable, moving or empty')
        self.owed = False
        known = box not in ('-', '?')
        # A tag that is lost while the weight stays is still that box. A box that has left takes its weight along.
        if box == '-' and (gross <= JITTER or (self.loaded is not None and gross * 2 < self.loaded)):
            if self.tag:
                self.clear()
            self.tag = self.weighed = self.loaded = self.asked = None
            return {'box': '-', 'gross_g': gross, 'tare_g': None, 'net_g': None, 'scale': 'NO BOX'}
        if known and box != self.tag:
            self.tag, self.weighed, self.loaded, self.presented = box, None, None, False
        if known and box != self.asked:
            self.asked = box
            self.ask(box)
        if known and not self.presented:
            self.presented = self.record('job.presented', box, None)
            self.owed = not self.presented
        if state == 'moving':
            return {'box': box if known else '?', 'gross_g': gross, 'tare_g': None, 'net_g': None, 'scale': 'SETTLING'}
        self.loaded = gross
        if known and state == 'empty':
            self.tares[box] = gross
        tare = self.tares.get(box, 0)
        made = {'box': box if known else '?', 'gross_g': gross, 'tare_g': tare, 'net_g': gross - tare, 'scale': 'STEADY'}
        if made['net_g'] < 0:
            return {**made, 'scale': 'CHECK TARE'}
        if not self._same(box if known else None, gross, tare):
            if self.record('weight.read', box if known else None, {k: made[k] for k in ('net_g', 'gross_g', 'tare_g')}):
                self.weighed = [box if known else None, gross, tare]
            else:
                self.owed = True
        return made

    def _same(self, tag, gross, tare):
        if not self.weighed or abs(gross - self.weighed[1]) > JITTER:
            return False
        return tag is None or [tag, tare] == self.weighed[::2]
