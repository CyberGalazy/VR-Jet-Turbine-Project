"""2D overlay: parts list, info panel, explode slider, status line and help."""
from __future__ import annotations

import re

from ursina import Button, Entity, Quad, Slider, Text, camera, color

HELP = """<yellow>Controls<default>
Left click    select part (click empty space to clear)
Right drag    orbit       Middle drag  pan
Scroll        zoom        W A S D / Q E  move
Tab           fly mode (mouse look, crosshair picks)
X  explode / assemble     Slider  partial explode
C  cutaway (hide casings) I  isolate selected part
F  focus selected         Space  spin spools
L  3D labels   G  guide lines   R  reset view
H  hide this help         Esc  clear / leave fly mode"""

PANEL_COLOR = color.rgba(0.05, 0.07, 0.10, 0.82)
WRAP = 42


def wrap(text: str, width: int = WRAP) -> str:
    """Word-wrap text that may contain <color> tags (tags don't count toward line width)."""
    out = []
    for para in text.split('\n'):
        words, line, line_len = para.split(' '), '', 0
        for w in words:
            visible = len(re.sub(r'<[^>]*>', '', w))
            if line and line_len + 1 + visible > width:
                out.append(line)
                line, line_len = w, visible
            else:
                line = f'{line} {w}' if line else w
                line_len += visible + (1 if line_len else 0)
        out.append(line)
    return '\n'.join(out)


class HUD:
    def __init__(self, parts, on_pick, on_slider):
        Text('JET ENGINE  -  VR Simulation', parent=camera.ui, position=(-0.87, 0.485), scale=1.25,
             color=color.white)

        # ---- parts list (left)
        row_h = 0.034
        top = 0.405
        Entity(parent=camera.ui, model=Quad(radius=0.012, aspect=0.32 / (row_h * len(parts) + 0.06)),
               origin=(-0.5, 0.5), position=(-0.885, top + 0.035), z=1,
               scale=(0.32, row_h * len(parts) + 0.06), color=PANEL_COLOR)
        Text('ENGINE PARTS  (front to rear)', parent=camera.ui, position=(-0.87, top + 0.025), scale=0.75,
             color=color.rgb(1, 0.8, 0.3))
        self.buttons = {}
        for i, p in enumerate(parts):
            b = Button(parent=camera.ui, text=f'{i + 1}.  {p.name}', scale=(0.30, row_h * 0.88),
                       position=(-0.875 + 0.15, top - 0.012 - (i + 0.5) * row_h),
                       color=color.rgba(1, 1, 1, 0.04), highlight_color=color.rgba(1, 1, 1, 0.18),
                       radius=0.2)
            b.text_entity.scale *= 0.62
            b.text_entity.origin = (-0.5, 0)
            b.text_entity.x = -0.44
            b.on_click = (lambda pid=p.id: on_pick(pid))
            swatch = Entity(parent=b, model='quad', scale=(0.025, 0.55), x=-0.485, z=-0.01,
                            color=color.rgb(*p.color))
            self.buttons[p.id] = b

        # ---- info panel (right)
        self.info_bg = Entity(parent=camera.ui, model=Quad(radius=0.012), origin=(-0.5, 0.5),
                              position=(0.47, 0.465), z=1, scale=(0.415, 0.62), color=PANEL_COLOR)
        self.info_title = Text('', parent=camera.ui, position=(0.49, 0.445), scale=1.05,
                               color=color.rgb(1, 0.8, 0.3))
        self.info_body = Text(' ', parent=camera.ui, position=(0.49, 0.395), scale=0.72, line_height=1.15)
        self.show_part(None)

        # ---- explode slider + status (bottom)
        self.slider = Slider(0, 1, default=0, text='Explode', dynamic=True, position=(-0.25, -0.44),
                             scale=1.0)
        self.slider.on_value_changed = lambda: on_slider(self.slider.value)
        self.status = Text('', parent=camera.ui, position=(-0.87, -0.475), scale=0.7,
                           color=color.rgb(0.8, 0.85, 0.9))

        self.help = Text(HELP, parent=camera.ui, position=(0.475, -0.19), scale=0.62, line_height=1.1,
                         background=True)
        self.help.background.color = PANEL_COLOR

    # ------------------------------------------------------------------
    def show_part(self, part, index: int | None = None):
        if part is None:
            self.info_title.text = 'Turbofan engine'
            self.info_body.text = wrap(
                'A high-bypass turbofan works in four steps: '
                '<yellow>suck<default> (fan & inlet), <yellow>squeeze<default> (compressors), '
                '<yellow>bang<default> (combustor) and <yellow>blow<default> (turbines & nozzles).\n\n'
                'Air entering the fan splits in two. Most of it flows around the core through '
                'the bypass duct and makes most of the thrust. The rest is compressed up to ~40x, '
                'mixed with fuel and burned. The hot gas spins the turbines, which drive the '
                'compressors and fan through two concentric shafts (N1 & N2).\n\n'
                'Click a part in the scene or the list to learn about it. '
                'Press <yellow>X<default> to explode the engine.')
            for b in getattr(self, 'buttons', {}).values():
                b.color = color.rgba(1, 1, 1, 0.04)
            return
        self.info_title.text = part.name
        body = part.summary + '\n'
        for key, value in part.details.items():
            body += f'\n<yellow>{key}:<default> {value}\n'
        body += f'\n<gray>Spool: {"stationary" if part.group == "static" else part.group + " (rotating)"}'
        self.info_body.text = wrap(body)
        for pid, b in self.buttons.items():
            b.color = color.rgba(1, 0.8, 0.3, 0.35) if pid == part.id else color.rgba(1, 1, 1, 0.04)

    def set_slider(self, value: float):
        self.slider.value_setter(value, call_on_value_changed=False)

    def set_status(self, text: str):
        self.status.text = text

    def toggle_help(self):
        self.help.enabled = not self.help.enabled
