"""
FFVIIHook dxgi.dll patcher for FF7 Rebirth May 2026 update (exe timestamp 0x6a16ced2)

Usage:
    python3 patch_dxgi.py [dxgi.dll] [ff7rebirth_.exe] [output.dll]

All offsets verified working: dev console + INI loading confirmed functional.
"""

import struct, sys, os

ENTRY_BASE = 0xa670       # file offset of version entry slot in dxgi.dll
NEW_TS     = 0x6a16ced2   # PE timestamp of the May 2026 exe build
NEW_TS_RVA = 0x218        # offset within exe where that timestamp lives

# All RVAs verified for the May 2026 ff7rebirth_.exe build
OFFSETS = {
    2:  0xf0,        # constant
    3:  0x48,        # constant
    4:  0xb1eb58,    # context init function (xref-voted, console+INI confirmed)
    5:  0x8f4b580,   # DAT_148f4b580 — main game object ptr (Ghidra confirmed)
    6:  0x4d851b0,   # hook target FUN_180001020 — fully installed
    7:  0xb65458,    # file-path security hook — enables INI loading
    8:  0xb67430,    # always-returns-1 hook
    9:  0x445c2b2,   # byte patch: write 0xeb (JMP short, 1 byte)
    0xb: 0x1546d10,  # optional hook
    0xc: 0x1546794,  # optional hook
    0x13: 0xbacd8c,  # optional hook
    0x16: 0x4ba4968, # optional hook
    0x17: 0x4ba65de, # byte patch: write 0xe990 (NOP + JMP near, 2 bytes)
    0x18: 0x443f248, # optional hook
    0x19: 0xb2462a,  # byte patch: write 0x9090 (NOP NOP, 2 bytes)
    0x1a: 0xb24634,  # byte patch: write 0x9090 (NOP NOP, 2 bytes)
    0x1b: 0xb2463a,  # byte patch: write 0xe990 (NOP + JMP near, 2 bytes)
    0x1c: 0x445bd1d, # byte patch: write DWORD 0x9000000
}

def get_exe_timestamp(exe):
    e = struct.unpack_from('<I', exe, 0x3c)[0]
    return struct.unpack_from('<I', exe, e+8)[0]

def patch(dll_path, exe_path, out_path):
    dll = bytearray(open(dll_path,'rb').read())
    exe = open(exe_path,'rb').read()

    ts = get_exe_timestamp(exe)
    if ts != NEW_TS:
        print(f"WARNING: exe timestamp {hex(ts)} != expected {hex(NEW_TS)}")

    entry = bytearray(0xf0)
    struct.pack_into('<Q', entry, 0*8, NEW_TS_RVA)  # exe_offset
    struct.pack_into('<Q', entry, 1*8, NEW_TS)       # expected timestamp
    for idx, val in OFFSETS.items():
        struct.pack_into('<Q', entry, idx*8, val)

    dll[ENTRY_BASE:ENTRY_BASE+0xf0] = entry
    open(out_path,'wb').write(dll)

    print(f"Patched '{os.path.basename(dll_path)}' → '{out_path}'")
    print(f"  exe timestamp : {hex(ts)}")
    print(f"  code[4]       : {hex(OFFSETS[4])}  (context init, console verified)")
    print(f"  code[5]       : {hex(OFFSETS[5])}  (main game object ptr)")
    print(f"  code[6]       : {hex(OFFSETS[6])}  (hook fully installed)")
    print(f"  code[7]       : {hex(OFFSETS[7])}  (INI path gate)")
    print(f"  code[8]       : {hex(OFFSETS[8])}  (always returns 1)")
    print()
    print("Install: copy dxgi.dll, copy to End\\Binaries\\Win64\\")

if __name__ == '__main__':
    a = sys.argv[1:]
    dll_path = a[0] if len(a)>0 else 'dxgi.dll'
    exe_path = a[1] if len(a)>1 else 'ff7rebirth_.exe'
    out_path = a[2] if len(a)>2 else 'dxgi_patched.dll'
    for p in (dll_path, exe_path):
        if not os.path.isfile(p):
            sys.exit(f"Error: not found: {p}")
    patch(dll_path, exe_path, out_path)
