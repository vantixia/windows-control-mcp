# windows-control: Windows desktop controller MCP server

An [MCP](https://modelcontextprotocol.io) server that lets an AI agent drive a Windows PC
the way a person does: see the screen, move/click/drag/scroll, type, use hotkeys, click UI
elements by name, manage windows, and open/close programs without overloading the hardware.

It is a standard **stdio** MCP server, so it works with any MCP-capable agent
(Claude Code, Codex CLI, Gemini CLI, Antigravity, and others; see
[Use it with other agents](#use-it-with-other-agents)).

> **Warning:** this server can see your screen and control your mouse and keyboard.
> Learn the kill switch (**Ctrl+Alt+K**) before first use. See [Safety](#kill-switch).

## Requirements
- Windows 10/11
- Python 3.14 (any 3.14.x; other versions may lack prebuilt wheels for the pinned packages)
- An MCP-capable agent/CLI

## Install
```powershell
git clone https://github.com/vantixia/windows-control-mcp
cd windows-control-mcp
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
`setup.ps1` builds `.venv`, installs `requirements.txt`, runs the tests and, if the
`claude` CLI is present, registers the server with Claude Code. For any other agent run it with
`-NoRegister` (it still builds the venv and prints the exact command/args to use):
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -NoRegister
```

Manual install, if you prefer:
```powershell
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
```

## Use it with other agents
Every agent needs the same two things, an absolute **command** and **args**:

| Field   | Value |
|---------|-------|
| Transport | `stdio` |
| Command | `<repo>\.venv\Scripts\python.exe` |
| Args    | `<repo>\server.py` |
| Env     | none required (optional `WINCTL_*` tuning, see below) |

Use absolute paths and, in JSON, double the backslashes (`C:\\Tools\\windows-control-mcp\\server.py`).
Restart the agent after editing its config. The server name below is `windows-control`; any
name works.

> Only Claude Code has been tested by the authors. The snippets below follow each
> tool's documented MCP config format but may change between versions; if one
> does not match, check that tool's MCP docs and use the table above.

**Claude Code**
```powershell
claude mcp add windows-control --scope user -- C:\Tools\windows-control-mcp\.venv\Scripts\python.exe C:\Tools\windows-control-mcp\server.py
```

**Codex CLI**: `~/.codex/config.toml`
```toml
[mcp_servers.windows-control]
command = "C:\\Tools\\windows-control-mcp\\.venv\\Scripts\\python.exe"
args = ["C:\\Tools\\windows-control-mcp\\server.py"]
```

**Gemini CLI**: `~/.gemini/settings.json`
```json
{
  "mcpServers": {
    "windows-control": {
      "command": "C:\\Tools\\windows-control-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Tools\\windows-control-mcp\\server.py"]
    }
  }
}
```

**Antigravity, Cursor, VS Code, Windsurf, DeepCode, ZCode and other JSON-config agents**:
open the agent's MCP settings (often "Manage MCP servers" or "Edit MCP config"), add a custom
stdio server, and use the same `command`/`args` shape as the Gemini example. Some clients
wrap it as `"mcpServers"`, others as `"servers"`; follow the key your client uses.

**Generic recipe for any agent platform**
1. Find where the agent stores MCP servers (a settings UI, `mcp.json`, or a `config.toml`).
2. Add a new **stdio / local command** server (not HTTP/SSE).
3. Set command to the venv's `python.exe` and args to `server.py`, both absolute paths.
4. Restart the agent and list its tools. You should see `screenshot`, `mouse_click`,
   `type_text`, `ui_find`, `launch_program` and so on.
5. Test with a harmless request ("take a screenshot"), then check the kill switch.

### What to check on non-Claude clients
- **Images:** `screenshot` returns an image. If the client drops image results, the agent
  is blind and the look-act-verify loop will not work.
- **Server instructions:** operating rules are sent as MCP server instructions. A client that
  ignores them loses that guidance, but the safety checks in `safety.py` still run in the server.
- **Strict schemas:** some clients validate tool JSON schemas strictly; if a tool is missing
  from the list, report it as an issue with the client name and version.
- **Auto-approval:** do not set the agent to auto-approve every tool call on this server unless
  you are watching. Keep the kill switch within reach.

## Usage
Once connected, just ask in plain language, e.g. "open Spotify and play my liked songs"
or "snap VS Code left and Chrome right". Tools follow a look, act, verify loop: take a
screenshot, act (prefer `ui_find`/`ui_click` by control name over pixel guessing), then
screenshot again to confirm.

## Troubleshooting
- **Server not listed / fails to start:** run `.venv\Scripts\python server.py` in a terminal;
  an import error means the venv or `pip install -r requirements.txt` is incomplete.
- **pip fails on numpy/opencv/pywin32:** you are probably on a Python version without wheels
  for the pinned versions. Install Python 3.14 alongside (the launcher `py -3.14` picks it).
- **Every tool says it is paused:** press Ctrl+Alt+K to resume (the agent cannot do this).
- **Clicks do nothing:** retry the call with `mode="real"` (see below).
- **Wrong click positions:** check display scaling; screenshots are downscaled by `WINCTL_SHOT_MAX_WIDTH`.

## Kill switch
Press **Ctrl+Alt+K** (or click the tray icon: green = active, red = paused) to pause
all of Claude's control instantly; press again to resume. While paused every tool
refuses, and there is no tool Claude can use to un-pause. The state survives
restarts and is shared by all Claude sessions
(`%LOCALAPPDATA%\windows-control\control-state.json`).

Emergency stop (still works): slam the mouse into the **top-left corner** of the
main screen.

## Claude's own cursor
You keep your mouse and keyboard focus; Claude works beside you. Input tools run
in the background by default (`mode="auto"`), and an orange **Claude** arrow shows
where Claude is acting. That arrow is click-through and hidden from screenshots.
Design: `docs/claude-cursor-spec.md`.

| Route | Used for | Your cursor/focus |
|---|---|---|
| UI Automation | buttons, links, checkboxes, list items; text in Chrome/Edge/Electron fields | untouched |
| Window messages | clicks, scrolling, typing in classic Win32 apps | untouched |
| Borrow | hotkeys, drags, Enter in Chromium, apps that ignore the above | taken for a moment, then put back |

`mode="real"` forces the real cursor; `mode="background"` never touches it.
Known limits: Tk and some games/UWP surfaces ignore background input (auto mode
borrows), and in Chromium text is appended at the end of the clicked field.

## Tools (24)
| Area | Tools |
|---|---|
| Mouse | `mouse_click` `mouse_move` `mouse_drag` `mouse_scroll` `mouse_position` |
| Keyboard | `type_text` (any Unicode) `press_key` `hotkey` |
| Vision | `screenshot` (grid labelled in real coords, per-monitor/window/region) `find_on_screen` (OpenCV) `pixel_color` |
| UI Automation | `ui_find` `ui_click` — click "Save", "OK", menu items by name |
| Windows | `list_windows` `focus_window` `window_action` (min/max/restore/close/move/resize/snap) |
| Programs | `launch_program` `close_program` `list_running_apps` `system_status` `reclaim_memory` `wait` |
| Gated | `privileged_action` — downloads/installs, only after you click **Yes** |
| Status | `control_status` — active/paused, Claude's target window (works while paused) |

## Safety model
* **No downloads/installs without you.** Install/download commands (winget,
  choco, pip, npm/npx, msiexec, curl/wget/iwr, git clone, ...), installer files
  (`*.msi`, `*setup*.exe`), direct-download URLs, the Store, and
  Download/Install buttons are blocked in `launch_program`, `type_text` and
  `ui_click`. The only way through is `privileged_action`, which pops a native
  Windows Yes/No dialog (default **No**, auto-No after 2 min). While it is open
  all input tools are locked, so Claude can't click Yes itself. This works even
  with Claude Code's bypass-permissions mode on.
* **Hardware protection.** Before launching, RAM/CPU are checked in two tiers:
  heavy apps (browsers, IDEs, Office, unknown) need ≥1500 MB free and ≤88% RAM;
  light apps (Notepad, Calculator, Explorer, Settings, URLs) only need ≥600 MB
  and ≤95%. Under pressure Claude closes background windows **it opened itself**
  (never yours), or refuses and lists the biggest memory users.
* **Never kills** system processes (lsass, csrss, explorer, svchost, dwm, ...) or
  Claude/the terminal hosting it. Force-closing an app also needs your Yes.
* **Audit trail**: every action goes to `actions.log`.

### Known limit
Pixel clicks (`mouse_click` at coordinates) can't be inspected for meaning, so a
determined click on a website's "Download" link isn't technically preventable;
the server instructions forbid it, and downloads still can't be *run/installed*
without the dialog. Check `actions.log` if in doubt.

## Tuning (env vars in the MCP config)
`WINCTL_MIN_FREE_MB` `WINCTL_MAX_MEM_PERCENT` `WINCTL_HARD_MIN_FREE_MB`
`WINCTL_HARD_MAX_MEM_PERCENT` `WINCTL_MAX_CPU_PERCENT` `WINCTL_MAX_APPS`
`WINCTL_SHOT_MAX_WIDTH`

## Dev
```
.venv\Scripts\python -m pytest -q        # 78 policy/routing/kill-switch tests
claude mcp remove windows-control --scope user    # uninstall
```

## License
MIT. See `LICENSE`.
