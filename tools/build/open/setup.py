#!/usr/bin/env python3
"""Free replacement of the QNX Momentics tools for tools/build/build.py: Debian/Ubuntu's sh4-linux-gnu GCC, the declarations in
include/ and link-only stubs of the car's libraries.

Usage:  python3 tools/build/open/setup.py <dir>      then  QNX_HOST=<dir> QNX_TARGET=<dir> python3 tools/build/build.py
Needs:  gcc-sh4-linux-gnu, g++-sh4-linux-gnu (binutils comes with them); CROSS changes the prefix.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CROSS = os.environ.get('CROSS', 'sh4-linux-gnu-')

# The compiler is told to behave like gcc 3.3.5 where the car or the source depends on it:
#  - plain SH4: Debian's gcc lets the assembler take SH4A instructions; here one stops the build
#  - no Linux run-time support: stack protector, fortify, gUSA atomics, C++ static guards, exception tables, GOT hardening
#  - old language rules: gnu89 inline, common symbols, C++98; aliasing and overflow not used to optimise
COMMON = ('-nostdinc -isystem @GCC@ -isystem @INC@ -D__QNXNTO__ -D__QNX__ -D__SH__ -D__LITTLEENDIAN__ -U__linux__ -U__linux -Ulinux '
          '-U__gnu_linux__ -U_FORTIFY_SOURCE -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables '
          '-Wa,--isa=sh4 -matomic-model=none -fno-strict-aliasing -fwrapv -fno-delete-null-pointer-checks -fcommon')
LINK = '-Wl,--hash-style=sysv -Wl,-z,max-page-size=0x1000 -Wl,-z,norelro -Wl,-z,noseparate-code -Wl,-z,nocombreloc -Wl,--no-eh-frame-hdr -Wl,--build-id=none'
CC = '''#!/bin/sh
case " $* " in
*" -c "*) exec @X@ @COMMON@ @LANG@ "$@" ;;
*" -shared "*) exec @X@ -nostdlib -L@DIR@/stubs @LINK@ "$@" -lgcc ;;
*) exec @X@ -nostdlib -no-pie -L@DIR@/stubs @LINK@ -Wl,-Ttext-segment=0x08040000 -Wl,--dynamic-linker=/usr/lib/ldqnx.so.2 \\
        @DIR@/crt.o "$@" -lc -lgcc ;;
esac
'''


STRIP = '''#!/usr/bin/env python3
# strip, then blank the PT_GNU_STACK header: Linux only, QNX's loader has never seen one
import struct, subprocess, sys
subprocess.run(['@X@strip'] + sys.argv[1:], check=True)
f = sys.argv[-1]
d = bytearray(open(f, 'rb').read())
phoff, = struct.unpack_from('<I', d, 28)
size, n = struct.unpack_from('<HH', d, 42)
for at in range(phoff, phoff + n * size, size):
    if struct.unpack_from('<I', d, at)[0] == 0x6474e551:
        d[at:at + size] = bytes(size)
open(f, 'wb').write(d)
'''


def main():
    out = Path(sys.argv[1]).resolve()
    tools = out / 'usr/bin'
    stubs = out / 'stubs'
    for d in (tools, stubs, out / 'shle/lib', out / 'usr/lib/gcc-lib/sh-unknown-nto-qnx6.3.0/3.3.5/pic'):
        d.mkdir(parents=True, exist_ok=True)

    def run(*a):
        return subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True).stdout.strip()

    def script(name, text):
        (tools / name).write_text(text)
        (tools / name).chmod(0o755)

    gcc = CROSS + 'gcc'
    libgcc = Path(run(gcc, '-m4', '-ml', '-print-libgcc-file-name'))
    common = COMMON.replace('@GCC@', str(libgcc.parent / 'include')).replace('@INC@', str(HERE / 'include'))
    for name, tool, lang in (('ntosh-gcc-3.3.5', gcc, '-fgnu89-inline -Werror=implicit-function-declaration'),
                             ('ntosh-g++-3.3.5', CROSS + 'g++', '-std=gnu++98 -fno-threadsafe-statics')):
        script(name, CC.replace('@X@', tool).replace('@COMMON@', common).replace('@LANG@', lang)
               .replace('@LINK@', LINK).replace('@DIR@', str(out)))
    script('ntosh-as', f'#!/bin/sh\nexec {CROSS}as "$@"\n')
    script('ntosh-strip', STRIP.replace('@X@', CROSS))
    script('ntosh-ld', f'#!/bin/sh\nexec {CROSS}ld {LINK.replace("-Wl,-z,", "-z ").replace("-Wl,", "")} -T {out}/shared.ld "$@"\n')
    # Static constructors: Momentics' link of the plugin leaves them out (no DT_INIT), and AAPlugin's only set zeros.
    default = run(CROSS + 'ld', '-EL', '-shared', '-z', 'noseparate-code', '-z', 'norelro', '-z', 'nocombreloc', '--verbose')
    script_text = default.split('=' * 50)[1]
    script_text, n = re.subn(r'\.init_array\s+:', '.init_array_unused :', script_text)
    if n != 1:
        raise SystemExit("unexpected default linker script: .init_array not found")
    (out / 'shared.ld').write_text(script_text)
    run(gcc, '-m4', '-ml', '-Wa,--isa=sh4', '-c', HERE / 'crt.S', '-o', out / 'crt.o')
    shutil.copyfile(libgcc, out / 'usr/lib/gcc-lib/sh-unknown-nto-qnx6.3.0/3.3.5/pic/libgcc.a')

    # Link-only libraries: just the functions known to exist in the car (imported by the 1.1.3 release).
    for soname, syms in json.loads((HERE / 'car_symbols.json').read_text()).items():
        s = stubs / (soname + '.s')
        s.write_text('.text\n' + ''.join(f'.global {n}\n.type {n},@function\n{n}: .long 0\n' for n in syms['functions'])
                     + '.data\n' + ''.join(f'.global {n}\n.type {n},@object\n.size {n},{z}\n{n}: .space {z}\n'
                                           for n, z in syms.get('data', {}).items()))
        o = stubs / (soname + '.o')
        run(CROSS + 'as', '-little', '-o', o, s)
        lib = stubs / (soname.split('.so')[0] + '.so')
        run(CROSS + 'ld', '-EL', '-shared', '-soname', soname, '-o', lib, o)
    shutil.copyfile(stubs / 'libc.so', out / 'shle/lib/libc.so.2')
    print(f'Open toolchain ready: QNX_HOST={out} QNX_TARGET={out}')


if __name__ == '__main__':
    main()
