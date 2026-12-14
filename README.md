# Wings of Fury — browser (WASM) build of GSplus, with analog gamepad support

A WebAssembly build of the [GSplus](https://github.com/ghackwrench/gsplus) Apple IIgs
emulator, wired up to run the classic **Wings of Fury** (Apple II) with a modern
gamepad. Includes a small in-RAM patch that reroutes the game's joystick reader
straight to calibrated gamepad values.

## What's here

| Path | Purpose |
| --- | --- |
| `gsplus-src/` | GSplus emulator source (GPLv3). Contains the joystick patch + $C0FE/$C0FF magic I/O. |
| `server.py` | Tiny static server with a `/__console` relay endpoint (used for debugging). |
| `env.ps1` | Sets up emsdk / cmake / ninja paths for the build. |
| `web-assets/config.kegs` | GSplus config (disk slots, joystick scale/trim). |
| `dist/` | Built output (generated; not committed). |

## How the gamepad works

Wings of Fury polls the Apple II paddles (`$C064`/`$C065`) in a tight 8-bit
timing loop. On a modern gamepad that loop is fuzzy, so the build instead:

1. **Patches the two real paddle readers in RAM** (`T33S4` = X, `T20S11` = Y)
   so they read a calibrated value directly from two reserved I/O addresses:
   - `$C0FE` → calibrated X (0–255)
   - `$C0FF` → calibrated Y (0–255)
2. **Keeps the `$C070` paddle trigger**, which is what refreshes the gamepad
   raw axes each frame.
3. **Re-applies the patch every frame** — the game reloads its paddle routines
   from disk between flights, which would otherwise wipe the patch.
4. Uses the emulator's `paddle_calibrated_value()` so the value is clamped to
   0–255 (no 8-bit wrap) and the `+`/`-` keys can scale emulation speed.

The live overlay (bottom-right, toggle with **O**) shows the raw Windows
gamepad axis and the Apple IIe value the game receives (dec + hex).

## Build

Requirements: Windows, PowerShell, the emsdk toolchain (installed by
`env.ps1`/the project setup), CMake + Ninja.

```powershell
. .\env.ps1
cmake -S gsplus-src -B build-web -G Ninja ...
cmake --build build-web --target gsplus-sdl
```

The build produces `build-web/gsplus.{html,js,wasm,data}`; copy those into
`dist/` and run `python server.py 8080`, then open
`http://127.0.0.1:8080/gsplus.html`.

Any static server works (the files must be served over HTTP — browsers block
`fetch()` of the `.wasm`/`.data` from `file://`). An nginx example lives in
`deploy/nginx.conf`; point its `root` at `dist/`.

## Assets (bring your own)

`web-assets/` must contain **your own** copies of:

- `ROM` — an Apple IIgs ROM image
- `wingsoffury1-drive2.dsk`, `wingsoffury2.dsk` — the Wings of Fury disks

These are copyrighted and are **not** committed or redistributed here.

## License

GSplus is GPLv3 — see `gsplus-src/`. The joystick patch and glue code are
released under the same license.
