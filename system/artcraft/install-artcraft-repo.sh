#!/bin/sh
# Adds ArtCraft's official pacman repository (https://getartcraft.com/linux)
# and installs the ArtCraft Launcher, which installs the Craft Apps.
# Updates then come with `pacman -Syu`. Run with sudo.
#
# The key is checked against the fingerprint the site publishes before it is
# trusted: a key served from the same host as the repository proves nothing
# on its own.
set -e
FPR=2B76741B414AAD6CD33E631213A005C0B9D7C3ED
key=$(mktemp)
trap 'rm -f "$key"' EXIT

curl -fsSL https://getartcraft.com/keys/artcraft.asc -o "$key"
got=$(gpg --show-keys --with-colons "$key" | awk -F: '/^fpr:/{print $10; exit}')
if [ "$got" != "$FPR" ]; then
	echo "Signing key fingerprint is $got, expected $FPR: stopping." >&2
	exit 1
fi
pacman-key --add "$key"
pacman-key --lsign-key "$FPR"

curl -fsSL https://getartcraft.com/arch/artcraft.conf -o /etc/pacman.d/artcraft.conf
grep -Fxq 'Include = /etc/pacman.d/artcraft.conf' /etc/pacman.conf ||
	echo 'Include = /etc/pacman.d/artcraft.conf' >> /etc/pacman.conf

pacman -Syu --needed ai.storyteller.artcraft-launcher
