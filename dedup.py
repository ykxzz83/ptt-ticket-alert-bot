from collections import OrderedDict
from time import monotonic

class TTLCache:
    def __init__(self, maxsize=10000, ttl=7 * 86400, clock=monotonic):
        if maxsize <= 0 or ttl <= 0:
            raise ValueError("Cache limits must be positive")
        self.maxsize, self.ttl, self.clock = maxsize, ttl, clock
        self.entries = OrderedDict()

    def _expire(self):
        now = self.clock()
        while self.entries and next(iter(self.entries.values())) <= now:
            self.entries.popitem(last=False)

    def __contains__(self, key):
        self._expire()
        return key in self.entries

    def add(self, key):
        self._expire()
        self.entries.pop(key, None)
        self.entries[key] = self.clock() + self.ttl
        while len(self.entries) > self.maxsize:
            self.entries.popitem(last=False)
