#!/usr/bin/env python3
"""SwitchPad -- a Switch 2 Pro Controller for emulators that do not know it.

The Switch 2 Pro Controller, on USB, sends nothing until it is sent an init
sequence. SDL 3.4 knows that sequence (its HIDAPI "Switch2" driver); Eden
0.2.x does not, because it ships its own, older SDL2 inside the AppImage.
Linux alone sees the controller (hid-generic) but gets no input from it.

So this bridge sits in between:

  * it opens the controller with the system's SDL 3 (through ctypes, no
    binding to install), which initialises it and reads it as a gamepad;
  * it creates a virtual "Microsoft X-Box 360 pad" through uinput, with the
    exact codes the xpad driver uses, so SDL2 -- in Eden or anything else --
    recognises it and maps it on its own;
  * it copies every button and stick change across, as it happens.

The virtual pad exists only while the controller is plugged in, so games see
it come and go like a real one. Nothing else is touched.

Needs the udev rules in system/controllers (access to the controller's
hidraw and USB nodes, and to /dev/uinput). Motion and rumble are not carried:
an Xbox 360 pad has neither.
"""

import ctypes
import fcntl
import os
import signal
import struct
import sys
import time

# -- SDL 3 through ctypes -----------------------------------------------------

SDL_INIT_GAMEPAD = 0x00002000
EV_AXIS, EV_ADDED, EV_REMOVED = 0x650, 0x653, 0x654   # SDL_EVENT_GAMEPAD_AXIS_MOTION / _ADDED / _REMOVED
NINTENDO = 0x057E
SWITCH2 = {0x2069: "Switch 2 Pro Controller", 0x2073: "Switch 2 GameCube controller"}

# SDL_GamepadButton, positional: SOUTH is the bottom face button whatever its label.
B_SOUTH, B_EAST, B_WEST, B_NORTH = 0, 1, 2, 3
B_BACK, B_GUIDE, B_START, B_LSTICK, B_RSTICK = 4, 5, 6, 7, 8
B_LSHOULDER, B_RSHOULDER = 9, 10
B_UP, B_DOWN, B_LEFT, B_RIGHT = 11, 12, 13, 14
B_MISC1, B_RPADDLE1, B_LPADDLE1 = 15, 16, 17     # capture, GR, GL
B_MISC2 = 21                                     # the Switch 2's C button
A_LX, A_LY, A_RX, A_RY, A_LT, A_RT = range(6)


def load_sdl():
    sdl = ctypes.CDLL("libSDL3.so.0")
    sig = {
        "SDL_Init": (ctypes.c_bool, [ctypes.c_uint32]),
        "SDL_SetHint": (ctypes.c_bool, [ctypes.c_char_p, ctypes.c_char_p]),
        "SDL_GetError": (ctypes.c_char_p, []),
        "SDL_GetGamepadVendorForID": (ctypes.c_uint16, [ctypes.c_uint32]),
        "SDL_GetGamepadProductForID": (ctypes.c_uint16, [ctypes.c_uint32]),
        "SDL_GetGamepadNameForID": (ctypes.c_char_p, [ctypes.c_uint32]),
        "SDL_OpenGamepad": (ctypes.c_void_p, [ctypes.c_uint32]),
        "SDL_CloseGamepad": (None, [ctypes.c_void_p]),
        "SDL_GetGamepadButton": (ctypes.c_bool, [ctypes.c_void_p, ctypes.c_int]),
        "SDL_GetGamepadAxis": (ctypes.c_int16, [ctypes.c_void_p, ctypes.c_int]),
        "SDL_WaitEventTimeout": (ctypes.c_bool, [ctypes.c_void_p, ctypes.c_int32]),
        "SDL_PollEvent": (ctypes.c_bool, [ctypes.c_void_p]),
        "SDL_Quit": (None, []),
    }
    for name, (res, args) in sig.items():
        fn = getattr(sdl, name)
        fn.restype, fn.argtypes = res, args
    return sdl


# -- uinput, by hand: the stdlib is enough ----------------------------------

EV_SYN, EV_KEY, EV_ABS = 0x00, 0x01, 0x03
SYN_REPORT = 0
ABS_X, ABS_Y, ABS_Z, ABS_RX, ABS_RY, ABS_RZ = 0x00, 0x01, 0x02, 0x03, 0x04, 0x05
ABS_HAT0X, ABS_HAT0Y = 0x10, 0x11
BTN_A, BTN_B, BTN_X, BTN_Y = 0x130, 0x131, 0x133, 0x134
BTN_TL, BTN_TR, BTN_SELECT, BTN_START, BTN_MODE = 0x136, 0x137, 0x13A, 0x13B, 0x13C
BTN_THUMBL, BTN_THUMBR = 0x13D, 0x13E
BTN_TRIGGER_HAPPY1 = 0x2C0

UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_ABSBIT = 0x40045564, 0x40045565, 0x40045567
UI_DEV_SETUP, UI_ABS_SETUP = 0x405C5503, 0x401C5504
UI_DEV_CREATE, UI_DEV_DESTROY = 0x5501, 0x5502

# What the xpad driver reports for a real Xbox 360 pad. SDL2 knows this pad by
# its bus/vendor/product/version and maps it without being told anything.
XBOX_ID = (0x03, 0x045E, 0x028E, 0x0110)
XBOX_NAME = b"Microsoft X-Box 360 pad"

BUTTONS = {   # SDL button -> evdev key
    B_SOUTH: BTN_A, B_EAST: BTN_B, B_WEST: BTN_X, B_NORTH: BTN_Y,
    B_LSHOULDER: BTN_TL, B_RSHOULDER: BTN_TR, B_BACK: BTN_SELECT, B_START: BTN_START,
    B_GUIDE: BTN_MODE, B_LSTICK: BTN_THUMBL, B_RSTICK: BTN_THUMBR,
    # beyond an Xbox pad: after its buttons, so SDL2's mapping is unaffected
    B_LPADDLE1: BTN_TRIGGER_HAPPY1, B_RPADDLE1: BTN_TRIGGER_HAPPY1 + 1,
    B_MISC1: BTN_TRIGGER_HAPPY1 + 2, B_MISC2: BTN_TRIGGER_HAPPY1 + 3,
}
STICKS = {A_LX: ABS_X, A_LY: ABS_Y, A_RX: ABS_RX, A_RY: ABS_RY}

# A stick at rest wanders by up to ~1200 / 32767: relayed as is, that is some
# 500 events a second for nothing. Under 3 % it reads as centred (emulators
# add their own deadzone, ~15 %, on top), and above it steps of 64 still give
# 512 positions per direction.
DEADZONE, STEP = 1000, 64


def settle(value):
    return 0 if abs(value) < DEADZONE else int(value / STEP) * STEP
TRIGGERS = {A_LT: ABS_Z, A_RT: ABS_RZ}


class VirtualPad:
    def __init__(self):
        self.fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        for ev in (EV_KEY, EV_ABS):
            fcntl.ioctl(self.fd, UI_SET_EVBIT, ev)
        for key in sorted(set(BUTTONS.values())):
            fcntl.ioctl(self.fd, UI_SET_KEYBIT, key)
        ranges = {**{a: (-32768, 32767, 16, 128) for a in STICKS.values()},
                  **{a: (0, 255, 0, 0) for a in TRIGGERS.values()},
                  ABS_HAT0X: (-1, 1, 0, 0), ABS_HAT0Y: (-1, 1, 0, 0)}
        for code, (lo, hi, fuzz, flat) in ranges.items():
            fcntl.ioctl(self.fd, UI_SET_ABSBIT, code)
            # struct uinput_abs_setup: u16 code, (pad), input_absinfo{value,min,max,fuzz,flat,res}
            fcntl.ioctl(self.fd, UI_ABS_SETUP, struct.pack("HxxIiiiii", code, 0, lo, hi, fuzz, flat, 0))
        # struct uinput_setup: input_id{bustype,vendor,product,version}, name[80], ff_effects_max
        fcntl.ioctl(self.fd, UI_DEV_SETUP, struct.pack("HHHH80sI", *XBOX_ID, XBOX_NAME, 0))
        fcntl.ioctl(self.fd, UI_DEV_CREATE)
        self.state = {}

    def set(self, kind, code, value):
        if self.state.get((kind, code)) == value:
            return False
        self.state[(kind, code)] = value
        now = time.time()
        os.write(self.fd, struct.pack("qqHHi", int(now), int(now % 1 * 1e6), kind, code, value))
        return True

    def sync(self):
        now = time.time()
        os.write(self.fd, struct.pack("qqHHi", int(now), int(now % 1 * 1e6), EV_SYN, SYN_REPORT, 0))

    def close(self):
        try:
            fcntl.ioctl(self.fd, UI_DEV_DESTROY)
        finally:
            os.close(self.fd)


# -- the bridge ------------------------------------------------------------

