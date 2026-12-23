"""Shared helpers: throttled HTTP via stdlib urllib (no 3rd-party deps)."""
import json
import time
import urllib.parse
import urllib.request

# NCBI without an API key allows <=3 req/s. We stay well under with a global min gap.
_LAST = {"t": 0.0}
MIN_GAP = 0.40  # seconds between any two outbound requests


def _throttle():
    dt = time.time() - _LAST["t"]
    if dt < MIN_GAP:
        time.sleep(MIN_GAP - dt)
    _LAST["t"] = time.time()


def fetch(url, tries=3, timeout=60):
    """GET a URL (throttled). Returns bytes, or None on failure."""
    last = None
    for i in range(tries):
        _throttle()
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "defense-island-scan/1.0 (open-science research)"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.8 * (i + 1))
    print(f"  [warn] fetch failed ({last}): {url[:90]}")
    return None


def fetch_json(url, **kw):
    b = fetch(url, **kw)
    if b is None:
        return None
    try:
        return json.loads(b)
    except Exception:  # noqa: BLE001
        return None


def q(s):
    return urllib.parse.quote(str(s))
