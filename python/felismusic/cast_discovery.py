"""Opt-in discovery metadata only: never create a Chromecast/media controller."""
from threading import Event, Thread, Lock
from time import monotonic



def devices_snapshot(browser):
    if browser is None: return []
    for _ in range(5):
        try: return list(browser.devices.values())
        except RuntimeError: Event().wait(0.05)
    return []


def device_rows(infos):
    rows = {}
    for info in infos:
        if info.cast_type not in ("audio", "group") or info.uuid is None:
            continue
        key = str(info.uuid)
        rows[key] = dict(id=key, name=str(info.friendly_name or "Cast device"), kind=info.cast_type)
    return sorted(rows.values(), key=lambda row: (row["name"].casefold(), row["id"]))


class CastDiscovery:
    poll_interval = 0.5
    initial_settle = 3.0
    refresh_settle = 1.0

    def __init__(self, callback):
        self.callback = callback
        self.stopped = Event()
        self.refresh_requested = Event()
        self.lock = Lock()
        self.browser = None
        self.thread = Thread(target=self._run, name="felismusic-cast-discovery", daemon=True)

    def start(self):
        self.thread.start()

    def refresh(self):
        self.refresh_requested.set()
        if not self.stopped.is_set() and not self.thread.is_alive():
            self.thread = Thread(target=self._run, name="felismusic-cast-discovery", daemon=True)
            self.thread.start()

    def close(self):
        self.stopped.set()

    def resolve(self, device_id):
        import pychromecast
        with self.lock:
            if self.stopped.is_set() or self.browser is None:
                raise RuntimeError("Vyhledávání Cast zařízení není dostupné.")
            infos = devices_snapshot(self.browser)
            info = next((x for x in infos if str(x.uuid) == device_id and x.cast_type in ("audio", "group")), None)
            if info is None:
                raise RuntimeError("Vybrané Cast zařízení už není dostupné. Obnov seznam zařízení.")
            return pychromecast.get_chromecast_from_cast_info(info, self.browser.zc, tries=1, retry_wait=1, timeout=10)

    def _notify(self, rows, scanning, error=""):
        if not self.stopped.is_set():
            try:
                self.callback(rows, scanning, error)
            except RuntimeError:
                pass  # The Qt receiver can already be gone during shutdown.

    def _run(self):
        browser = zc = None
        try:
            from pychromecast.discovery import CastBrowser, SimpleCastListener
            from zeroconf import Zeroconf
            if self.stopped.is_set():
                return
            zc = Zeroconf()
            browser = CastBrowser(SimpleCastListener(), zeroconf_instance=zc)
            browser.start_discovery()
            with self.lock:
                self.browser = browser
            deadline = monotonic() + self.initial_settle
            previous = None
            while not self.stopped.is_set():
                if self.refresh_requested.is_set():
                    self.refresh_requested.clear()
                    deadline = monotonic() + self.refresh_settle
                rows = device_rows(devices_snapshot(browser))
                state = (rows, monotonic() < deadline)
                if state != previous:
                    self._notify(*state)
                    previous = state
                self.stopped.wait(self.poll_interval)
        except Exception as exc:
            self._notify([], False, "discovery_failed")
        finally:
            with self.lock:
                self.browser = None
            if browser is not None:
                try:
                    browser.stop_discovery()
                except Exception:
                    pass
            if zc is not None:
                try:
                    zc.close()
                except Exception:
                    pass