class Bridge:
    def __init__(self):
        self.sdl = load_sdl()
        # The driver that sends the init sequence; and nothing else: this
        # process exists for Switch 2 controllers only.
        for hint, value in ((b"SDL_JOYSTICK_HIDAPI_SWITCH2", b"1"),
                            (b"SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", b"1")):
            self.sdl.SDL_SetHint(hint, value)
        if not self.sdl.SDL_Init(SDL_INIT_GAMEPAD):
            sys.exit(f"SDL_Init failed: {self.sdl.SDL_GetError().decode()}")
        self.pads = {}            # joystick id -> (SDL_Gamepad*, VirtualPad)
        self.event = ctypes.create_string_buffer(128)     # SDL_Event is a 128-byte union

    def _added(self, jid):
        vendor = self.sdl.SDL_GetGamepadVendorForID(jid)
        product = self.sdl.SDL_GetGamepadProductForID(jid)
        if vendor != NINTENDO or product not in SWITCH2 or jid in self.pads:
            return
        gamepad = self.sdl.SDL_OpenGamepad(jid)
        if not gamepad:
            log(f"cannot open the {SWITCH2[product]}: {self.sdl.SDL_GetError().decode()}")
            return
        try:
            pad = VirtualPad()
        except OSError as e:
            log(f"cannot create the virtual pad ({e}); are the udev rules installed?")
            self.sdl.SDL_CloseGamepad(gamepad)
            return
        self.pads[jid] = (gamepad, pad)
        log(f"{SWITCH2[product]} connected, shown as an Xbox 360 pad")

    def _removed(self, jid):
        if jid in self.pads:
            gamepad, pad = self.pads.pop(jid)
            pad.close()
            self.sdl.SDL_CloseGamepad(gamepad)
            log("controller removed")

    def _moves(self, raw):
        """Whether an axis event can change what the virtual pad shows. A
        stick trembling inside the deadzone, already published as centred,
        cannot: skipping it is what keeps the bridge near idle at rest."""
        axis, value = struct.unpack_from("B3xh", raw, 20)  # SDL_GamepadAxisEvent.axis / .value
        if axis not in STICKS or settle(value) != 0:
            return True
        return any(pad.state.get((EV_ABS, STICKS[axis]), 0) != 0 for _g, pad in self.pads.values())

    def _copy(self, gamepad, pad):
        sdl, changed = self.sdl, False
        for button, key in BUTTONS.items():
            changed |= pad.set(EV_KEY, key, int(sdl.SDL_GetGamepadButton(gamepad, button)))
        for axis, code in STICKS.items():
            changed |= pad.set(EV_ABS, code, settle(sdl.SDL_GetGamepadAxis(gamepad, axis)))
        for axis, code in TRIGGERS.items():
            # ZL/ZR are digital on this controller: 0 or 32767, onto 0..255
            changed |= pad.set(EV_ABS, code, max(0, sdl.SDL_GetGamepadAxis(gamepad, axis)) * 255 // 32767)
        hat_x = sdl.SDL_GetGamepadButton(gamepad, B_RIGHT) - sdl.SDL_GetGamepadButton(gamepad, B_LEFT)
        hat_y = sdl.SDL_GetGamepadButton(gamepad, B_DOWN) - sdl.SDL_GetGamepadButton(gamepad, B_UP)
        changed |= pad.set(EV_ABS, ABS_HAT0X, hat_x)
        changed |= pad.set(EV_ABS, ABS_HAT0Y, hat_y)
        if changed:
            pad.sync()

    def run(self):
        event = self.event
        while True:
            # Asleep until SDL has something; at most a second, to notice a stop.
            if not self.sdl.SDL_WaitEventTimeout(event, 1000):
                continue
            touched, dirty = True, False
            while touched:
                kind, jid = struct.unpack_from("I12xI", event.raw)
                if kind == EV_ADDED:
                    self._added(jid)
                elif kind == EV_REMOVED:
                    self._removed(jid)
                if kind != EV_AXIS or self._moves(event.raw):
                    dirty = True
                touched = self.sdl.SDL_PollEvent(event)
            if dirty:
                for gamepad, pad in self.pads.values():
                    self._copy(gamepad, pad)

    def stop(self, *_):
        for jid in list(self.pads):
            self._removed(jid)
        self.sdl.SDL_Quit()
        sys.exit(0)


def log(message):
    print(f"SwitchPad: {message}", flush=True)


if __name__ == "__main__":
    bridge = Bridge()
    signal.signal(signal.SIGTERM, bridge.stop)
    signal.signal(signal.SIGINT, bridge.stop)
    bridge.run()
