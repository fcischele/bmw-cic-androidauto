# Everything needed to build, no QNX licence: tools/build/open wraps Debian's SH4 GCC.
FROM debian:13-slim AS build
# The i386 libraries are for the optional TI tools (toolchains/c6000_7.4.24), 32-bit programs.
RUN dpkg --add-architecture i386 \
 && apt-get update \
 && apt-get install -y --no-install-recommends python3 gcc-sh4-linux-gnu g++-sh4-linux-gnu libc6:i386 libstdc++6:i386 zlib1g:i386 \
 && rm -rf /var/lib/apt/lists/*
COPY tools/build/open /opt/open
RUN python3 /opt/open/setup.py /opt/qnx
ENV QNX_HOST=/opt/qnx \
    QNX_TARGET=/opt/qnx \
    C6X_ROOT=/src/toolchains/c6000_7.4.24 \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /src
ENTRYPOINT ["python3", "tools/build/build.py"]

# ./scripts/emu.sh: the built SH4 library in qemu, with a fake phone.
FROM build AS emu
RUN apt-get update \
 && apt-get install -y --no-install-recommends qemu-user libc6-dev-sh4-cross ffmpeg openssl \
 && rm -rf /var/lib/apt/lists/*
COPY tools/emu src/libcicaa/aa_ring.h src/common/aap_paths.h /opt/emu/
# execstack: QNX libraries do not say what stack they need, and glibc 2.41 then wants an executable one.
RUN cd /opt/emu && L=/usr/sh4-linux-gnu \
 && sh4-linux-gnu-gcc -m4 -ml -O1 -fPIC -Wall -Wno-builtin-declaration-mismatch -fno-builtin -U_TIME_BITS -U_FILE_OFFSET_BITS -shared \
        -Wl,-soname,libc.so.2 -o $L/lib/libc.so.2 shim.c \
 && for n in libusbdi libasound; do sh4-linux-gnu-gcc -shared -nostdlib -Wl,-soname,$n.so.2 -o $L/lib/$n.so.2 -x c /dev/null; done \
 && mkdir -p $L/usr/lib && ln -s ../../lib/ld-linux.so.2 $L/usr/lib/ldqnx.so.2 \
 && /opt/qnx/usr/bin/ntosh-gcc-3.3.5 -m4 -ml -std=gnu99 -Os -Wall -c hu.c -o hu.o && /opt/qnx/usr/bin/ntosh-gcc-3.3.5 -m4 -ml -Wl,-z,execstack hu.o -o hu \
 && for n in hu phone; do openssl req -x509 -newkey rsa:2048 -nodes -days 7300 -subj "/CN=emulated $n" -keyout $n.key -out $n.crt; done \
 && chmod a+r *.key
ENTRYPOINT ["python3", "/opt/emu/emu.py"]
