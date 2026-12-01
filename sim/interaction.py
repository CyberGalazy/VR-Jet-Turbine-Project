"""Picking, highlighting, isolate/cutaway, labels, spool spin and keyboard shortcuts."""
from __future__ import annotations

import numpy as np
from ursina import Entity, Text, Vec3, camera, color, lerp, mouse, scene, time

from engine.model import PartEntity
from engine.parts import PARTS, SPOOL_RPM

OUTER_CASINGS = {"inlet_cowl", "fan_case", "core_cowl", "bypass_nozzle"}
SPIN_VISUAL_SCALE = 0.004    # real rpm would just strobe on screen
SELECT_TINT = color.rgb(1.0, 0.85, 0.25)


def _brighten(c, amount):
    return color.rgba(min(1, c[0] + amount), min(1, c[1] + amount), min(1, c[2] + amount), c[3])


class Inspector(Entity):
    def __init__(self, engine, hud, rig, explode, **kwargs):
        super().__init__(**kwargs)
        self.engine, self.hud, self.rig, self.explode = engine, hud, rig, explode
        self.hovered: PartEntity | None = None
        self.selected: PartEntity | None = None
        self.isolated = False
        self.cutaway = False
        self.labels_mode = 'auto'          # auto (when exploded) | on | off
        self.spin_target = 0.0
        self.spin = 0.0

        self.labels = {}
        for i, p in enumerate(engine):
            verts = p.part.meshes()[0].vertices
            # stagger label heights so neighbouring core parts don't overlap
            lift = 0.2 + (0.0 if p.part.group == 'static' and p.part.id != 'ogv' else (i % 2) * 0.35)
            top = Vec3(p.local_center.x, float(verts[:, 1].max()) + lift, p.local_center.z)
            label = Text(p.part.name, parent=engine, billboard=True, scale=4.2, origin=(0, 0),
                         color=color.white, background=True)
            label.background.color = color.rgba(0, 0, 0, 0.55)
            label.home = top
            self.labels[p.part.id] = label

    # ------------------------------------------------------------------ selection
    def select(self, part_id: str | None, focus=True):
        self.selected = self.engine.parts[part_id] if part_id else None
        index = next((i for i, p in enumerate(PARTS) if p.id == part_id), None)
        self.hud.show_part(self.selected.part if self.selected else None, index)
        if self.selected is None and self.isolated:
            self.isolated = False
        self._refresh_visibility()
        self._refresh_colors()
        if focus and self.selected:
            self.focus_selected()

    def focus_selected(self):
        if self.selected:
            world = scene.getRelativePoint(self.engine, self.selected.current_center)
            size = float(np.ptp(self.selected.part.meshes()[0].vertices, axis=0).max())
            self.rig.focus(Vec3(world), distance=max(2.5, size * 2.6))

    def _refresh_visibility(self):
        for p in self.engine:
            visible = True
            if self.isolated and self.selected is not None:
                visible = p is self.selected
            elif self.cutaway and p.part.id in OUTER_CASINGS:
                visible = p is self.selected
            p.enabled = visible
        self.explode._apply()          # rebuild guide lines for the visible set

    def _refresh_colors(self):
        for p in self.engine:
            c = p.base_color
            if p is self.selected:
                c = lerp(c, SELECT_TINT, 0.45)
            elif p is self.hovered:
                c = _brighten(c, 0.22)
            p.color = c

    # ------------------------------------------------------------------ per frame
    def update(self):
        hovered = mouse.hovered_entity if isinstance(mouse.hovered_entity, PartEntity) else None
        if hovered is not self.hovered:
            self.hovered = hovered
            self._refresh_colors()

        # spool spin with a little spool-up / run-down inertia
        self.spin = lerp(self.spin, self.spin_target, min(1, time.dt * 1.2))
        if self.spin > 0.001:
            for p in self.engine:
                if p.part.group in SPOOL_RPM:
                    p.rotation_z += SPOOL_RPM[p.part.group] * 6 * SPIN_VISUAL_SCALE * self.spin * time.dt

        e = self.explode.amount
        show = self.labels_mode == 'on' or (self.labels_mode == 'auto' and e > 0.35)
        for pid, label in self.labels.items():
            part = self.engine.parts[pid]
            label.enabled = show and part.enabled
            if label.enabled:
                label.position = label.home + part.position

        self.hud.set_status(
            f"Mode: {self.rig.mode.upper()}    Explode: {e * 100:3.0f}%    "
            f"Spin: {'ON' if self.spin_target else 'off'}    Cutaway: {'ON' if self.cutaway else 'off'}    "
            f"Isolate: {'ON' if self.isolated else 'off'}    Labels: {self.labels_mode}    (H = help)")

    # ------------------------------------------------------------------ input
    def input(self, key):
        if key == 'left mouse down':
            if self.hovered is not None:
                self.select(self.hovered.part.id, focus=False)
            elif mouse.hovered_entity is None or not mouse.hovered_entity.has_ancestor(camera.ui):
                self.select(None)
        elif key == 'escape':
            if self.rig.mode == 'fly':
                self.rig.toggle_mode()
            else:
                self.select(None)
        elif key == 'x':
            self.explode.toggle()
        elif key == 'c':
            self.cutaway = not self.cutaway
            self._refresh_visibility()
        elif key == 'i' and self.selected is not None:
            self.isolated = not self.isolated
            self._refresh_visibility()
            if self.isolated:
                self.focus_selected()
        elif key == 'f':
            self.focus_selected()
        elif key == 'space':
            self.spin_target = 0.0 if self.spin_target else 1.0
        elif key == 'l':
            self.labels_mode = {'auto': 'on', 'on': 'off', 'off': 'auto'}[self.labels_mode]
        elif key == 'g':
            self.explode.show_guides = not self.explode.show_guides
            self.explode._apply()
        elif key == 'r':
            self.explode.target = 0.0
            self.rig.reset()
        elif key == 'tab':
            self.rig.toggle_mode()
        elif key == 'h':
            self.hud.toggle_help()
