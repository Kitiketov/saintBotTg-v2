from collections import OrderedDict
from math import ceil
from time import monotonic


class AuthRateLimiter:
    def __init__(self, requests_per_minute: int) -> None:
        self._limit = requests_per_minute
        self._windows: OrderedDict[tuple[str, str], tuple[float, int]] = OrderedDict()

    def retry_after(self, route: str, peer: str) -> int:
        now = monotonic()
        while self._windows:
            oldest = next(iter(self._windows))
            if self._windows[oldest][0] > now:
                break
            self._windows.popitem(last=False)

        key = (route, peer)
        if key not in self._windows and len(self._windows) >= 4096:
            return ceil(next(iter(self._windows.values()))[0] - now)

        ends_at, count = self._windows.get(key, (now + 60, 0))
        if count >= self._limit:
            return ceil(ends_at - now)
        self._windows[key] = (ends_at, count + 1)
        return 0
