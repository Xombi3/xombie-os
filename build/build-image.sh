#!/bin/bash
# Build a Xombie OS image for the HackberryPi Zero from plain Debian 13 + the Raspberry Pi archive.
#
#   sudo build/build-image.sh <version> [outdir]
#
# Runs on an arm64 Debian/Ubuntu machine (GitHub's ubuntu-24.04-arm runner) as root.
# Steps:
#   1. take the M5 launcher + App Store (applaunch) out of M5's official CardputerZero image
#      (it isn't published anywhere else; nothing of M5's is stored in this repository)
#   2. build the root file system with mmdebstrap from build/packages.txt
#   3. add the user, applaunch and the Xombie packages (from Xombie's signed apt repository)
#   4. write a two-partition SD card image (FAT boot + ext4 root) and compress it
set -euo pipefail

VERSION=${1:?version, e.g. 1.6}
OUT=${2:-$PWD/out}
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-/tmp/xombie-build}
M5_IMAGE_URL=${M5_IMAGE_URL:-https://cardputer-zero-repo.oss-cn-shenzhen.aliyuncs.com/cardputerzero-trixie-arm64-latest.img.xz}
RPI_KEY_URL=https://archive.raspberrypi.com/debian/raspberrypi.gpg.key
XOMBIE_REPO=https://xombi3.github.io/xombie-os/apt
IMG="$OUT/Xombie-OS-$VERSION-HackberryPi-Zero.img"
BOOT_MB=512

log() { echo; echo "=== $(date +%T) $*"; }
mkdir -p "$WORK" "$OUT"
cd "$WORK"

# ---------------------------------------------------------------- 1. M5 Store
log "1/4 extracting applaunch from M5's CardputerZero image"
if [ ! -f applaunch.deb ]; then
    # M5's server is far away and drops connections: resume until the whole file is here
    for try in 1 2 3 4 5 6 7 8 9 10; do
        curl -fL --retry 5 --retry-all-errors --retry-delay 5 -C - -o m5.img.xz "$M5_IMAGE_URL" && break
        echo "download interrupted (try $try), resuming..."; sleep 10
    done
    xz -t m5.img.xz
    xz -d -T0 m5.img.xz
    loop=$(losetup -fP --show m5.img)
    mkdir -p m5root
    mount -o ro "${loop}p2" m5root
    ( cd "$WORK" && dpkg-repack --root=m5root applaunch )
    mv applaunch_*.deb applaunch.deb
    dpkg-deb -f applaunch.deb Package Version
    umount m5root; losetup -d "$loop"; rm -f m5.img
fi

# ---------------------------------------------------------------- 2. root fs
log "2/4 building the root file system (Debian trixie + Raspberry Pi archive)"
# signing keys for Debian 13 and the Raspberry Pi archive (the build machine's own may be too old)
rm -rf keys && mkdir keys
curl -fsSL "$RPI_KEY_URL" | gpg --dearmor > raspberrypi.gpg
cp raspberrypi.gpg keys/raspberrypi.gpg
kr=$(curl -fsSL https://deb.debian.org/debian/pool/main/d/debian-archive-keyring/ | grep -o 'debian-archive-keyring_[0-9.]*_all.deb' | sort -V | tail -1)
curl -fsSL -o dak.deb "https://deb.debian.org/debian/pool/main/d/debian-archive-keyring/$kr"
rm -rf dak && dpkg-deb -x dak.deb dak
find dak -name '*.gpg' -o -name '*.pgp' | grep -v removed | while read -r k; do cp "$k" "keys/$(basename "$k" | sed 's/\.pgp$/.gpg/')"; done
ls keys
curl -fsSL "$XOMBIE_REPO/xombie-archive-key.asc" | gpg --dearmor > xombie.gpg
PKGS=$(grep -v '^\s*#' "$HERE/packages.txt" | tr -s ' \n' ',' | sed 's/^,//; s/,$//')
rm -rf rootfs && mkdir rootfs
env -u SUDO_USER -u SUDO_UID -u SUDO_GID mmdebstrap --skip=cleanup/apt/lists --architectures=arm64 --variant=minbase --keyring="$WORK/keys" \
  --components="main contrib non-free non-free-firmware" \
  --include="$PKGS" \
  --aptopt='APT::Install-Recommends "false"' \
  --setup-hook='mkdir -p "$1/usr/share/keyrings" "$1/boot/firmware"' \
  --customize-hook="cp $WORK/applaunch.deb \"\$1/tmp/applaunch.deb\"" \
  --customize-hook='for g in gpio i2c spi; do chroot "$1" groupadd -f -r $g; done' \
  --customize-hook='chroot "$1" sh -c "useradd -m -s /bin/bash -G sudo,adm,audio,video,input,render,netdev,plugdev,bluetooth,gpio,i2c,spi,dialout xombie 2>/dev/null || useradd -m -s /bin/bash -G sudo,adm,audio,video,input,render,netdev,plugdev xombie; echo xombie:xombie | chpasswd"' \
  --customize-hook='chroot "$1" sh -c "DEBIAN_FRONTEND=noninteractive apt-get install -y /tmp/applaunch.deb && rm /tmp/applaunch.deb"' \
  --customize-hook="mkdir -p \"\$1/etc/apt/sources.list.d\" && cp $WORK/xombie.gpg \"\$1/usr/share/keyrings/xombie-archive-keyring.gpg\"" \
  --customize-hook='printf "Types: deb\nURIs: '"$XOMBIE_REPO"'\nSuites: stable\nComponents: main\nArchitectures: arm64\nSigned-By: /usr/share/keyrings/xombie-archive-keyring.gpg\n" > "$1/etc/apt/sources.list.d/xombie.sources"' \
  --customize-hook='chroot "$1" sh -c "apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -y -q xombie"' \
  --customize-hook="cp $HERE/boot/config.txt \"\$1/boot/firmware/config.txt\"" \
  --customize-hook='echo xombie > "$1/etc/hostname"; printf "127.0.0.1\tlocalhost\n::1\t\tlocalhost ip6-localhost ip6-loopback\n127.0.1.1\txombie\n" > "$1/etc/hosts"' \
  --customize-hook='ln -sf /usr/share/zoneinfo/America/Chicago "$1/etc/localtime"; echo America/Chicago > "$1/etc/timezone"' \
  --customize-hook='sed -i "s/^# *en_US.UTF-8/en_US.UTF-8/" "$1/etc/locale.gen"; chroot "$1" locale-gen >/dev/null; echo LANG=en_US.UTF-8 > "$1/etc/default/locale"' \
  --customize-hook='chroot "$1" systemctl disable ssh >/dev/null 2>&1 || true; chroot "$1" systemctl enable rpi-resize.service >/dev/null 2>&1 || true' \
  --customize-hook='rm -f "$1"/etc/ssh/ssh_host_*; chroot "$1" systemctl enable regenerate_ssh_host_keys.service >/dev/null 2>&1 || true' \
  --customize-hook=': > "$1/etc/machine-id"; rm -f "$1/var/lib/dbus/machine-id"' \
  --customize-hook='for f in $(grep -rlw runner "$1/etc" 2>/dev/null); do echo "build user named in $f"; case "$f" in *getty*|*autologin*) rm -f "$f"; echo "  removed";; esac; done' \
  --customize-hook="install -D -m755 $HERE/files/xombie-grow-root \"\$1/usr/local/sbin/xombie-grow-root\"; install -m644 $HERE/files/xombie-grow-root.service \"\$1/etc/systemd/system/\"" \
  --customize-hook='chroot "$1" systemctl enable xombie-grow-root.service' \
  --customize-hook='chroot "$1" chown -R xombie:xombie /home/xombie' \
  --customize-hook='printf "[Unit]\nDescription=Refresh package lists (Store installs need them)\nWants=network-online.target\nAfter=network-online.target\n[Service]\nType=oneshot\nNice=19\nIOSchedulingClass=idle\nExecStart=/usr/bin/apt-get update -q\n" > "$1/etc/systemd/system/xombie-apt-refresh.service"; printf "[Unit]\nDescription=Refresh package lists daily\n[Timer]\nOnBootSec=4min\nOnUnitActiveSec=1d\nRandomizedDelaySec=10min\nPersistent=true\n[Install]\nWantedBy=timers.target\n" > "$1/etc/systemd/system/xombie-apt-refresh.timer"; chroot "$1" systemctl enable xombie-apt-refresh.timer' \
  --customize-hook='chroot "$1" apt-get clean' \
  trixie rootfs \
  "deb http://deb.debian.org/debian trixie main contrib non-free non-free-firmware" \
  "deb http://deb.debian.org/debian trixie-updates main contrib non-free non-free-firmware" \
  "deb http://deb.debian.org/debian-security trixie-security main contrib non-free non-free-firmware" \
  "deb http://archive.raspberrypi.com/debian trixie main"

# check the pieces that make it boot and make it Xombie
for f in boot/firmware/kernel8.img boot/firmware/config.txt boot/firmware/bcm2710-rpi-zero-2-w.dtb \
         boot/firmware/overlays/vc4-kms-dpi-hyperpixel4sq.dtbo usr/bin/xombie-hub usr/share/APPLaunch/bin/M5CardputerZero-AppStore; do
    [ -e "rootfs/$f" ] || { echo "MISSING in image: $f"; exit 1; }
done
chroot rootfs dpkg-query -W xombie xombie-base xombie-hub applaunch
echo "--- Store package helper commands:"; strings rootfs/usr/share/APPLaunch/bin/M5CardputerZero-AppStore | grep -E "apt-get|apt |dpkg |--package-|sudo" | sort -u 2>/dev/null | head -60 || true
echo "--- apt lists kept: $(ls rootfs/var/lib/apt/lists | wc -l) files"
echo "--- build user named in:"; grep -rlw --exclude-dir=doc --exclude-dir=man --exclude-dir=locale runner rootfs/etc rootfs/usr/lib/systemd rootfs/var/lib rootfs/usr/lib/raspberrypi-sys-mods 2>/dev/null | grep -v "/var/lib/apt/lists" | head -20 || true

# ---------------------------------------------------------------- 3. image
log "3/4 writing the SD card image"
used_mb=$(du -sm --exclude=./boot/firmware rootfs | cut -f1)
root_mb=$(( used_mb * 13 / 10 + 400 ))                 # 30% + 400 MB headroom; grows to the card on first boot
total_mb=$(( 4 + BOOT_MB + root_mb ))
rm -f "$IMG"; truncate -s "${total_mb}M" "$IMG"
parted -s "$IMG" mklabel msdos \
  mkpart primary fat32 4MiB $((4 + BOOT_MB))MiB \
  mkpart primary ext4 $((4 + BOOT_MB))MiB 100%
diskid=$(printf '%08x' $((RANDOM * 65536 + RANDOM)))
sfdisk --disk-id "$IMG" "0x$diskid" >/dev/null
loop=$(losetup -fP --show "$IMG")
mkfs.vfat -F 32 -n bootfs "${loop}p1" >/dev/null
mkfs.ext4 -q -L rootfs "${loop}p2"
mkdir -p mnt && mount "${loop}p2" mnt && mkdir -p mnt/boot/firmware && mount "${loop}p1" mnt/boot/firmware
cp -a rootfs/. mnt/
sed "s/@ROOTPARTUUID@/$diskid-02/" "$HERE/boot/cmdline.txt" > mnt/boot/firmware/cmdline.txt
printf "proc /proc proc defaults 0 0\nPARTUUID=%s-01 /boot/firmware vfat defaults 0 2\nPARTUUID=%s-02 / ext4 defaults,noatime 0 1\n" \
    "$diskid" "$diskid" > mnt/etc/fstab
echo "$VERSION" > mnt/etc/xombie-release.image
sync; umount mnt/boot/firmware mnt; losetup -d "$loop"

# ---------------------------------------------------------------- 4. compress
log "4/4 compressing"
xz -T0 -6 -f "$IMG"
( cd "$OUT" && sha256sum "$(basename "$IMG").xz" > "SHA256SUMS-image-$VERSION.txt" )
ls -l "$OUT"
log "done: $IMG.xz"
