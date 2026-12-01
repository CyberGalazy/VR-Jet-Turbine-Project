"""Exploded-view animation: moves each part along its own offset vector."""
from __future__ import annotations

from ursina import Entity, Mesh, color, time


def smoothstep(t: float) -> float:
    return t * t * (3 - 2 * t)


class ExplodeController(Entity):
    """`amount` is the raw 0..1 progress; parts use an eased version of it.

    toggle() animates to fully exploded / assembled; set_amount() jumps (used by the slider).
    """

    def __init__(self, engine, duration: float = 1.6, on_change=None, **kwargs):
        super().__init__(**kwargs)
        self.engine = engine
        self.duration = duration
        self.amount = 0.0
        self.target = 0.0
        self.on_change = on_change
        self.show_guides = True
        # thin lines from each part's home position to where it is now
        self.guides = Entity(parent=engine, model=Mesh(vertices=[], mode='line', thickness=2),
                             color=color.rgba(1, 0.85, 0.2, 0.8), unlit=True)
        self._apply()

    @property
    def exploded(self) -> bool:
        return self.target > 0.5

    def toggle(self):
        self.target = 0.0 if self.exploded else 1.0

    def set_amount(self, value: float):
        self.amount = self.target = max(0.0, min(1.0, value))
        self._apply()

    def update(self):
        if self.amount == self.target:
            return
        step = time.dt / self.duration
        if self.amount < self.target:
            self.amount = min(self.target, self.amount + step)
        else:
            self.amount = max(self.target, self.amount - step)
        self._apply()

    def _apply(self):
        e = smoothstep(self.amount)
        verts = []
        for part in self.engine:
            part.position = part.explode_offset * e
            if e > 0.01 and part.enabled:
                verts += [part.local_center, part.current_center]
        self.guides.enabled = bool(verts) and self.show_guides
        if self.guides.enabled:
            self.guides.model.vertices = verts
            self.guides.model.triangles = [(i, i + 1) for i in range(0, len(verts), 2)]
            self.guides.model.generate()
        if self.on_change:
            self.on_change(self.amount)
