#!/bin/sh
# Installs the udev rules SwitchPad needs, then applies them to what is
# plugged in right now (no reboot, no replug). Run with sudo.
set -e
here=$(dirname "$(readlink -f "$0")")
install -m 644 "$here/70-switch2-controllers.rules" /etc/udev/rules.d/70-switch2-controllers.rules
udevadm control --reload-rules
udevadm trigger --subsystem-match=usb --subsystem-match=hidraw --subsystem-match=misc
echo "udev rules installed: unplug and replug the controller if it was already in."
