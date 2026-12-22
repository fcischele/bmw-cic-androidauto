"""Run the uninstaller in an isolated tree: other mount point, no rmdir, failed log copy."""
from pathlib import Path
import subprocess
import tempfile

src = (Path(__file__).resolve().parents[1] / "installer/uninstall_scr.plain.sh").read_text()
shell = Path("C:/Program Files/Git/bin/bash.exe")
bash = str(shell) if shell.exists() else "bash"
subprocess.run([bash, "-n"], input=src, text=True, check=True)
src = src[src.index("export PATH\n") + len("export PATH\n"):]
for path in ("mnt", "fs", "tmp", "dev"):
    src = src.replace("/"+path+"/", "./"+path+"/")
src = src.replace("/bin/sync", "sync").replace("./dev/null", "/dev/null")
mock = r"""
sleep() { :; }
sync() { :; }
mount() { :; }
type() { [ "$1" != rmdir ]; }
rmdir() { echo "rmdir: not found"; return 127; }
cp() {
 case "$FAIL:$2" in
 copy:*/AALOGS/b.log) return 1;;
 short:*/AALOGS/b.log) echo cut > "$2"; return 0;;
 esac
 command cp "$@"
}
"""
helper = """#!/bin/sh
case "$1" in
 verify) cmp -s "$2" "$3";;
 sysreboot) echo reboot >> reboots;;
esac
"""
def tree(base, usb):
    files = {usb+"/AAPUNINST/dspload": helper, "mnt/hbdebug/aap/dspload": helper,
             "mnt/hbdebug/aap/libcicaa.so": "lib", "mnt/hbdebug/aap/.install-prev/x": "old",
             "mnt/hbdebug/aap/logs/a.log": "first", "mnt/hbdebug/aap/logs/b.log": "second",
             "mnt/EFS_RO/Hmi/data/ro/Plugins/AAP/AAPlugin.so": "plugin",
             "mnt/hbuser/f30/ro/Plugins/AAP/AAPlugin.xml": "xml", "mnt/hbdebug/other": "keep",
             "tmp/keep": "keep"}
    for name, text in files.items():
        (base/name).parent.mkdir(parents=True, exist_ok=True)
        (base/name).write_text(text)
def run(base, usb, fail=""):
    r = subprocess.run([bash], input=mock+"FAIL="+fail+"\n"+src, text=True, cwd=base, capture_output=True, timeout=30)
    report = base/usb/"AAUNINSTALL.TXT"
    assert r.returncode == 0 and report.exists(), (r.returncode, r.stdout, r.stderr)
    return report.read_text()

for usb in ("fs/usb0", "fs/usb1", "mnt/umass0"):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        tree(base, usb)
        log = run(base, usb)
        assert "PLUGIN_REMOVED" in log and "HDD_REMOVED" in log, log
        assert not (base/"mnt/EFS_RO/Hmi/data/ro/Plugins/AAP").exists()
        assert not (base/"mnt/hbdebug/aap").exists() and not (base/"mnt/hbuser/f30/ro/Plugins/AAP").exists()
        assert (base/"mnt/hbdebug/other").exists()
        assert (base/usb/"AALOGS/b.log").read_text() == "second"
        assert (base/"reboots").read_text() == "reboot\n"
        assert "NOTHING_TO_REMOVE" in run(base, usb)
        assert (base/"reboots").read_text() == "reboot\n"
for fail in ("copy", "short"):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        hdd = base/"mnt/hbdebug/aap"
        tree(base, "fs/usb0")
        log = run(base, "fs/usb0", fail)
        assert "LOG_RETAINED b.log" in log and "HDD_REMOVED_LOGS_KEPT" in log, log
        assert [p.relative_to(hdd).as_posix() for p in sorted(hdd.rglob("*"))] == ["logs", "logs/b.log"]
        assert (hdd/"logs/b.log").read_text() == "second"
        assert "HDD_REMOVED" in run(base, "fs/usb0") and not hdd.exists()   # next try, stick fine
print("PASS uninstaller: mount points, no rmdir, logs kept until copied, repeat")
