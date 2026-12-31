# Raincarve

A Blender add-on that helps you create natural landscapes by emulating erosion. I've used it personally, and now I'm
releasing it for anyone to use.

![A lumpy landscape on the left, and the same one after rain on the right, with gullies down its slopes and smooth valley floors](pictures/before-after.png)

*Before and after, on the default settings.*

It lets thousands of simulated raindrops run downhill. They wear gullies into the slopes and leave the ground they carried
on the valley floors, like real rain does over thousands of years. Only the shape of the ground changes: it doesn't add
water or colours.

The erosion is written in [Blood](https://github.com/anomalyco/blood). A little Python connects it to Blender.

## Install

You need Blender 4.2 or later, on one of these:

- a Mac with Apple silicon and macOS 15 or later
- a 64-bit Windows 10 or 11 PC with an Intel or AMD processor

The same download works on both.

| Tested on | Blender |
|---|---|
| A Mac with Apple silicon | 5.2 |
| A GitHub PC with Windows Server 2025 | 5.2 and 4.2 |

It hasn't been tried on a home Windows 10 or 11 PC yet. If you try it on one, please
[say how it went](https://github.com/olv13rn/raincarve/issues).

1. Download [raincarve.zip](https://github.com/olv13rn/raincarve/releases/latest/download/raincarve.zip). If your
   browser unzips it, download it again with that turned off, because Blender needs the zip itself.
2. In Blender, open Edit > Preferences > Add-ons, choose Install from Disk in the menu at the top right, and pick the zip.

## Use

1. Select a landscape in Object Mode.
2. Press N to open the sidebar, and pick the Raincarve tab.
3. Set the sliders and click **Make It Rain**. Cmd-Z undoes it, or Ctrl-Z on Windows.

![The Raincarve tab, with its three sliders and its button](pictures/panel.png)

| Slider | What it does |
|---|---|
| Rain | How much rain falls. More carves deeper, longer valleys. |
| Strength | How much ground each drop can carry away. |
| Detail | How fine the valleys are. Lower makes them broad and smooth. |

## Limits

- It moves the mesh's own points, so a mesh with few points can't show fine valleys. Subdivide it first.
- If the shape comes from modifiers, such as Displace, use Object > Convert > Mesh first.
- It can't carve a mesh with shape keys.
- Blender freezes while it rains: about 3 seconds for 260,000 points and 11 for a million, on the Mac it was made on.

## Work on it

You need Blood. `./build.sh` makes a `raincarve.zip` for the kind of computer you're on, and `./test.sh` runs every test. The ones for the add-on run in a temporary Blender setup, so yours isn't touched.

GitHub builds the library for both systems and tests the add-on on Windows after every push. Pushing a tag like `v0.2.0`
releases it if everything passed.

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).
