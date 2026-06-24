"""
File Watcher for Korvix3D Blender Add-on
Monitors shared folder for new .json files using bpy.app.timers (no external deps).
"""

import os
import glob
import bpy

_POLL_INTERVAL = 1.0  # seconds between checks


class FileWatcher:
    """Polls a folder for new .json files on Blender's main thread via bpy.app.timers."""

    def __init__(self, watch_folder: str, callback):
        self.watch_folder = watch_folder
        self.callback = callback
        self.is_running = False
        self._seen_files: set = set()
        self._timer_fn = None

    def start(self):
        if self.is_running:
            return

        if not os.path.exists(self.watch_folder):
            try:
                os.makedirs(self.watch_folder, exist_ok=True)
            except Exception as e:
                print(f"[Korvix3D] FileWatcher: could not create folder: {e}")
                return

        # Seed seen-files with whatever is already there so we don't
        # fire callbacks for pre-existing files on startup.
        self._seen_files = set(glob.glob(os.path.join(self.watch_folder, "*.json")))
        self.is_running = True

        # Keep a bound reference so we can unregister it later.
        self._timer_fn = self._poll
        bpy.app.timers.register(self._timer_fn, first_interval=_POLL_INTERVAL, persistent=True)
        print("[Korvix3D] File watcher started (bpy.app.timers)")

    def _poll(self) -> float | None:
        """Called by bpy.app.timers on the main thread. Returns next interval or None to stop."""
        if not self.is_running:
            return None  # Unregisters the timer

        try:
            if os.path.exists(self.watch_folder):
                current = set(glob.glob(os.path.join(self.watch_folder, "*.json")))
                new_files = current - self._seen_files
                self._seen_files = current

                for file_path in sorted(new_files):
                    try:
                        self.callback(file_path)
                    except Exception as e:
                        print(f"[Korvix3D] FileWatcher callback error: {e}")
        except Exception as e:
            print(f"[Korvix3D] FileWatcher poll error: {e}")

        return _POLL_INTERVAL  # Reschedule

    def stop(self):
        if not self.is_running:
            return

        self.is_running = False  # _poll will return None on next tick and auto-unregister

        # Also try to unregister immediately in case the timer hasn't fired yet.
        if self._timer_fn is not None:
            try:
                if bpy.app.timers.is_registered(self._timer_fn):
                    bpy.app.timers.unregister(self._timer_fn)
            except Exception:
                pass
            self._timer_fn = None

        print("[Korvix3D] File watcher stopped")

    def is_active(self) -> bool:
        return self.is_running


def register():
    pass


def unregister():
    pass
