#!/usr/bin/env bash
# Copy the contents of builds/usb to the root of a connected FAT32 USB stick.
# Usage: ./scripts/copy_to_usb.sh
set -euo pipefail
cd "$(dirname "$0")/.."

SRC="$PWD/builds/usb"
if [ ! -f "$SRC/copie_scr.sh" ] || [ ! -f "$SRC/AAP/AAPlugin.so" ] || [ ! -d "$SRC/AAP/cpldsp" ]; then
    echo "Payload not found in $SRC. Run ./build.sh first" >&2
    exit 1
fi

if ! command -v lsblk >/dev/null 2>&1; then
    echo "lsblk not found (util-linux package)" >&2
    exit 1
fi

# List partitions with a filesystem on USB or removable disks.
mapfile -t entries < <(
    lsblk -J -o NAME,PATH,TYPE,RM,TRAN,FSTYPE,SIZE,MOUNTPOINT,LABEL,MODEL 2>/dev/null |
    python3 -c '
import json, sys
data = json.load(sys.stdin)
def clean(v):
    return str(v or "").replace("|", " ").replace("\n", " ").strip()
def emit(dev, model):
    print("|".join([clean(dev.get("path")), clean(dev.get("size")), clean(dev.get("fstype")),
                    clean(dev.get("mountpoint")), clean(dev.get("label")), clean(model)]))
for disk in data.get("blockdevices", []):
    if disk.get("type") != "disk":
        continue
    usb = (disk.get("tran") or "").lower() == "usb" or bool(disk.get("rm"))
    if not usb:
        continue
    model = clean(disk.get("model"))
    if disk.get("fstype"):
        emit(disk, model)
    for part in disk.get("children") or []:
        if part.get("type") != "part":
            continue
        if part.get("fstype") or part.get("mountpoint"):
            emit(part, model)
'
)

if [ "${#entries[@]}" -eq 0 ]; then
    echo "No USB device with a filesystem found. Connect a FAT32 USB stick and try again." >&2
    exit 1
fi

echo "Connected USB devices:"
for i in "${!entries[@]}"; do
    IFS='|' read -r dev size fstype mnt label model <<< "${entries[$i]}"
    if [ -n "$mnt" ]; then state="mounted on $mnt"; else state="not mounted"; fi
    extra=""
    [ -n "$label" ] && extra=" label=$label"
    [ -n "$model" ] && extra="$extra model=$model"
    printf '  [%d] %s  %s  %s  %s%s\n' \
        "$((i + 1))" "$dev" "$size" "${fstype:-?}" "$state" "$extra"
done

while true; do
    printf 'Select the USB device [1-%d]: ' "${#entries[@]}"
    read -r choice || exit 1
    if [[ "$choice" =~ ^[0-9]+$ ]] && (( choice >= 1 && choice <= ${#entries[@]} )); then
        break
    fi
    echo "Invalid choice."
done

IFS='|' read -r DEV SIZE FSTYPE MNT LABEL MODEL <<< "${entries[$((choice - 1))]}"

if [ -n "$FSTYPE" ] && [ "$FSTYPE" != "vfat" ]; then
    echo "Warning: $DEV is $FSTYPE, not FAT32 (vfat)." >&2
    printf 'Continue anyway? [y/N] '
    read -r ans || true
    case "${ans,,}" in
        y|yes) ;;
        *) echo "Cancelled."; exit 1 ;;
    esac
fi

if [ -z "$MNT" ]; then
    if ! command -v udisksctl >/dev/null 2>&1; then
        echo "$DEV is not mounted. Mount it from the file manager or with:" >&2
        echo "  sudo mount -t vfat $DEV /mnt/usb" >&2
        exit 1
    fi
    echo "Mounting $DEV..."
    if ! udisksctl mount -b "$DEV"; then
        echo "Mounting $DEV failed." >&2
        exit 1
    fi
    MNT=$(lsblk -no MOUNTPOINT "$DEV" | head -n1 | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
    if [ -z "$MNT" ]; then
        echo "Mount point for $DEV not found." >&2
        exit 1
    fi
fi

if [ ! -d "$MNT" ] || [ ! -w "$MNT" ]; then
    echo "Destination $MNT is not a writable directory." >&2
    exit 1
fi

echo
echo "Source:      $SRC"
echo "Destination: $DEV mounted on $MNT"
echo "The AAP folder on the USB stick will be replaced; other files in the root are kept."
printf 'Copy? [y/N] '
read -r ans || true
case "${ans,,}" in
    y|yes) ;;
    *) echo "Cancelled."; exit 0 ;;
esac

rm -rf "$MNT/AAP"
cp -R "$SRC"/. "$MNT"/

# Verify that every copied file is identical to the original.
fail=0
while IFS= read -r -d '' rel; do
    if ! cmp -s "$SRC/$rel" "$MNT/$rel"; then
        echo "Verification failed: $rel" >&2
        fail=1
    fi
done < <(find "$SRC" -type f -printf '%P\0')

if [ "$fail" != 0 ]; then
    echo "Copy not verified: do not remove the USB stick, try again." >&2
    exit 1
fi

sync
echo "Copy completed and verified in $MNT."

printf 'Unmount the USB stick to remove it safely? [Y/n] '
read -r ans || true
case "${ans,,}" in
    n|no)
        echo "USB stick left mounted: unmount it before unplugging."
        ;;
    *)
        if command -v udisksctl >/dev/null 2>&1 && udisksctl unmount -b "$DEV"; then
            :
        elif umount "$MNT"; then
            :
        else
            echo "Automatic unmount failed: unmount $MNT before unplugging the USB stick." >&2
            exit 1
        fi
        echo "USB stick unmounted: you can unplug it."
        ;;
esac
