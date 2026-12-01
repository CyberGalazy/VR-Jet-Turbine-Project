# Jet Engine VR Simulation

An interactive 3D/VR-style simulation of a **high-bypass turbofan jet engine**, written entirely in Python.
Walk or fly around a full-scale engine on a display stand, **explode it into its 16 components**, click any part
to learn what it does, isolate it, cut the casings away, and spin up the two spools.

## Install & run

```bash
pip install -r requirements.txt
python main.py
```

Start the optional arcade flying game with:

```bash
python main.py --fly
```

Options:

| flag | effect |
|---|---|
| `--stereo` | side-by-side stereo for a phone VR viewer (Google Cardboard etc.) |
| `--fly` | start the arcade flight game instead of the engine exhibit |
| `--fullscreen` | fullscreen window |
| `--rebuild-glb` | regenerate `assets/turbofan.glb` |
| `--explode 1 --select hpt --cutaway` | start in a given state |
| `--snapshot out.png` | render, save a screenshot and exit |

## Controls

| input | action |
|---|---|
| Left click | select a part (click empty space to clear) |
| Right drag / scroll / middle drag | orbit / zoom / pan |
| W A S D, Q E (Shift = fast) | move |
| Tab | fly mode: mouse look, crosshair picks parts (Esc to leave) |
| **X** | explode / reassemble (the slider gives partial explode) |
| C | cutaway: hide outer casings |
| I | isolate selected part |
| F | focus camera on selected part |
| Space | spin up / run down the N1 and N2 spools |
| L / G | 3D labels (auto/on/off) / explode guide lines |
| R | reset view and reassemble |
| H | toggle help |

## Arcade flight game

The optional flight mode uses a simple jet model and a chase camera. Fly through the
checkpoint rings in order; the HUD shows progress, speed, and altitude.

| input | action |
|---|---|
| W / S | pitch up / down |
| A / D | bank left / right |
| Q / E | yaw left / right |
| Shift / Ctrl | increase / decrease throttle |
| R | restart the course |

This is an arcade-style visual game, not a realistic flight or aerodynamics simulation.

## The model

All geometry is generated procedurally (`engine/geometry.py`): revolved profiles for the nacelle, casings and
cones, and twisted, cambered airfoils arranged in rings for the fan, compressor and turbine stages. The same
mesh data feeds the renderer and the glTF exporter, so `assets/turbofan.glb` (one named node per part) can be
opened in Blender, Windows 3D Viewer or any web glTF viewer.

Parts, front to rear: inlet cowl, spinner, fan, fan case, outlet guide vanes, LP compressor (booster),
HP compressor, combustion chamber, HP turbine, LP turbine, LP shaft (N1), HP shaft (N2), core cowl,
bypass nozzle / thrust reverser, exhaust nozzle & tail cone, accessory gearbox. Each has a description of its
function, materials, operating conditions and a fun fact (`engine/parts.py`).

## Layout

```
main.py              entry point and CLI flags
engine/geometry.py   procedural mesh primitives (lathe, blades, rings, ...)
engine/parts.py      part catalogue: geometry, colour, spool, explode offset, educational text
engine/glb_export.py writes assets/turbofan.glb via trimesh
engine/model.py      Ursina entities for each part (with picking colliders)
sim/explode.py       exploded-view animation + guide lines
sim/interaction.py   hover/select/isolate/cutaway/labels/spin + keyboard shortcuts
sim/player.py        orbit and fly camera
sim/ui.py            parts list, info panel, slider, help
sim/environment.py   hangar floor, stand, sky
sim/shaders.py       lightweight metal shader
sim/flight.py        optional arcade flight game
```
