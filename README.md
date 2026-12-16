# nitro-control

**Universal Kali Linux laptop control** — fan, keyboard RGB (Acer gaming), external display / HDMI, and system monitor (temp / RAM / SSD).

Works on **any Kali** (or Debian) laptop:

| Hardware | Fan (NBFC) | Keyboard RGB | Monitor GUI |
|----------|------------|--------------|-------------|
| Acer Nitro / Predator (supported) | Yes | Yes (facer module) | Yes |
| Other laptop with NBFC config | Yes | No | Yes |
| Any other laptop | No | No | Yes (temp, RAM, SSD) |

Originally built for **Acer Nitro AN515-57**, then generalized for all Kali installs.

---

## Quick install (Kali)

```bash
# Download the .deb from Releases, then:
sudo dpkg -i nitro-control_3.0.2_all.deb
sudo apt-get install -f -y

nitro-fan probe      # detect model & capabilities
nitro-fan-gui        # graphical UI
```

Or build from this repo:

```bash
./build-deb.sh
sudo dpkg -i dist/nitro-control_*.deb
```

---

## Commands

```bash
nitro-fan probe                 # DMI model + fan/RGB support
nitro-fan status                # fans, temps, RAM
nitro-fan-gui                   # GUI (Fan + RGB + alerts)

sudo nitro-fan install-nbfc     # install NoteBook FanControl
sudo nitro-fan enable           # apply matched NBFC config
sudo nitro-fan auto             # temperature auto fan
sudo nitro-fan max              # 100% fans
sudo nitro-fan set 50           # manual %

sudo nitro-fan install-rgb      # Acer Nitro/Predator RGB kernel module
sudo nitro-fan grub             # useful kernel params (Acer)
```

### External display / HDMI

Detects connected monitors, shows which GPU each output belongs to
(on hybrid laptops HDMI is often wired to the NVIDIA GPU), applies the
layout, and can auto-fix a missing/unloaded driver.

```bash
nitro-fan display               # list outputs + GPU/driver, connection state
nitro-fan display extend right  # extend external (right|left|above|below)
nitro-fan display mirror        # mirror internal to external
nitro-fan display external      # external only
nitro-fan display internal      # internal only
nitro-fan display auto          # external connected → extend, else internal
nitro-fan display watch         # real-time: auto-apply on hotplug
sudo nitro-fan display fix       # diagnose & fix driver/module (NVIDIA modeset, firmware)
```

Backend auto-selected: GNOME → `gdctl`, KDE → `kscreen-doctor`,
wlroots → `wlr-randr`, X11 → `xrandr`.

### RGB CLI (after install-rgb)

```bash
nitro-rgb -m 0 -z 1 -b 100 -cR 0 -cG 255 -cB 0   # static green, zone 1
nitro-rgb -m 2 -s 3 -b 100                         # neon effect
```

---

## GUI features

- Live CPU / GPU / RAM / FAN gauges (FAN shows AUTO or QO'LDA, i.e. manual)
- NVIDIA GPU temperature and power draw. The dGPU sleeps when idle (RTD3), and the GUI
  never wakes it: it shows `— uxlayapti` (asleep) and calls `nvidia-smi` only while
  the GPU is already awake, at most once every 10 s.
- Power profile switch in the header (Tejamkor / Muvozanat / Unumdor = power-saver /
  balanced / performance) via power-profiles-daemon; no password in an active session.
  Hidden when the daemon is not installed.
- 3-minute chart: CPU temperature and fan speed, with the 80 / 90 °C lines
- Auto / Max / Quiet fan modes; the manual slider follows the current manual speed
- Keyboard RGB presets + effects (Breath, Neon, Wave, …)
- Swap / zram / disk usage
- Auto fan boost on sustained heat (CPU ≥ 90 °C or GPU ≥ 87 °C), **only in AUTO mode**;
  a manual speed is never changed. When fans are stopped by hand and the CPU or GPU runs
  hot, a warning suggests AUTO. The GPU check matters because nbfc drives both fans from
  the CPU temperature: in games the GPU can heat up while the CPU stays cool.

Menu entry: **Linux Control** (package and commands keep the `nitro-` names)

---

### Fan control after sleep (3.1.2)

nbfc puts the EC into manual fan mode only when its service starts. After suspend/resume
the EC drops back to its own fan curve, so nbfc's commands stop working: the GUI shows
`0%`, but the fan keeps spinning. A systemd sleep hook
(`/usr/lib/systemd/system-sleep/nitro-control`) restarts `nbfc_service` after every
resume and restores **the mode you chose** (AUTO, or the manual % per fan). Package
upgrades no longer reset a manual speed to AUTO. Log: `journalctl -t nitro-control`.

## How detection works

`/usr/lib/nitro-control/hw-detect.sh` reads DMI product name and:

1. Matches an NBFC config under `/usr/share/nbfc/configs/`
2. Detects Acer gaming WMI + `/dev/acer-gkbbl-*` for RGB
3. Falls back to **monitor-only** mode on unsupported hardware

```bash
nitro-fan probe
```

---

## Dependencies

**Package depends:** `systemd`, `python3`, `python3-pyqt5`  

**Recommends:** `curl`, `lm-sensors`, `dmidecode`, `power-profiles-daemon`  

**Optional:**

- [nbfc-linux](https://github.com/nbfc-linux/nbfc-linux) — fan control  
- [acer-predator-turbo-and-rgb-keyboard-linux-module](https://github.com/JafarAkhondali/acer-predator-turbo-and-rgb-keyboard-linux-module) — Acer RGB (`install-rgb`)

---

## Build

```bash
./build-deb.sh
# → dist/nitro-control_3.0.2_all.deb
```

Prebuilt package also under `releases/`.

---

## Disclaimer

Fan and RGB control talk to low-level EC/WMI interfaces. Use at your own risk.  
RGB module is third-party reverse engineering of Predator Sense — not affiliated with Acer.

---

## License

MIT (this packaging and GUI).  
NBFC and facer modules keep their own licenses.
