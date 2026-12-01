"""Export the procedural turbofan to a glTF binary (.glb) with one named node per part."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

from .parts import PARTS

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "assets" / "turbofan.glb"

_METALLIC = {"inlet_cowl": 0.2, "fan_case": 0.3, "core_cowl": 0.3, "bypass_nozzle": 0.2}


def build_scene() -> trimesh.Scene:
    scene = trimesh.Scene()
    for part in PARTS:
        mesh_data, _ = part.meshes()
        material = PBRMaterial(
            name=part.id,
            baseColorFactor=np.array([*part.color, 1.0]),
            metallicFactor=_METALLIC.get(part.id, 0.8),
            roughnessFactor=0.35,
            doubleSided=True,
        )
        mesh = trimesh.Trimesh(vertices=mesh_data.vertices, faces=mesh_data.faces, process=False)
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        mesh.metadata["name"] = part.name
        scene.add_geometry(mesh, node_name=part.id, geom_name=part.id)
    return scene


def export_glb(path: Path | str = DEFAULT_PATH) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    build_scene().export(path)
    return path


if __name__ == "__main__":
    out = export_glb()
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KiB)")
