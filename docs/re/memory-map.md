# Memory map and free space

## Mapping - verified (code and data addresses resolved in the emulator)

- 2 MB SA-1 cartridge (map mode $23, chipset $35). Banks `$00-$3F`:`$8000-$FFFF` = 32 KB pages, `$C0-$DF` = the ROM
  linearly. File offset = `address - $C00000` for `$C0+`; `(bank << 15) | (address & $7FFF)` for `$00-$3F`.
- The game code runs in both views (`$00:AB06`, `$C2:7DE7`).
- **The SA-1 CPU does nothing during play.** It is started once at boot (`$00:8009`), then held in reset: PC fixed at
  `$01:81B0` over 600 frames of a race and 600 of the menus. Hooks and probes only need the S-CPU. I-RAM `$3000-$37FF` is in use
  as plain fast RAM (the OAM buffer is at `$32CB`).
- DMA goes through `$00:AA8E`/`$00:AB06`; `$00:A2B8` and `$00:A260` queue a transfer (arguments on the stack).
- Tasks: `$00:ABB4` sets the next step, `$00:ABC6` yields, `$00:AC32` starts one, `$00:AD50` ends one.

## Free ROM - signature verified, use still to be proven

Every 32 KB page is filled at its end with **its own page number** (page $01 with 01, $07 with 07); the page's last byte is
different. About 73 KB in 30 runs. Largest:

| File offset | Bytes | Page |
|---|---|---|
| `0x00C90E` | 0x36F1 | $01 |
| `0x03DDE0` | 0x221F | $07 |
| `0x0AE3D8` | 0x1C27 | $15 |
| `0x16EBEA` | 0x1415 | $2D |
| `0x17F002` | 0xFFD | $2F |
| `0x04F051` | 0xFAE | $09 |
| `0x19F087` | 0xF78 | $33 |
| `0x01746A` | 0xB95 | $02 |

`0x03DDE0` is beside the backup-error text; bank $C2 (commentary) has only 0xE9 bytes (`0x02FF16`), so longer commentary needs
the pointer format widened or the text moved. The ROM can also grow to 4 MB; whether the SA-1 bank registers reach it without changes is not tested.

## Free WRAM - guess

Bytes that stayed 0 in four dumps (two menus, two in a race): `$7E:9E39-$FFFF`, `$7E:6D30-$9C2B`, `$7E:2480-$3027`. Endings and
2P modes were not dumped. Prove a range with a write watch before using it.
