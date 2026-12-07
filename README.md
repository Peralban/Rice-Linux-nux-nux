# Rice

A Hyprland desktop on Arch Linux, grown out of the
[JaKooLit](https://github.com/JaKooLit/Hyprland-Dots) dotfiles and rebuilt
around eight hand-written GTK4 applications.

One rule governs the whole repository: **no colour is ever written by hand.**
The wallpaper decides the palette, and fourteen surfaces follow it — the bar,
the notch, the terminal, the file manager, the browser chrome, the PDF reader,
the system monitor, the launcher, the notifications, Spotify, Discord, the
window borders and the login screen.

---

## What it looks like

![The bar](docs/screens/waybar.png)

The notch lives inside the bar and expands downward on hover:

![The notch, calendar page](docs/screens/notch-calendar.png)

Its AirDrop page, which drives [airdrop-mt7921](https://github.com/jedbillyb/airdrop-mt7921):

![The notch, AirDrop page](docs/screens/notch-airdrop.png)

The Docker menu:

![HyprWhale](docs/screens/hyprwhale.png)

Nothing above uses a fixed colour. Every state below is the same palette,
derived from the current wallpaper — `primary` for visible, `tertiary` for a
transition, `error` for a fault:

![AirDrop states](docs/screens/airdrop-states.png)

---

## The palette

`Super + W` opens the wallpaper picker. Once an image is chosen,
[matugen](https://github.com/InioX/matugen) extracts a Material You palette from
it, regenerates one file per target, and tells each one to look again.

| Target | Generated file | How it hears about it |
|---|---|---|
| waybar | `waybar/colors.css` | `pkill -SIGUSR2 waybar` |
| hyprland | `hypr/colors.conf` | `hyprctl reload` |
| hyprlock | reads `hypr/colors.conf` | sourced at launch |
| kitty | `kitty/colors.conf` | `kill -SIGUSR1 $(pidof kitty)` |
| GTK 4 | `gtk-4.0/colors.css` | `pkill -SIGUSR1 -f "Hypr(Whale\|Notes\|Duo\|Screens\|Blue)[.]py"` |
| GTK 3 | `gtk-3.0/colors.css` | `gtk3-reload.sh` — restart, see Notes |
| hyprnotch | reads `waybar/colors.css` | file monitor, live |
| swaync | imports `waybar/colors.css` | `swaync-client -rs` |
| rofi | `rofi/colors.rasi` | imported at launch |
| zathura | `zathura/colors.rc` | none — every launch is a fresh process |
| btop | `btop/themes/matugen.theme` | none — same |
| vicinae | `themes/matugen.toml` | `vicinae theme set matugen` |
| spicetify | `spicetify/.../color.ini` | `spicetify apply -n` |
| vesktop | `vesktop/themes/matugen.css` | read live |
| cava | its whole config | `pkill -USR1 cava` |

Three of those needed more than a generated file, and each for its own reason.

**GTK 4 applications** inherit the palette because `gtk-4.0/gtk.css` imports the
`colors.css` matugen writes. That one-line file is the quietest trap in this
configuration: without it the colours are generated and never read.

**GTK 3 applications** — Thunar, seahorse, the network editor — need a theme
that actually consumes the colour names. `adw-gtk-theme` is libadwaita ported
to GTK 3 and references `@window_bg_color` 219 times, so overriding that name
in the user stylesheet recolours all of it. Select it once; this desktop has no
XSettings daemon and GTK 3 reads GSettings here, not `settings.ini`:

```bash
gsettings set org.gnome.desktop.interface gtk-theme adw-gtk3-dark
```

**Helium**, the browser, is a Chromium fork. It has no palette of its own worth
driving, but it does have the Linux GTK backend — set its appearance to GTK in
`chrome://settings/appearance` and it rides on the GTK 3 work above. The key it
writes is `extensions.theme.system_theme`, not the `browser.theme` family.

---

## The applications

Python + GTK4 / libadwaita, bilingual French / English with a language
switcher, themed from the system palette.

| | Shortcut | What it does |
|---|---|---|
| **HyprSettings** | `Super + Shift + K` | Spacing, decoration, blur, bar, notch, mouse and keyboard |
| **HyprKeys** | `Super + Shift + /` | Keybinding editor — captures the combination as you press it |
| **HyprWhale** | click the whale | Docker: containers, start/stop, terminal, logs |
| **HyprDuo** | `Super + A` / `Super + Shift + A`, or right-click the volume or the microphone | Sound, in one popup: share across outputs, and the mixer — outputs, microphones with a live meter, applications |
| **HyprScreens** | `Super + Shift + D` | Monitor layout and modes, with a timed confirmation |
| **HyprBlue** | `Super + Shift + B` | Bluetooth: power, devices, battery, search and pairing |
| **HyprNotch** | `Super + Shift + N`, or hover | Media, calendar, system, file shelf, AirDrop, pinned note |
| **HyprNotes** | `Super + N` | Notes as plain text files, sidebar at the screen edge |
| **CheatSheet** | `Super + /` | Filterable shortcut list in rofi |

### HyprSettings

Every slider applies **live** — through `hyprctl keyword` under the `.conf`
parser, through `hyprctl eval hl.config({...})` under the Lua one, which
refuses `keyword` outright. Nothing touches disk until you press *Save*. It
writes to five different files depending on the setting — `looknfeel.conf`,
`input.conf`, the waybar config and its stylesheet, and the notch's JSON —
changing only the value concerned.

### HyprKeys

Reads and rewrites `keybinds.conf` while preserving comments, ordering and
formatting. The combination button captures the keys you actually press and
translates them into Hyprland syntax (`$mainMod SHIFT, S`).

`keybinds.conf` is the only list of shortcuts: `hyprland.lua` reads it on every
reload and translates each line into `hl.bind`, the way it already reads
HyprSettings' files. When the Lua config carried its own copy, it was that copy
Hyprland bound, and anything saved in HyprKeys was silently dead. A line the
translator does not know (an unsupported dispatcher, a key name Hyprland
refuses) is skipped and logged to `$XDG_RUNTIME_DIR/hypr-skipped-binds`, and
HyprKeys says so after saving. If the file yields no shortcut at all, a minimal
set — terminal, close, HyprKeys, `Super + K`, exit — keeps the desktop usable
long enough to fix it.

### HyprNotch

A notch living **inside the bar**, in the spirit of BoringNotch. It takes the
place waybar's `mpris` module used to occupy: compact it shows the current
track, on hover it expands downward into a panel — cover art, progress,
controls, then a right column that switches between calendar, system stats, a
file shelf, AirDrop and the note you pinned.

The file shelf is a drop target. Files dropped on it are never copied or moved:
it keeps paths, and each row is itself a drag source, so you pick them back up
wherever you need them. Image, PDF and video rows carry a thumbnail — the
desktop's own when it is still valid, otherwise one requested from tumbler over
D-Bus. The themed icon stays as placeholder and fallback.

It is a **layer surface**, not a floating window, which is what makes it centre
itself and expand from the middle for free. Media comes from **MPRIS through
Playerctl signals**, so it follows whichever player is active.

### HyprNotes

One `.md` file per note in `~/.local/share/hyprnotes/`. No database, no custom
format: the notes stay greppable, editable in `nvim`, and **they outlive the
app**. The sidebar floats over the text rather than pushing it, and opens three
ways — mouse at the left edge, `Ctrl + B`, or the header button.

The text stays plain, but three conventions get dressed up in place: `# Heading`
down to `###`, `**bold**`, and `- [ ]` / `- [x]` checkboxes ticked by clicking
the marker. The markers stay visible, only dimmed — hiding them inside an
editable area makes the cursor jump across characters you cannot see.

**The folder is also the bus between the app and the notch.** Both watch it with
`Gio.FileMonitor`, so ticking a box in the notch moves a file and the window
follows, and the other way round. No daemon, no socket. Each note carries two
independent pins: one keeps it at the top of the list, the other shows it in the
notch, and only one note at a time can hold the second.

Also published on its own, so it runs without the rest of this rice:
**[Peralban/HyprNotes](https://github.com/Peralban/HyprNotes)**. The copy here is
the one this configuration symlinks; the notch tab lives in that repository
under `integrations/hyprnotch/`, and points back here for the other half.

### HyprWhale

Refreshes every 3 seconds in a background thread. State colours (green / amber /
red) are **deliberately excluded** from the theme: a crashed container has to
stay red even under a green accent.

The `⋯` context menu adapts to state — *Remove* is greyed out on a running
container, *Open localhost:port* on a stopped one.

### HyprDuo

Two headsets on one film, or a speaker next to the laptop: the ticks are where
the sound goes. One ticked is just your output; tick a second and everything
that plays comes out of both. Untick back down to one and the share ends on the
one left. The last tick cannot be removed — the sound has to go somewhere.
Each ticked output keeps its own volume slider, so each listener sets their
own level.

From the bar it is a menu, gone when the focus leaves. From `Super + A` it is
**locked**, like the notch on `Super + Shift + N`: the pointer is elsewhere when
the key is pressed, and with focus following the mouse, the trip to the popup
crosses other windows — a popup that closed on focus loss was gone before the
pointer reached it. Locked, it stays (pinned above other windows, on every
workspace, at full opacity) until `Super + A` again or `Esc`.

Sharing is a `module-combine-sink` loaded into pipewire-pulse — live, nothing
written into PipeWire's configuration, nothing restarted. It outlives the popup
and lasts until you switch it off or log out. PipeWire turns the module's list
of outputs into match rules, so a headset that goes out of range and comes back
**rejoins the share on its own**. The argument is `sinks=`: the PulseAudio-era
`slaves=` is accepted and silently ignored, and the module then combines every
output on the machine.

Bluetooth outputs each have their own latency, so the module runs with
`latency_compensate=true`, and each output's `⋯` menu adds a manual offset for
the echo that remains when two speakers share a room. The same menu switches
the codec (SBC copes best with several devices), and a headset that dropped to
hands-free for its microphone gets a button back to A2DP. The popup warns past
two Bluetooth outputs, where the radio — which shares its antenna with the
Wi-Fi — starts to drop out.

Sharing is deliberately **not** restored at login: the headsets are not
connected yet then, and a default output with nothing behind it is silence.

### The mixer (HyprMix, inside HyprDuo)

Replaces pavucontrol, as tabs of HyprDuo's popup — **Share · Outputs · Mics ·
Apps** — not as a window of its own. It was one, larger and elsewhere on the
screen, and its *share* button opened HyprDuo over it: two windows for what is
one subject. `HyprMix.py` now holds the pages (`MixerPanel`), HyprDuo shows
them, and the popup takes the height of the tab on screen.

Outputs and microphones are cards: volume up to 150 %, mute, *make default*,
the port, and a level meter. Applications get their own volume and a menu to
move them to another output or microphone.

The meters are one `parec` per device, 16 kHz mono, started only for the page
on screen: an output meter taps its monitor and costs nothing, a microphone
meter opens the microphone, so nothing listens while nobody is looking. The dB
scale goes amber past −12 dBFS and red past −3: a built-in microphone that
lives in the amber is set too hot.

Updates come from HyprDuo's `pactl subscribe`, passed on only to the tab on
screen. A page is rebuilt only when the shape of things changes — a device or
a stream comes or goes, a default or a port moves; volumes and mutes are
updated in place, so a slider is never rebuilt under the finger dragging it.

### Resident popups

HyprDuo and HyprWhale start hidden with Hyprland (`--daemon`) and stay. The bar
and the shortcuts reach them with `gapplication action dev.local.HyprDuo
share|share-pinned|mixer|mixer-pinned|mic` (or `dev.local.HyprWhale toggle`):
a 5 ms D-Bus message, where relaunching the script spent ~200 ms loading Python,
GTK and the typelibs before the running instance even heard of it. Each command
falls back to launching the script, so a popup that is not running still opens.
Closing hides rather than destroys; hidden, a popup refreshes nothing and
meters nothing.

One process per popup rather than one daemon for all: GTK 4 gives every window
of a process the same app id, which is what Hyprland's rules match on, and one
blocked call or uncaught exception would take every panel down with it.

### HyprBlue

Replaces blueman-manager: power, your devices (connect, disconnect, battery,
automatic reconnection, rename, forget), and a 45-second search for new ones
to pair. It talks to BlueZ over D-Bus rather than through `bluetoothctl`, so a
device connecting or its battery dropping shows up without polling.

*Off* is often an rfkill soft block — what airplane mode leaves behind — which
BlueZ reports as `PowerState = off-blocked`, and on which setting `Powered`
fails. Turning on lifts the block first; `/dev/rfkill` belongs to the session
user, no sudo. HyprDuo's *turn on* had the same blind spot and does the same now.

Pairing that needs a code goes through an `org.bluez.Agent1` the app registers.
It becomes the *default* agent — the one asked when a phone pairs from its side
— only while blueman's applet is not running, so as not to take that role from
it behind its back.

### HyprScreens

Replaces nwg-displays. Drag the screens on the canvas — edges snap together —
and set each one's resolution, refresh rate, scale, rotation, variable refresh
and mirroring. Only scales that divide the resolution evenly are offered:
Hyprland quietly picks another one otherwise.

*Apply* sends each monitor live as `hl.monitor{…}` through `hyprctl eval`, then
asks to keep it with a 15-second countdown; no answer brings the previous setup
back. Hyprland does not refuse a mode it cannot drive — it answers `ok` and
falls back to another — so the dialog reads the result back and says when what
you got is not what you asked for.

A kept setup goes to `~/.config/hypr/monitors.lua`, which `hyprland.lua` now
loads on every reload. It did not before: the file nwg-displays wrote was never
read, so a layout set there was gone at the next reload. Screens unplugged at
save time keep their entries, and positions are never shifted back to 0,0 —
moving only the plugged screens would land them on top of an absent one.

### SwitchPad

A Switch 2 Pro Controller on USB sends nothing until it is sent an init
sequence. SDL 3.4 knows it; Eden 0.2.x ships its own SDL2 inside the AppImage
and does not. `SwitchPad.py` bridges the two: it opens the controller with the
system's SDL 3 (through `ctypes`, nothing to install), which initialises it,
and republishes it through uinput as a *Microsoft X-Box 360 pad* — the exact
ids and codes of the xpad driver, so SDL2 in any emulator maps it on its own.
The virtual pad exists only while the controller is plugged in. Motion and
rumble are not carried: an Xbox 360 pad has neither.

Hyprland starts it at login; it waits on SDL's event queue and costs nothing
until a controller appears. At rest a stick trembles by up to ~4 %: under 3 %
it reads as centred, and those events are dropped before any work is done
(~500 a second otherwise).

It needs `system/controllers/70-switch2-controllers.rules`: `uaccess` on the
controller's USB and hidraw nodes (SDL sends the init over both), and on
`/dev/uinput` — which lets the session's programs create virtual input
devices, as Steam's `steam-devices` rules do.

---

## Shortcuts

### Windows

| | |
|---|---|
| `Super + Q` | Close |
| `Super + Shift + Q` | Kill the process |
| `Super + Space` | Floating ↔ tiled |
| `Super + Shift + F` | Fullscreen |
| `Super + Shift + J` | Toggle split direction |
| `Super + S` | Show / hide the scratchpad |
| `Super + Alt + S` | Send the window to the scratchpad |
| `Super + ← ↑ ↓ →` | Move focus |
| `Super + Ctrl + ← ↑ ↓ →` | Move the window |
| `Super + Shift + ← ↑ ↓ →` | Resize |

The scratchpad is how you hide a window without closing it — Spotify quits on
`Super + Q` despite having a tray icon, so `Super + Alt + S` is the way to keep
music playing.

### Applications

| | |
|---|---|
| `Alt + Space` | Vicinae launcher |
| `Super + Enter` | Terminal |
| `Super + Shift + Enter` | Floating terminal |
| `Super + E` | Thunar |
| `Super + Shift + E` | Yazi |
| `Super + B` | Browser |
| `Super + D` | Discord |
| `Super + A` | Sound: share (locked) |
| `Super + Shift + A` | Sound: mixer (locked) |
| `Super + Shift + D` | Displays |
| `Super + Shift + B` | Bluetooth |
| `Super + J` | Jellyfin |
| `Super + Shift + P` | ArtCraft Launcher |
| `Super + C` | Colour picker |
| `Super + N` | Open / hide the notes |
| `Super + Shift + N` | Open / close the notch |
| `Super + Shift + S` | Screenshot — saved **and** copied to the clipboard |
| `Super + L` | Lock |
| `Ctrl + Alt + Delete` | Quit Hyprland |

### Appearance

| | |
|---|---|
| `Super + W` | Wallpaper + palette regeneration |
| `Super + Ctrl + B` | Waybar style |
| `Super + Alt + B` | Waybar layout |
| `Super + R` | Restart waybar and swaync |
| `Super + H` | Hide the bar |

### Workspaces

`Super + 1…0` to switch, `Super + Shift + 1…0` to send the window there,
`Super + scroll` to cycle, three fingers horizontally on the touchpad.

---

## Installation

```bash
git clone git@github.com:Peralban/Rice-Linux-nux-nux.git ~/.rice-repo
cd ~/.rice-repo && ./install.sh
```

That installs everything. Components can also be taken one at a time — the bar
without the launcher, the notch without the login screen:

```bash
./install.sh --list             # what is available
./install.sh waybar matugen     # just those
./install.sh --dry-run          # show the links, touch nothing
```

`install.sh` symlinks the files into `~/.config`, moving whatever it replaces to
`~/.config-backup-<date>`. It tells you when a component will look broken
without its neighbour — the bar without `matugen` has no palette to read.

Files are **never copied**: `~/.config/hypr/hyprland.conf` is a symlink to
`~/.rice-repo/config/hypr/hyprland.conf`. Editing either one is the same thing,
and `git status` sees the change immediately.

### Dependencies

```bash
sudo pacman -S --needed \
  hyprland waybar rofi kitty swaync hyprlock hypridle hyprpolkitagent \
  awww matugen-bin thunar yazi adw-gtk-theme zathura zathura-pdf-mupdf \
  gnome-keyring seahorse \
  brightnessctl pamixer hyprpicker playerctl wl-clipboard grim slurp \
  blueman bluez-utils pipewire-pulse network-manager-applet mission-center \
  tumbler poppler-glib ffmpegthumbnailer libgsf libgepub libopenraw \
  docker docker-compose docker-buildx lazydocker \
  python-gobject gtk4 libadwaita gtk4-layer-shell \
  ttf-jetbrains-mono-nerd noto-fonts noto-fonts-cjk noto-fonts-emoji \
  fastfetch btop
```

```bash
yay -S vicinae-bin sddm-silent-theme
```

Optional, and only if you want those two themed: `vesktop` replaces the
official Discord client, which accepts no CSS at all, and `spicetify-cli`
patches Spotify. Both have a generated theme waiting for them in this
repository; without the client, the file is written to a folder nothing reads.

### The steps install.sh cannot do

Symlinking is all `install.sh` does. These change system or session state, so
they are yours to run:

```bash
# GTK 3 applications, including Thunar
gsettings set org.gnome.desktop.interface gtk-theme adw-gtk3-dark

# Docker
sudo systemctl enable --now docker.socket
sudo usermod -aG docker $USER

# Spotify, once
spicetify backup apply

# The login screen: outside $HOME, needs root
~/.rice-repo/system/sddm/install-sddm.sh

# Switch 2 controllers for emulators (SwitchPad): udev access, needs root
sudo ~/.rice-repo/system/controllers/install-controllers.sh

# ArtCraft Launcher (Craft Apps): official signed pacman repo, key fingerprint checked
sudo ~/.rice-repo/system/artcraft/install-artcraft-repo.sh

# Wi-Fi power saving off (MT7922 on a mesh), applied without reconnecting
sudo ~/.rice-repo/system/network/install-network.sh
```

In Vesktop, enable `matugen.css` under **Settings → Themes**. In Helium, set the
appearance to GTK in `chrome://settings/appearance`.

---

## Structure

```
config/
├── hypr/
│   ├── hyprland.conf          autostart, monitor, sources
│   ├── hyprland.lua           the 0.57 port — reads the .conf files, see Notes
│   ├── configs/               keybinds, windowrules, tags, looknfeel, input, animations
│   ├── scripts/               volume, brightness, lock, screenshot, wallpaper picker
│   ├── scripts/hyprnotch/     the notch, split into core / theme / ui / widgets
│   └── scripts/hyprnotes/     the notes: store, light markup, window
├── waybar/
│   ├── UserModules            Docker module and brightness slider
│   ├── Modules                base definitions (tray, mpris, backlight…)
│   ├── configs/               bar layouts
│   └── style/                 stylesheets
├── matugen/
│   ├── config.toml            every target and its post hook
│   └── templates/             one template per target
├── swaync/                    notification centre — style.css does the imports
├── zathura/                   PDF reader, colours included from colors.rc
├── btop/                      system monitor, color_theme points at the generated one
├── vicinae/                   launcher settings (theme, compact mode, telemetry)
├── airdrop/                   AirDrop: patches, tools, recovery path — see its README
└── gtk-3.0, gtk-4.0/          the two lines that wire GTK into matugen

docs/screens/                  the screenshots above

system/
├── artcraft/                  ArtCraft's pacman repo + the Launcher
├── controllers/               udev access for the Switch 2 controllers
├── network/                   NetworkManager drop-ins: Wi-Fi power saving off
└── sddm/                      login screen, mirrors the lock screen
```

---

## Notes

Traps hit while building this, kept because they are written nowhere else.
Grouped by where they bite.

### Hyprland and Wayland

**Hyprland 0.56 changed the window rule syntax.** `class:^(kitty)$` becomes
`match:class ^(kitty)$`, `float` becomes `float true`, `ignorealpha` becomes
`ignore_alpha`, and `ignorezero` no longer exists. The `.conf` format itself
disappears in 0.57 in favour of Lua.

**Under the Lua config, `hyprctl keyword` is refused outright** — *"keyword
can't work with non-legacy parsers. Use eval."* That is the one mechanism
HyprSettings uses to apply a slider live, so every control went silent the day
`hyprland.lua` landed in `~/.config/hypr/`. The panel now detects the parser and
falls back to `hyprctl eval hl.config({...})`.

**`hyprland.lua` reads `looknfeel.conf` and `input.conf` rather than freezing
its own values**, the same way it already reads `colors.conf` for the palette.
Without that, it overwrote every setting at each start and the panel appeared to
forget what you had saved.

**A `css_gap` wants its four sides named.** `gaps_out = { 2, 3, 3, 3 }` is
accepted without a word of complaint and then ignored, which silently leaves the
outer gaps at zero. Only `{ top = …, right = …, bottom = …, left = … }` — or a
single integer — actually lands.

**Hyprland grows floating windows around their centre.** A popup that expands
therefore climbs off the top of the screen. HyprWhale re-anchors its top-left
corner on every frame, through the IPC socket (0.16 ms) rather than `hyprctl`
(10 ms).

**gtk4-layer-shell must be loaded before libwayland-client.** From Python it
never is, so the launcher re-executes itself once with `LD_PRELOAD` set;
without it the window silently falls back to a normal toplevel.

**`Gdk.Surface.set_input_region()` is overwritten by GTK on Wayland.** The
obvious notch design — one big transparent surface with a clickable hole — is
therefore impossible: the region is computed correctly and then ignored, and
the transparent area keeps swallowing clicks. The surface has to be exactly the
size of what you can see, which is also what makes hover detection reliable.

**`ON_DEMAND` does not mean "take the keyboard", it means "the compositor will
hand it over on the next click".** Switching to it *during* a click is therefore
too late: that click was already settled under the previous mode, and a second
one was needed for nothing. Arm it on hover instead — measured safe, since
switching an already-mapped surface to `ON_DEMAND` takes no focus on its own. A
surface *mapped* with it does, which is the case that misleads you.

**A layer surface in `ON_DEMAND` keeps the keyboard only until you click
elsewhere.** The compositor then serves the next window, but the notch stays
pinned and open — alive on screen, listening to nothing. It has to watch
`notify::is-active`, save, release the keyboard and unpin on its own.

### GTK

**A GTK window grows but never shrinks itself.** Lowering a size request does
nothing once the window is mapped: only `set_default_size()` with explicit
values brings a layer surface back down, and the value to give it is the height
`measure()` reports rather than one you compute. HyprNotch's whole open/close
animation rests on that one call.

**A `Gtk.Stack` is homogeneous by default**, so its minimum size is that of its
largest page. The compact view was being centred inside the expanded view's
224 px and drawn outside the 30 px window — visible as an empty pill.
`hhomogeneous=False, vhomogeneous=False` is the fix.

**A fully transparent GTK window never commits a frame.** With nothing playing,
the notch's shell draws nothing — and the layer surface stayed frozen at GTK's
200x200 fallback, an invisible block in the middle of the bar. GTK's own idea of
the window was already correct (230x22); it simply never told the compositor.
One per cent of background alpha is enough to force the frame, and measured
against a bare bar the difference is 1/255.

**An empty label still reserves its line.** Two of them, one under the AirDrop
controls and one inside its hero, held the whole panel off the bottom of its
column and pushed the logo away from the rule. Visibility has to follow the
text, or the layout answers to strings nobody can see.

**An ellipsizing `Gtk.Label` reports a truncated natural width**, so measuring
the pill through `measure()` made it size to the cut-off text and then cut the
text to fit. `create_pango_layout()` gives the real extent. A `Gtk.Picture` has
the opposite problem: its natural size is the texture's, so the album art grew
or shrank with the length of the track title until it was clipped by a
non-propagating container.

**A drop target for files needs more than `GdkFileList`.** File managers offer
one, but browsers and Electron apps hand over `text/uri-list` or a bare path as
text. HyprNotch's target accepts all three and normalises them to paths. It also
opens the panel in a single resize during a drag rather than animating twenty of
them under a pointer the compositor is already tracking. Events are traced to
`~/.cache/hyprnotch/dnd.log`, which only grows when something is dropped.

**`Gdk.ContentProvider.new_typed()` does not exist in the Python bindings.** It
is a C varargs convenience, so calling it from a `prepare` handler raised inside
the signal and no drag ever started — dropping files *into* the shelf worked,
dragging them back out silently did nothing. Build the provider from
`GObject.Value` instead, and union a `GdkFileList`, a `GFile` and a raw
`text/uri-list` so any target finds a format it understands.

**GTK resolves a relative `@import` from the file it is reading**, which for a
symlinked stylesheet is the link, not its target. That is what lets
`swaync/style.css` live in this repository and still reach
`../../.config/waybar/colors.css` once it is linked into place.

### Theming

**A GTK 3 theme does not read libadwaita's colour names.** Adwaita 3.24
consumes `@theme_bg_color`, `@theme_base_color` and that family; pointing the
gtk-3.0 template at the gtk-4.0 one generates a file that is imported and then
ignored in full, which is exactly how Thunar stayed light under a dark rice.

**GTK 3 reads its stylesheet once per process and never again.** Measured on a
running Thunar: rewriting the imported palette changes nothing, touching
`gtk.css` changes nothing, and toggling `gtk-theme` through gsettings changes
nothing. Only a fresh process picks up a new colour — and since Thunar reuses
its running instance over D-Bus, one stale process would serve the old palette
to every window it opens from then on.

**zathura styles itself, not through GTK.** It is a GTK4 client, so it picks up
`gtk-4.0/colors.css` like any other — and none of that reaches the document
view, the statusbar or the completion list, because every one of those is a
zathura setting rather than a CSS rule. It needs its own generated file,
included from `zathurarc`. Search highlights have to be translucent to sit on
top of the text; matugen only emits `rgba()` at full opacity, but GdkRGBA reads
8-digit hex, so the alpha is written in the template.

**Regenerating a palette must never take over the session.** `spicetify apply`
restarts Spotify by default, so every wallpaper change opened it, whatever you
were doing; `-n` patches the bundle and leaves the client alone. The GTK 3 hook
follows the same rule — it quits Thunar only when no window is open, so a
wallpaper change never closes a directory you were browsing.

**A generated file nobody reads is worse than no file.** The vesktop and
spicetify templates were faithfully regenerated for weeks into folders whose
clients were not installed. If a target's client is optional, say so where the
dependency is listed.

**matugen 4.x** refuses to pick between candidate source colours without an
interactive terminal: `--prefer saturation` is mandatory from a keybinding. It
also dropped `arguments = [...]` in `[config.wallpaper]` in favour of a single
command containing `{{ image }}`.

**The `swww` package was renamed `awww`.** Configurations still calling
`swww-daemon` fail silently.

### Thumbnails

**`thumbnail::is-valid` reports false on thumbnails that are perfectly good** —
measured against files Thunar had just rendered and was drawing on screen.
Gating on it throws every cached thumbnail away. The freedesktop rule the
thumbnail carries itself is the one to apply: the source mtime written into
the PNG.

**…and that mtime is not always an integer.** Tumbler's PDF thumbnailer writes
sub-second precision — `1789323098.069184` — so parsing it as an int raises and
declares every PDF stale. Compare on whole seconds, whatever was written.

### The bar and the notch

**The bar's centre is deliberately empty.** `modules-center` holds nothing:
HyprNotch sits there as a layer surface with `exclusive_zone = -1`, which is
what lets it ignore waybar's own exclusive zone and share the same strip. The
clock's hover calendar is off for the same reason — the notch has one.

**Measure the bar, don't recompute it.** Deriving the pill's height from the
font size and padding gave 25 px where waybar's islands were 23. Asking the
compositor for waybar's layer geometry and subtracting the group padding is
exact, and it keeps working when any of those settings change.

**waybar's `font-size: 94%` is not 94%.** It sits on the universal selector, so
it re-applies at every level of waybar's widget tree and the text it actually
draws is far smaller than the figure suggests. Reproducing the percentage
literally gave a pill a third too large — capital letters 10.5 px against the
bar's 8.0. HyprNotch scales the percentage by a factor measured between the two
renders rather than trusting the number.

**Nerd Font player logos are not icon-sized.** The Spotify glyph fills far more
of its em box than the bar's own icons: at the same font size it rendered 12 px
tall against their 9.5. The pill scales its glyph to 78 % so the two match, and
takes `@secondary` — the colour waybar gives every module — instead of the
accent.

**Nerd Font glyphs live in the Unicode private use area.** A stray space after a
glyph (`" "`) visibly shifts the icon inside its pill.

**Nothing in the panel pins it open.** An earlier version pinned on any click,
which meant clicking a tab left the notch stuck open with no obvious way back.
Hover opens and closes; the shortcut is the only thing that pins.

**Turning the shell transparent before the animation ends looks broken.** When
the notch collapses back to nothing, dropping the background immediately left
the panel's text floating over the desktop for the last frames of the shrink.
The ghost state is applied on the animation's `done` signal instead, and fades
out over 140 ms.

**The shell's 1 px border eats into the pill.** Asking the compact box for the
full island height left it a pixel taller than the space inside the border, so
everything in it — the album art most visibly — sat a pixel low. The box asks
for the height minus the border on both sides.

### The rest of the system

**A mesh of repeaters on one SSID needs a calmer client.** Three access points
broadcast `Freebox-0B65D1` on the same channels (36 and 6). The MT7922, with
power saving on, missed authentication replies from the nearest one ("timed
out"), fell back to a far one, and the mesh then steered it away again
(`reason=12`): a reassociation every few minutes, sometimes onto 2.4 GHz. Each
one also drops AirDrop, which shares the radio and must sit on the station's
channel. Power saving goes off (`system/network/`), and the Wi-Fi profiles for
that SSID are locked to 5 GHz (`nmcli connection modify … 802-11-wireless.band
a`): every node is on channel 36 there, so roaming no longer moves the channel.
Profiles live in `/etc/NetworkManager/system-connections` with the key, so they
stay out of the repository. iwd would roam better but creates and deletes the
phy's interfaces itself, and the AirDrop stack is built around NetworkManager
and wpa_supplicant.

**A setting read once at startup is not a setting.** The language file is
shared by the notch, HyprWhale and HyprSettings, and the first two read it only
when they launch — so the switch worked solely because HyprSettings restarts
them, and not at all when anything else wrote the file. They have to watch it,
the way they already watch the palette.

**A script a keybinding calls belongs in the repository.** Ten of them did not,
so a fresh install linked the whole function row and none of the scripts behind
it. The volume keys looked broken for a different reason on top of that:
`volume.sh` calls `pamixer` nineteen times and `pamixer` was never in the
dependency list, so it exited 127 on every press while brightness — whose tool
*was* listed — worked fine.

**SDDM 0.21 runs a Qt6 greeter.** A theme must declare `QtVersion=6` in its
`metadata.desktop` or it is ignored in silence and SDDM falls back to a plain
white box. The three stock themes (elarun, maldives, maya) are all Qt5 and never
load.

**The `sddm` user cannot read `$HOME`** when it is `drwx------`. The login
screen wallpaper has to be copied into the theme directory, not symlinked.

**zsh-autocomplete must be sourced before oh-my-zsh.** oh-my-zsh runs `compinit`
before sourcing plugins, so the plugin's `Completions/` directory reaches
`fpath` after the scan and its functions are never registered.

**Vicinae's compact mode does nothing while something is showing at root.** An
unread "What's New" item keeps the launcher expanded, and the telemetry notice
only stops counting as one when `telemetry.system_info` is set to `false`. The
file-indexer toast does the same for the first few seconds after a server
restart. The window never changes size either way — the layer surface stays
770x480 and only the drawn content collapses — so `hyprctl layers` cannot tell
you whether compact mode is on. Take a screenshot.

**Vicinae writes its config in place, following symlinks**, so `settings.json`
can live in the repository like everything else. Changing a setting in its GUI
edits the repository file directly.
