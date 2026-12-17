#!/bin/sh
# Add freshly built .debs to the Xombie apt repository and re-sign it.
#   packaging/make-repo.sh <dist-dir-with-debs> <repo-dir>      (repo-dir = the "apt" folder on gh-pages)
# Needs the Xombie signing key in $GNUPGHOME (backup: E:\Xombie OS\signing\ on the maintainer's PC).
set -e
DIST=$1; REPO=$2
[ -d "$DIST" ] && [ -n "$REPO" ] || { echo "usage: $0 <dist> <repo>"; exit 2; }
KEY=$(gpg --list-secret-keys --with-colons 2>/dev/null | awk -F: '/^fpr/{print $10; exit}')
[ -n "$KEY" ] || { echo "no signing key in GNUPGHOME"; exit 1; }

mkdir -p "$REPO/pool/main/x" "$REPO/dists/stable/main/binary-arm64"
for d in "$DIST"/*.deb; do [ -e "$REPO/pool/main/x/$(basename "$d")" ] || cp "$d" "$REPO/pool/main/x/"; done
cd "$REPO"
rm -f dists/stable/Release dists/stable/InRelease dists/stable/Release.gpg
apt-ftparchive --arch arm64 packages pool > dists/stable/main/binary-arm64/Packages
gzip -9 -k -f dists/stable/main/binary-arm64/Packages
apt-ftparchive \
  -o APT::FTPArchive::Release::Origin="Xombie OS" \
  -o APT::FTPArchive::Release::Label="Xombie OS" \
  -o APT::FTPArchive::Release::Suite=stable \
  -o APT::FTPArchive::Release::Codename=graveyard \
  -o APT::FTPArchive::Release::Architectures="arm64" \
  -o APT::FTPArchive::Release::Components=main \
  -o APT::FTPArchive::Release::Description="Xombie OS packages for the HackberryPi Zero" \
  release dists/stable > /tmp/xombie-Release.$$
mv /tmp/xombie-Release.$$ dists/stable/Release
gpg --batch --yes --default-key "$KEY" --clearsign -o dists/stable/InRelease dists/stable/Release
gpg --batch --yes --default-key "$KEY" -abs -o dists/stable/Release.gpg dists/stable/Release
gpg --armor --export "$KEY" > xombie-archive-key.asc
echo "repo signed with $KEY: $(ls pool/main/x | wc -l) packages"
