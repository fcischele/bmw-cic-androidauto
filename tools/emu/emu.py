#!/usr/bin/env python3
"""Runs the release's own SH4 libcicaa.so in qemu against a fake Android Auto phone (see docs/guide/emulator.md).
Checks AOA, TLS, the channels, the keys, and that the video which comes out is the one the phone sent.

Usage (through ./scripts/emu.sh):  emu.py [zip] [--sd] [--unplug] [--seconds n]
"""
import argparse
import glob
import os
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

AAP = Path('/mnt/hbdebug/aap')
SHM = Path('/dev/shmem')
EMU = Path('/opt/emu')
FIRST, LAST, CONTROL, ENC = 1, 2, 4, 8


def say(*a):
    print('[phone]', *a, flush=True)


def sh(*a, **k):
    return subprocess.run([str(x) for x in a], check=True, capture_output=True, **k).stdout


# ---- protobuf, just enough ----
def var(v):
    out = b''
    while v > 127:
        out += bytes([v & 127 | 128])
        v >>= 7
    return out + bytes([v])


def pb(**f):
    return b''.join(var(int(k[1:]) << 3 | (2 if isinstance(v, bytes) else 0)) + (var(len(v)) + v if isinstance(v, bytes) else var(v))
                    for k, v in f.items())


def parse(b):
    out, i = {}, 0

    def rd():
        nonlocal i
        v = s = 0
        while True:
            c = b[i]
            i += 1
            v |= (c & 127) << s
            s += 7
            if c < 128:
                return v
    while i < len(b):
        k = rd()
        v = rd()
        if k & 7 == 2:
            v, i = b[i:i + v], i + v
        elif k & 7:
            raise ValueError(f'wire type {k & 7}')
        out.setdefault(k >> 3, []).append(v)
    return out


def signed(v):
    return v - (1 << 64) if v >> 63 else v


def pictures(annexb):
    """Annex-B stream -> one bytes object per picture (parameter sets stay with the IDR that follows)."""
    out, cur = [], b''
    for nal in annexb.replace(b'\0\0\0\1', b'\0\0\1').split(b'\0\0\1')[1:]:
        cur += b'\0\0\0\1' + nal
        if nal[0] & 31 in (1, 5):
            out.append(cur)
            cur = b''
    return out


def video(size, seconds, path):
    sh('ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=size={size}:rate=25:duration={seconds}', '-c:v', 'libx264',
       '-profile:v', 'baseline', '-pix_fmt', 'yuv420p', '-preset', 'fast', '-b:v', '4M', '-g', '50', '-x264-params',
       'ref=1:slices=1:aud=0:sei=0', '-bsf:v', 'filter_units=remove_types=6', '-f', 'h264', path)
    return pictures(path.read_bytes())


