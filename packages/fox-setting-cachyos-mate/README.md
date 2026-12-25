# Fox setting for Cachy OS with mate

**Version 1.02 beta** · a complete look for the MATE desktop on CachyOS

![Desktop with live weather and the panel calendar](images/01-desktop.jpg)

> **Tested only on CachyOS with MATE (X11).**
> This is a beta. Other distributions and desktops have not been tried. Make a snapshot or a backup first.

## The goal

MATE is light, stable and stays out of the way. We want it to look as good as the big modern desktops without changing what it is:
real matte glass, one window frame for every program, one font, and small conveniences you use every day.
Nothing is locked: every setting can be changed later, and your previous look can be restored.

## What you get

- **Matte glass** behind windows, menus and the panel (FoxBlur, our plugin, built into Compiz)
- **Compiz** with a cube of six desktops and window effects
- **Emerald** window frames, the same for all programs
- **Cairo-Dock** with a CPU and memory gauge in the middle
- **Conky** clock with the date
- **Panel calendar** with the weather next to it
- **Live weather on the desktop**: rain, snow, fog, sun. It can be turned off in the calendar
- **Panel icons**: every program keeps its own icon
- **Context menus** in glass, with Applications, Screenshot and Uninstall
- **Folder colours** from the right-click menu, and an even icon grid in the file manager
- **Fox Search** (Ctrl+Space): programs, files, calculations
- **CachyOS Package Installer** in the same glass, with its own FoxGlass theme
- **Window size**: a program that opens in an odd shape gets a 16:9 window in the middle of the screen. Your own size stays
- **New programs** get the same glass, frame and dark theme on their own

Your language and keyboard layout are **not** changed. The menus are in Bulgarian on a Bulgarian system and in English on any other.

| | |
|---|---|
| ![Cube](images/02-cube.jpg) | ![Package Installer](images/03-package-installer.jpg) |
| ![Files](images/04-files.jpg) | ![Menus](images/05-menus.jpg) |
| ![Folder colours](images/06-folder-colours.jpg) | |

## Install

You need CachyOS with the MATE desktop. Update the system first, then:

```bash
git clone https://github.com/foxcenterlinux/fox-setting-cachyos-mate.git
cd fox-setting-cachyos-mate
./install.sh
```

The script downloads the ready packages from the [release](https://github.com/foxcenterlinux/fox-setting-cachyos-mate/releases), checks their SHA-256 sums,
shows you what it will do and asks before it installs anything. After that:

1. Open **Fox setting** from the menu (System → Preferences → Look and Feel).
2. Press **Apply**.
3. Log out and back in.

### What gets replaced

`mate-panel`, `caja` and `compiz` are replaced by our builds of the same programs with small patches (`mate-panel-fox`, `caja-fox`, `compiz-fox`).
They do not update together with the official packages. New versions will come from this page.

### If your system is already set up

- Your files and programs are not touched. Your own shortcuts, startup programs and file manager scripts stay.
- Before the first **Apply** your look is saved: panel, theme, fonts, wallpaper, dock and Compiz. It comes back when you uninstall.
- Your panel layout and Cairo-Dock are replaced by ours while Fox setting is on. The launchers you had there come back with the old look.
- MATE settings you change **after** Apply are not kept when you go back.
- If you use another dock (Plank) or another compositor (Picom), turn it off first.
- Several monitors, small screens and 4K have not been tested.
- Make a snapshot before you install, for example with Btrfs Assistant.

### Go back

- **Only the look:** right-click **Fox setting** → **Restore previous look**.
- **Everything:** run `./uninstall/uninstall.sh`. It restores your look and puts the official `mate-panel` and `caja` back.

## Mouse buttons

| Button | What it does |
|---|---|
| **8** (side button, back) | turns the cube to the right |
| **9** (side button, forward) | turns the cube to the left |
| **2** (wheel press), hold and drag | turns the cube freely |
| **Alt + 1** (left button), hold and drag | moves a window from any place |

### If you use a CAD program

Many CAD programs use the wheel press for panning and **Alt + button 1** for their own commands. Compiz may take these before the program does.
To turn them off, open **System → Preferences → Look and Feel → CompizConfig Settings Manager**:

- **Wheel press (button 2):** Desktop → **Rotate Cube** → **Bindings** tab → *Rotate cube* → **Initiate** (mouse button) → disable it
- **Alt + button 1:** Window Management → **Move Window** → **General** tab → **Initiate Window Move** (mouse button) → disable it
- **Buttons 8 and 9:** Desktop → **Rotate Cube** → **Bindings** tab → *Rotate cube* → **Rotate Left** and **Rotate Right** (mouse button)

The change works at once, no restart needed.

## AUR packages

The project uses packages from the [AUR](https://aur.archlinux.org). They are already built in the release, so you do not need an AUR helper.

| Package | From | Changed by us |
|---|---|---|
| `compiz-fox` | AUR `compiz` | yes: FoxBlur glass, windows stay on their own desktop |
| `emerald-gtk3` | AUR | yes: exact centring, long titles are shortened correctly |
| `gtk-nocsd` | AUR | no |
| `kora-icon-theme` | AUR | no |
| `caja-admin` | AUR | no |
| `mate-panel-fox`, `caja-fox` | official Arch Linux packages | yes: tray icons, icon grid |

To build everything yourself, run `./build.sh`. The patches are in [packages](packages).

## Good to know

- **Wallpaper:** the fox picture is not ours and its author is unknown to us. We tried to ask for permission, but the contact address no longer exists. It is **not** covered by the license of this project. If you are the author, please open an issue and we will credit you or remove it. Details are in [CREDITS.md](CREDITS.md).
- **Network:** for the weather, your approximate place is found by IP address (ip-api.com) and the forecast comes from Open-Meteo. You can also set the town by hand.
- **Login screen:** with LightDM slick-greeter, it gets the same wallpaper. Your old settings are kept and come back when you uninstall.
- **Claude Desktop:** if you have the `claude-desktop` package, its window is switched to the system frame. This changes one file of that program after each of its updates. To stop it: `sudo mkdir -p /etc/pacman.d/hooks && sudo ln -s /dev/null /etc/pacman.d/hooks/fox-claude-ramka.hook`
- **If Compiz does not start** after a library update, the session falls back to the standard MATE window manager.
- **Tested on:** Intel UHD 620 with NVIDIA MX250, 1920×1080, one monitor.

## Report a problem

Open an [issue](https://github.com/foxcenterlinux/fox-setting-cachyos-mate/issues) and say what you did, what happened, your graphics card and screen size. A screenshot helps a lot.

## License

GPL-3.0-or-later for our own work. Other parts keep their own licenses, listed in [CREDITS.md](CREDITS.md).

This is a community project. It is not affiliated with CachyOS or MATE.
