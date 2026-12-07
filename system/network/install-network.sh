#!/bin/sh
# Installs the NetworkManager drop-ins of this folder, then applies them to the
# Wi-Fi that is up right now, without reconnecting. Run with sudo.
set -e
here=$(dirname "$(readlink -f "$0")")
install -m 644 "$here/20-wifi-powersave.conf" /etc/NetworkManager/conf.d/20-wifi-powersave.conf
nmcli general reload conf
# NetworkManager applies power saving when a connection starts: switch it off
# on the live interfaces too, so there is no need to drop the link.
for dev in $(nmcli -t -f DEVICE,TYPE device | awk -F: '$2=="wifi"{print $1}'); do
	iw dev "$dev" set power_save off && echo "$dev: $(iw dev "$dev" get power_save)"
done
