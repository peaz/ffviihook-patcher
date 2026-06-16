# FFVIIHook Patcher

⚠️ **This is a completely vibecoded patch. Use at your own risk.**

Patches the [FFVIIHook](https://www.nexusmods.com/finalfantasy7rebirth/mods/4) `dxgi.dll` mod to support updated builds of **Final Fantasy VII Rebirth** when emoose hasn't shipped an official update yet.

## What it does

FFVIIHook embeds a version table keyed to specific exe timestamps. When Square Enix ships an update the mod shows _"unsupported game version"_ and disables itself. This script adds a new version entry for the updated exe — including all relocated function offsets — so the mod loads fully with INI override and dev console support.

## Dev Console

![FFVIIHook Dev Console](dev-console-ffvii-rebirth.jpg)

## Requirements

- Python 3.8+
- The **original** `dxgi.dll` from FFVIIHook (not a previously patched copy)
- The updated `ff7rebirth_.exe` from your game installation

## Usage

```bash
python3 patch_dxgi.py
```

Defaults to `dxgi.dll` + `ff7rebirth_.exe` in the current directory, outputs `dxgi_patched.dll`.

```bash
python3 patch_dxgi.py dxgi.dll ff7rebirth_.exe dxgi_patched.dll
```

Then copy `dxgi_patched.dll` into your game's binaries folder and rename it to `xinput1_3.dll`:

```
FINAL FANTASY VII REBIRTH\End\Binaries\Win64\xinput1_3.dll
```

**Note:** The `dxgi` DLL is used here because patching `dxgi.dll` avoids interfering with Xbox controller input. If you use a different xinput DLL name (e.g., `xinput9_1_0.dll`), rename `dxgi_patched.dll` to whatever you use instead of `xinput1_3.dll`.

## Supported builds

| Exe timestamp  | Date            | Status   |
|---------------|-----------------|----------|
| `0x6a16ced2`  | 27 May 2026     | ✅ Patched |

## Official release comparison (May 2026)

When emoose shipped the official `dxgi_new.dll` for the May 2026 build we did a binary diff against our patched version.

**Result: functionally identical.** All 217 exports match. All 20 version-entry slot values match exactly — same RVAs, same constants. The dev console and INI loading work correctly with our patch.

**What differed:**

| Section | Match | Notes |
|---------|-------|-------|
| `.text` | ~23% byte match | Same logic, different compiler output — register allocation and instruction encoding vary |
| `.rdata` | 97.5% | ~400 bytes differ — all virtual-address pointer fixups flowing from the `.data` size delta |
| `.data` | 65% | Official is 512 bytes larger; see below |
| `.pdata` | 84% | Exception handler RVA fixups |

**The 512-byte `.data` gap** is the only structural difference. The official release added an instruction-length / trampoline relocation table (~70 non-zero bytes, rest padding). It encodes which x86 opcodes the hook engine needs to handle specially when copying function prologues into trampolines — specifically relative branches (`0xEB` JMP short, `0x75` JNZ), RIP-relative `LEA` (`0x8D`), VEX/EVEX prefixes (`0xC4`/`0xC5`/`0x62`), and `RET` as a prologue boundary marker. This table lives in `.data` (writable) so the hook engine can update it at runtime.

We also missed **slot[29]** (`0x5089618`) — an additional hook or patch address present in the official entry but not in our `OFFSETS` dict. Its purpose is unknown.

**How to be byte-perfect next time:**

1. Use `dxgi_new.dll` as the new base: `cp dxgi_new.dll internal/dxgi.dll`
2. Update `ENTRY_BASE = 0xaa68` (next free slot in the new base)
3. Add `0x1d: 0x5089618` to `OFFSETS` and investigate what it does

## Updating for a new game build

When Square Enix ships another update the script will print a timestamp warning. To support the new build you need to find the relocated function offsets in the new exe and update the `OFFSETS` dict in `patch_dxgi.py`.

**Tools used for previous analysis:**
- [Ghidra](https://ghidra-sre.org) — decompiler / disassembler (requires building native components on Apple Silicon, see `internal/ghidra_12.1_PUBLIC`)
- Python — binary scanning, xref voting, patch application

**Finding new offsets — general approach:**

1. Load the old and new `ff7rebirth_.exe` in Ghidra
2. For each `code[N]` offset, take a 16–32 byte signature from the old exe and scan the new exe for a unique match
3. For code functions with heavily rewritten prologues, fall back to **xref voting**: find all `CALL` sites to the old function, locate the equivalent call sites in the new exe via surrounding-code context, and let the majority vote determine the new target
4. Verify each result is at a function boundary (preceded by `0xCC` INT3 padding)
5. Crash reports (`CrashContext.runtime-xml`) are invaluable — the faulting address tells you immediately whether a candidate is wrong and narrows down the correct one

## How the version table works

FFVIIHook's `dxgi.dll` contains a table of version entries. Each entry is 240 bytes with this layout:

| Offset | Field | Description |
|--------|-------|-------------|
| `+0x00` | `exe_offset` | RVA within the exe where the version DWORD lives (PE timestamp location) |
| `+0x08` | `expected` | Expected DWORD value (the PE timestamp) |
| `+0x10` | `0xf0` | Constant used by hook handlers |
| `+0x18` | `0x48` | Constant used by hook handlers |
| `+0x20` | `code[4]` | Context init function RVA |
| `+0x28` | `code[5]` | Main game object global pointer RVA |
| `+0x30` | `code[6]` | Hook target — FUN_180001020 |
| `+0x38` | `code[7]` | File-path security hook — enables INI loading |
| `+0x40` | `code[8]` | Always-returns-1 hook |
| `+0x48` | `code[9]` | Byte patch address (write `0xEB`) |
| … | … | Additional optional hooks and byte patch addresses |

The patcher overwrites the oldest (Jan 2025) version entry slot with new values — the existing comparison chain in the DLL already references that memory slot, so no code changes are needed.

## Credits

- **emoose** — original FFVIIHook mod
- Reverse engineering performed with Ghidra + Python on macOS (Apple Silicon)
- Claude Code performing all the work :)
