# Porting notes — Wings of Fury (Apple II) → browser

How this got from "GSplus on Windows" to "playable in a browser tab with a
PS5 controller". Roughly in the order it happened.

## Phase 0 — Baseline: GSplus on Windows

Started with the GSplus (Apple IIgs emulator) Windows build and the three
Wings of Fury disk images. Default machine speed is the IIgs 2.8 MHz; the
game runs fine there with the keyboard.

## Phase 1 — Drive-2 disk swap

Wings of Fury ships on two sides. The emulator's disk-slot layout needed the
second side mounted as **drive 2** of slot 6 (`s6d1` / `s6d2` in
`config.kegs`), and a copy of side 1 (`wingsoffury1-drive2.dsk`) used so the
game finds its data when it asks for the drive-2 volume.

## Phase 2 — Reverse-engineering the joystick

The Apple II joystick is not a register — it's an RC timing loop:

```
LDA $C070        ; trigger the paddles
LDY #$00
loop: LDA $C064  ; X paddle: bit 7 = still timing
      BPL done
      INY
      BNE loop
      DEY        ; safety net
done: ...
```

- X reader polls `$C064` and stores the result to `$D092`.
- Y reader polls `$C065` and stores to `$D20D`.
- Both are gated by a flag at `$D20E` (`0` = poll, `3` = return cached).

The same code is duplicated three times (sectors `T2S9`, `T3S11`, `T4S13`) —
that's anti-tamper, not three different routines.

Disk layout used throughout: `offset = track*4096 + sector*256`,
16 sectors/track.

## Phase 3 — Disk patch attempt (failed)

Tried patching the routines **on the disk** (rewriting the polling loop to
store fixed values). The game then refused to boot: the copy protection
checksums the three identical copies, and changing one copy tripped it.
Conclusion: don't touch the disk; patch at runtime.

## Phase 4 — In-RAM runtime patch

In the emulator source, after the game has loaded, search RAM for the
reader byte signatures and rewrite them in place:

- X reader (sector `T33S4`) → `LDA $C070; LDA $C0FE; TAY; RTS`
- Y reader (sector `T20S11`) → `LDA $C070; LDA $C0FF; JSR $40E7; TAY;
  JSR $76D6; RTS` (keep the game's own Y post-processing)

Two reserved I/O addresses are served by the emulator:

- `$C0FE` → calibrated X (0–255)
- `$C0FF` → calibrated Y (0–255)

`paddle_calibrated_value()` converts the SDL gamepad axis (−32768…32767)
into 0–255, clamped, so there is **no 8-bit wrap** and no timing friction.

## Phase 5 — WASM port (Emscripten)

Built GSplus with Emscripten (`gsplus-src/`, `env.ps1`, CMake + Ninja).
Gotchas that cost time:

- **OOM at startup** → raised `-sINITIAL_MEMORY=167772160`,
  `-sALLOW_MEMORY_GROWTH=1`, `-sMAXIMUM_MEMORY=536870912`.
- **`requestAnimationFrame` stutter** → replaced with
  `emscripten_set_main_loop(iter, 60, 1)` (rAF throttling in background
  tabs made it crawl).
- **Halt in `micro_sleep`** → the clock code's `dtime >= 1.0` path stalls;
  silenced.
- Preload files (ROM, disks, `config.kegs`) are not tracked as build
  deps — a re-link is needed when they change.
- The emsdk toolchain needs full filesystem access to its temp dirs.

## Phase 6 — The bug hunt (why the stick did nothing)

This was the long part. In order:

1. **Patched the wrong routine.** First search matched the *cached accessor*
   at `$4860`. It "fired", but its polling loop is gated by `$D20E = 3`,
   so it never ran. The real polling lives in `T33S4`/`T20S11`.
2. **Searched both memory banks.** The readers can land in the IIgs slow
   memory (banks `$00/$01`) or fast memory (banks `$E0/$E1`). Widened the
   scan to both.
3. **Froze the gamepad.** The patch dropped the leading `LDA $C070`
   (paddle trigger) — and that read is what calls `joystick_update()` to
   sample the gamepad each frame. Without it, `g_paddle_val` stayed at
   center (128) forever. **Restored `LDA $C070` in both patches.**
4. **Y direction.** The Apple II paddle convention is "up" = *low* counter.
   SDL's `LEFT_Y` is negative toward up, so the Y axis is fed straight
   through (the earlier `-LEFT_Y` is what made climbing impossible).
5. **Worked once, then died.** Wings of Fury reloads its paddle routines
   from disk between flights, wiping the RAM patch. Fix: re-apply the
   patch **every frame** from the emulator's main loop (not a JS timer).

## Phase 7 — Debug tooling

- **`/__console` relay** (`server.py`): the page forwards `console.log` /
  `printf` output to the server so the agent can read the game's console
  without copy-paste.
- **RAM dumper** (`em_dump_y_post`): dumped the Y post-processing bytes
  (`$40E7`, `$76D6`) straight from the running game.
- **Live overlay** (bottom-right, toggle with **O**): shows the raw gamepad
  axis and the Apple IIe value the game receives (dec + hex), plus a dot
  tracking the stick.

## What the final build does

- Patches `T33S4` (X) and `T20S11` (Y) each frame.
- Keeps the `$C070` trigger so the axes refresh.
- Serves `$C0FE` / `$C0FF` from `paddle_calibrated_value()`.
- Survives per-flight code reloads.
- Overlay for live diagnosis.

Playable build: https://github.com/heckman13/wings-of-fury-web
