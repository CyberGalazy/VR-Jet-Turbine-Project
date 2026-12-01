"""Turn the procedural part meshes into Ursina entities."""
from __future__ import annotations

from ursina import Entity, Mesh, MeshCollider, Vec3, color

from sim.shaders import metal_shader

from .geometry import double_sided
from .parts import PARTS, Part

PAINTED = {"inlet_cowl", "fan_case", "core_cowl", "bypass_nozzle", "spinner"}


def _to_mesh(mesh_data) -> Mesh:
    v, f, n = double_sided(mesh_data)
    return Mesh(vertices=v.tolist(), triangles=f.tolist(), normals=n.tolist())


class PartEntity(Entity):
    """One engine part. Its origin stays on the engine axis, so spinning a rotor is just
    rotation_z, and exploding it is just moving `position`."""

    def __init__(self, part: Part, **kwargs):
        render, collider = part.meshes()
        self.part = part
        self.base_color = color.rgb(*part.color)
        self.local_center = Vec3(*render.center)       # assembled centre, engine-local
        self.explode_offset = Vec3(*part.explode)
        super().__init__(model=_to_mesh(render), color=self.base_color,
                         shader=metal_shader, **kwargs)
        if part.id in PAINTED:
            self.set_shader_input('metallic', 0.15)
            self.set_shader_input('gloss', 24.0)
        self.collider = MeshCollider(self, mesh=_to_mesh(collider))

    @property
    def current_center(self) -> Vec3:
        """Centre of the part in engine-local space, including explode offset."""
        return self.position + self.local_center


class EngineModel(Entity):
    """Root entity holding every part. Engine axis runs along world +x."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.parts: dict[str, PartEntity] = {}
        for part in PARTS:
            self.parts[part.id] = PartEntity(part, parent=self)

    def __iter__(self):
        return iter(self.parts.values())
