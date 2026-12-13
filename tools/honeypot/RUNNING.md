# Run the honeypot all the time (Windows)

This is the live setup on this PC.  The watcher runs with no window, starts at
every logon, and keeps one copy only.

## What is where

| Item | Path |
|---|---|
| Repo (working folder) | `C:\Users\rootkrnl\Downloads\wips\a-better-antivirus` |
| Python that runs the tool | `C:\Users\rootkrnl\abahoneypot\runtime\py312\pythonw.exe` |
| Manifest of planted decoys | `%LOCALAPPDATA%\ABA-Honeypot\manifest.json` |
| Alerts (JSON lines) | `%LOCALAPPDATA%\ABA-Honeypot\alerts.log` |
| Watcher text output | `%LOCALAPPDATA%\ABA-Honeypot\watch.out` |
| Single-copy lock (the pid) | `%LOCALAPPDATA%\ABA-Honeypot\watch.pid` |
| Logon launcher | `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\ABA-Honeypot.vbs` |

## Start it

```bat
cd /d "C:\Users\rootkrnl\Downloads\wips\a-better-antivirus"
"C:\Users\rootkrnl\abahoneypot\runtime\py312\pythonw.exe" tools\honeypot/honeypot.py watch
```

`pythonw.exe` has no console, so the window closes at once and the watcher keeps
running.  A second start prints "another watcher is already running" and exits
with code 3; the lock file holds the pid of the live copy.

If you want to see it while it runs, use `python.exe` instead of `pythonw.exe`.
That copy stops when you close the window.

## Check it is alive

```powershell
Get-Content "$env:LOCALAPPDATA\ABA-Honeypot\watch.pid"
Get-Process pythonw | Select-Object Id, Path
Get-Content "$env:LOCALAPPDATA\ABA-Honeypot\watch.out" -Tail 5
```

The pid in the file must be a running `pythonw.exe`.  If the file is stale, the
next start removes it and takes the lock.

## See the alerts

```powershell
Get-Content "$env:LOCALAPPDATA\ABA-Honeypot\alerts.log" -Tail 20
```

One JSON line per event, for example:

```json
{"time": "2026-12-13T11:32:14+00:00", "event": "read", "path": "C:\\Users\\rootkrnl\\Desktop\\passwords.txt", "decoy": "desktop-passwords"}
```

`event` is `read` (a decoy was opened) or `modified` (it was changed).  The same
line goes to `watch.out` in a readable form.

To check the decoys themselves: `python tools/honeypot/honeypot.py status`.

## Stop it

```powershell
Stop-Process -Id (Get-Content "$env:LOCALAPPDATA\ABA-Honeypot\watch.pid")
```

It stays stopped until the next logon, then the Startup entry starts it again.

## Remove it

```bat
cd /d "C:\Users\rootkrnl\Downloads\wips\a-better-antivirus"
"C:\Users\rootkrnl\abahoneypot\runtime\py312\python.exe" tools\honeypot\honeypot.py remove --yes
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\ABA-Honeypot.vbs"
```

`remove` deletes only the decoy files this tool planted and that are still
unchanged.  It keeps a decoy that something edited.  Then delete
`%LOCALAPPDATA%\ABA-Honeypot` and, if you want, the `abahoneypot` folder with
its Python runtime.

## Why a separate Python

The Python from the Microsoft Store runs in a package container.  It redirects
new folders under `AppData` into
`%LOCALAPPDATA%\Packages\PythonSoftwareFoundation.Python.3.12_*\LocalCache`,
where a stealer does not look.  The tool now warns when it sees this.  The
runtime in `C:\Users\rootkrnl\abahoneypot\runtime\py312` is the official
python.org embeddable build: no installer, no registry entry, no admin rights,
and it writes to the real profile.

## Limits

- Read detection is the polling watcher only.  It needs NTFS last-access
  updates, which this PC does.  SACL detection is not enabled (it needs admin).
- The watcher must stay running.  It does not restart itself if it crashes; the
  next logon starts it again.
- If you move the repo or the runtime folder, fix the path in the `.vbs`.