class Phone:
    def __init__(self, opt):
        self.opt = opt
        self.listener = socket.create_server(('127.0.0.1', 0))
        self.port = self.listener.getsockname()[1]
        self.keys, self.location, self.audio_acks, self.acks = [], None, 0, 0
        self.sent, self.closed, self.error = 0, False, None
        self.sync = threading.Condition()
        self.tx = threading.Lock()

    def run(self):
        try:
            self.session()
        except Exception as e:      # reported by main()
            self.error = e

    # ---- frames ----
    def exact(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c:
                raise EOFError
            b += c
        return b

    def frame(self):
        ch, fl, n = struct.unpack('>BBH', self.exact(4))
        if fl & 3 == FIRST:
            self.exact(4)
        return ch, fl, self.exact(n)

    def raw(self, ch, fl, body, total=None):
        self.s.sendall(struct.pack('>BBH', ch, fl, len(body)) + (struct.pack('>I', total) if total is not None else b'') + body)

    def send(self, ch, msg, body=b'', control=0):
        """Encrypted; long messages in several frames, each its own TLS record, as the phones do."""
        m = struct.pack('>H', msg) + body
        parts = [m[i:i + 16000] for i in range(0, len(m), 16000)]
        with self.tx:
            for i, p in enumerate(parts):
                pos = (FIRST if i == 0 else 0) | (LAST if i == len(parts) - 1 else 0)
                self.tls.write(p)
                self.raw(ch, pos | control | ENC, self.out.read(), len(m) if pos == FIRST else None)

    def recv(self):
        ch, fl, b = self.frame()
        if fl & ENC:
            with self.tx:
                self.inc.write(b)
                b = b''
                while True:
                    try:
                        b += self.tls.read(65536)
                    except ssl.SSLWantReadError:
                        break
        return ch, struct.unpack('>H', b[:2])[0], b[2:]

    # ---- session ----
    def session(self):
        self.s = self.listener.accept()[0]
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        ch, msg, b = self.recv()
        assert (ch, msg) == (0, 1), f'expected VERSION_REQUEST, got {ch} {msg}'
        say('version requested:', struct.unpack('>HH', b))
        self.raw(0, FIRST | LAST, struct.pack('>HHHH', 2, 1, 1, 0))

        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(EMU / 'phone.crt', EMU / 'phone.key')
        ctx.load_verify_locations(EMU / 'hu.crt')       # the head unit must prove it has the key
        ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
        ctx.verify_mode = ssl.CERT_REQUIRED
        self.inc, self.out = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.tls = ctx.wrap_bio(self.inc, self.out, server_side=True)
        done = False
        while not done:
            ch, msg, b = self.recv()
            assert msg == 3, f'expected SSL_HANDSHAKE, got {msg}'
            self.inc.write(b)
            try:
                self.tls.do_handshake()
                done = True
            except ssl.SSLWantReadError:
                pass
            if self.out.pending:
                self.raw(0, FIRST | LAST, struct.pack('>H', 3) + self.out.read())
        say('TLS:', self.tls.cipher()[0], '- client certificate verified')
        assert self.recv()[1] == 4, 'expected AUTH_COMPLETE'
        self.send(0, 5, pb(f4=b'emulator'))
        try:
            while not self.closed:
                self.handle(*self.recv())
        except (EOFError, ConnectionError):
            if not self.opt.unplug:
                raise

    def handle(self, ch, msg, b):
        if ch == 0 and msg == 6:
            sd = parse(b)
            chans = {parse(c)[1][0]: parse(c) for c in sd[1]}
            say(f'head unit "{sd[2][0].decode()}" / {sd[8][0].decode()}, channels {sorted(chans)}')
            cfg = parse(parse(chans[3][3][0])[4][0])
            self.size = {1: '800x480', 2: '1280x720'}[cfg[1][0]]
            for c in sorted(chans):
                self.send(c, 7, pb(f1=0, f2=c), CONTROL)
        elif msg == 8 and ch:
            assert parse(b)[1] == [0], f'channel {ch} refused'
            if ch == 2:
                self.send(2, 0x8001, pb(f1=13, f2=0))
            elif ch == 1:
                self.send(1, 0x8002, pb(f1=23))
            elif ch in (3, 5):
                self.send(ch, 0x8000, pb(f1=3 if ch == 3 else 1))
        elif msg == 0x8003 and ch in (3, 5):
            self.send(ch, 0x8001, pb(f1=ch, f2=0))
            threading.Thread(target=self.stream if ch == 3 else self.speech, daemon=True).start()
        elif msg == 0x8004:
            with self.sync:
                if ch == 3:
                    self.acks += 1
                else:
                    self.audio_acks += 1
                self.sync.notify_all()
        elif ch == 1 and msg == 0x8001:
            ev = parse(b)
            k = parse(parse(ev[4 if 4 in ev else 6][0])[1][0])
            self.keys.append((k[1][0], signed(k.get(2, [0])[0])))
            say('input', self.keys[-1])
        elif ch == 2 and msg == 0x8003 and 1 in parse(b):
            loc = parse(parse(b)[1][0])
            self.location = signed(loc[2][0]) / 1e7, signed(loc[3][0]) / 1e7
            say('position', self.location)
        elif ch == 0 and msg == 0x0f:
            say('shutdown requested by the head unit')
            self.send(0, 0x10)
            self.closed = True

    def stream(self):
        path = Path('/tmp/sent.h264')
        self.pics = video(self.size, self.opt.seconds, path)
        say(f'video {self.size}: {len(self.pics)} pictures, largest {max(map(len, self.pics))} bytes')
        try:
            for i, p in enumerate(self.pics):
                self.send(3, 0, struct.pack('>Q', i * 40000) + p)
                self.sent += 1
                with self.sync:
                    if not self.sync.wait_for(lambda: self.acks > i, 10):
                        raise TimeoutError(f'no ACK for picture {i}')
                if self.opt.unplug and i == len(self.pics) // 2:
                    say('cable pulled')
                    self.closed = True
                    self.s.shutdown(socket.SHUT_RDWR)
                    return
        except Exception as e:
            self.error = self.error or e

    def speech(self):
        try:
            for i in range(20):
                self.send(5, 0, struct.pack('>Q', i * 64000) + b'\0\1' * 1024)
                time.sleep(0.064)
        except OSError:
            pass


def frames(path):
    out = sh('ffmpeg', '-v', 'error', '-i', path, '-f', 'framemd5', '-').decode()
    return [line.split(',')[-1].strip() for line in out.splitlines() if not line.startswith('#')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('zip', nargs='?', help='default: the one in builds/')
    ap.add_argument('--sd', action='store_true', help='800x480, as on a CIC without the 720p DSP patch')
    ap.add_argument('--unplug', action='store_true', help='pull the cable in the middle')
    ap.add_argument('--seconds', type=int, default=6, help='length of the video')
    opt = ap.parse_args()
    if not opt.zip:
        found = [z for z in glob.glob('builds/AAPlugin-*.zip') if 'Uninstaller' not in z]
        if not found:
            raise SystemExit('no zip in builds/: run ./build.sh first')
        opt.zip = max(found, key=os.path.getmtime)
    res = Path('builds/emu')
    res.mkdir(parents=True, exist_ok=True)
    AAP.mkdir(parents=True, exist_ok=True)
    print('Testing', opt.zip, flush=True)
    with zipfile.ZipFile(opt.zip) as z:
        (AAP / 'libcicaa.so').write_bytes(z.read('AAP/libcicaa.so'))
    for a in ('hu.crt', 'hu.key'):          # a throw-away pair: the real one is not needed here
        shutil.copy(EMU / a, AAP / a)
    (AAP / 'logs.on').touch()
    if not opt.sd:
        (AAP / 'hd.on').touch()

    phone = Phone(opt)
    threading.Thread(target=phone.run, daemon=True).start()
    video_out = res / 'video.h264'
    log = AAP / 'logs/cicaa.log'
    try:
        rc = subprocess.run(['qemu-sh4', '-L', '/usr/sh4-linux-gnu', EMU / 'hu', AAP / 'libcicaa.so', video_out, str(opt.seconds * 25)],
                            env={**os.environ, 'EMU_PHONE': str(phone.port)}, timeout=60 + 3 * opt.seconds).returncode
    except subprocess.TimeoutExpired:
        rc = 'timeout'
    if log.exists():
        shutil.copy(log, res / 'cicaa.log')

    checks = [('the head unit ran to the end', rc == 0, rc), ('no error on the phone', phone.error is None, repr(phone.error)),
              ('knob, press and release arrived', phone.keys == [(65536, -1), (23, 1), (23, 0)], phone.keys),
              ('position arrived', phone.location is not None, None), ('speech acknowledged', phone.audio_acks > 0, 0)]
    if rc == 0 and phone.sent:
        got, sent = frames(video_out), frames('/tmp/sent.h264')
        checks.append((f'video identical, {len(got)} pictures', got == sent[:phone.sent] and len(got) > 0, f'{len(got)} of {phone.sent}'))
        sh('ffmpeg', '-v', 'error', '-y', '-i', video_out, '-c', 'copy', res / 'video.mp4')
        # the part of the stream that has AA's own screen; the rest is margin, not shown in the car
        crop = 'crop=720:360:0:0,scale=960:480' if opt.sd else 'crop=1280:480:0:0'
        sh('ffmpeg', '-v', 'error', '-y', '-i', video_out, '-vf', crop, '-frames:v', '1', res / 'screen.png')
    else:
        checks.append(('video', False, 'none'))
    print()
    for name, ok, detail in checks:
        print('ok    ' if ok else 'FAILED', name, '' if ok else f'({detail})')
    print('Output in builds/emu/: video.mp4, screen.png, cicaa.log')
    sys.exit(not all(ok for _, ok, _ in checks))


if __name__ == '__main__':
    main()
