"""Kill-switch demo: shows the real tray icon and Ctrl+Alt+K hotkey, using a
separate demo state file so it never pauses/resumes Claude's actual control.

Run:  .venv\\Scripts\\python tools\\killswitch_demo.py      (or double-click
killswitch-demo.cmd). Close the window or press Ctrl+C to stop.
"""
import ctypes
import sys
import time
from pathlib import Path

ctypes.windll.shcore.SetProcessDpiAwareness(2)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import killswitch  # noqa: E402

DEMO_STATE = killswitch.STATE_DIR / "demo-state.json"
DEMO_STATE.unlink(missing_ok=True)
state = killswitch.ControlState(DEMO_STATE)


def on_change(paused: bool) -> None:
    stamp = time.strftime("%H:%M:%S")
    print(f"  [{stamp}]  " + ("PAUSED  - tray icon is RED   (Claude's tools would all refuse)"
                              if paused else
                              "ACTIVE  - tray icon is GREEN (Claude's tools work)"), flush=True)


print("Kill-switch demo (uses a demo state; Claude's real control is not affected)\n")
killswitch.start_controller(state, on_change=on_change)
if not killswitch.OWNER.wait(5):
    print("Ctrl+Alt+K is already owned by a running windows-control server, so this demo\n"
          "cannot show its own icon. Use the server's tray icon instead, or stop it first.")
    input("\nPress Enter to close.")
    raise SystemExit(1)

print("  Look at the taskbar, bottom-right: a GREEN 'C' icon")
print("  (Windows 11 may hide it behind the ^ arrow - drag it onto the taskbar).\n")
print("  Try:  click the icon   or   press Ctrl+Alt+K   (each toggles)\n")
on_change(False)
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nDemo stopped; the icon disappears.")
