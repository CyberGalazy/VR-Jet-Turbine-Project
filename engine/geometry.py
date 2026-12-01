"""Procedural geometry for the turbofan.

Everything is built in an engine-local frame:
    +z  = engine axis, pointing from the intake (z=0) towards the exhaust
    x,y = radial plane (y is up)
Units are metres. Meshes are plain numpy arrays so the same data can feed both
the Ursina renderer and the trimesh GLB exporter.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class MeshData:
    vertices: np.ndarray   # (N, 3) float
    faces: np.ndarray      # (M, 3) int

    @staticmethod
    def empty() -> "MeshData":
        return MeshData(np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64))

    def translated(self, offset) -> "MeshData":
        return MeshData(self.vertices + np.asarray(offset, dtype=float), self.faces.copy())

    def rotated_z(self, angle: float) -> "MeshData":
        c, s = math.cos(angle), math.sin(angle)
        rot = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        return MeshData(self.vertices @ rot.T, self.faces.copy())

    def scaled(self, factors) -> "MeshData":
        return MeshData(self.vertices * np.asarray(factors, dtype=float), self.faces.copy())

    @property
    def center(self) -> np.ndarray:
        if len(self.vertices) == 0:
            return np.zeros(3)
        return (self.vertices.min(axis=0) + self.vertices.max(axis=0)) / 2


def combine(*meshes: MeshData) -> MeshData:
    verts, faces, offset = [], [], 0
    for m in meshes:
        if len(m.vertices) == 0:
            continue
        verts.append(m.vertices)
        faces.append(m.faces + offset)
        offset += len(m.vertices)
    if not verts:
        return MeshData.empty()
    return MeshData(np.vstack(verts), np.vstack(faces))


def vertex_normals(mesh: MeshData) -> np.ndarray:
    """Area-weighted smooth normals (degenerate faces contribute nothing)."""
    v, f = mesh.vertices, mesh.faces
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    normals = np.zeros_like(v)
    for k in range(3):
        np.add.at(normals, f[:, k], fn)
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    length[length == 0] = 1.0
    return normals / length


def double_sided(mesh: MeshData):
    """Duplicate every face with reversed winding so thin shells render from both
    sides and mouse picking works from inside too. Returns (vertices, faces, normals)."""
    n = vertex_normals(mesh)
    count = len(mesh.vertices)
    vertices = np.vstack([mesh.vertices, mesh.vertices])
    faces = np.vstack([mesh.faces, mesh.faces[:, ::-1] + count])
    normals = np.vstack([n, -n])
    return vertices, faces, normals


# --------------------------------------------------------------------------- primitives

def lathe(profile, segments: int = 48, closed_profile: bool = False) -> MeshData:
    """Revolve a 2D profile of (radius, z) points around the z axis.

    Repeat a point in the profile to get a sharp crease at that point.
    """
    prof = np.asarray(profile, dtype=float)
    if closed_profile:
        prof = np.vstack([prof, prof[:1]])
    p = len(prof)
    angles = np.linspace(0.0, 2.0 * math.pi, segments, endpoint=False)
    cos, sin = np.cos(angles), np.sin(angles)
    # vertices laid out ring by ring: index = i * segments + j
    r = prof[:, 0][:, None]
    z = prof[:, 1][:, None]
    verts = np.stack([r * cos, r * sin, np.broadcast_to(z, (p, segments))], axis=-1).reshape(-1, 3)

    faces = []
    for i in range(p - 1):
        for j in range(segments):
            jn = (j + 1) % segments
            a, b = i * segments + j, i * segments + jn
            c, d = (i + 1) * segments + j, (i + 1) * segments + jn
            faces.append((a, c, b))
            faces.append((b, c, d))
    return MeshData(verts, np.asarray(faces, dtype=np.int64))


def tube(r_inner: float, r_outer: float, z0: float, z1: float, segments: int = 48) -> MeshData:
    """Hollow cylinder with square ends (creased)."""
    prof = [
        (r_outer, z0), (r_outer, z0), (r_outer, z1), (r_outer, z1),
        (r_inner, z1), (r_inner, z1), (r_inner, z0), (r_inner, z0),
    ]
    return lathe(prof, segments, closed_profile=True)


def cylinder(radius: float, z0: float, z1: float, segments: int = 32) -> MeshData:
    prof = [(0.0, z0), (radius, z0), (radius, z0), (radius, z1), (radius, z1), (0.0, z1)]
    return lathe(prof, segments)


def box(size, center=(0, 0, 0)) -> MeshData:
    sx, sy, sz = (s / 2 for s in size)
    cx, cy, cz = center
    corners = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    verts, faces = [], []
    for q in quads:  # unshared vertices per face -> flat shading
        base = len(verts)
        verts.extend(corners[list(q)])
        faces += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    return MeshData(np.asarray(verts) + np.asarray(center, dtype=float), np.asarray(faces, dtype=np.int64))


def oriented_cylinder(radius: float, length: float, start, direction, segments: int = 16) -> MeshData:
    """Solid cylinder from `start` along `direction`."""
    base = cylinder(radius, 0.0, length, segments)
    d = np.asarray(direction, dtype=float)
    d /= np.linalg.norm(d)
    z = np.array([0.0, 0.0, 1.0])
    axis = np.cross(z, d)
    s, c = np.linalg.norm(axis), float(np.dot(z, d))
    if s < 1e-9:
        rot = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    else:
        k = axis / s
        kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        rot = np.eye(3) + s * kx + (1 - c) * kx @ kx
    return MeshData(base.vertices @ rot.T + np.asarray(start, dtype=float), base.faces)


def sphere(radius: float, center=(0, 0, 0), segments: int = 16) -> MeshData:
    prof = [(radius * math.sin(t), -radius * math.cos(t)) for t in np.linspace(0, math.pi, segments // 2 + 1)]
    return lathe(prof, segments).translated(center)


# --------------------------------------------------------------------------- blades

def blade(r_hub: float, r_tip: float, z_center: float, chord_hub: float, chord_tip: float,
          stagger_hub: float, stagger_tip: float, thickness: float = 0.08, camber: float = 0.08,
          n_span: int = 8, n_chord: int = 7) -> MeshData:
    """A twisted, cambered airfoil blade standing radially along +x.

    stagger angles (degrees) are measured from the engine axis; the large hub-to-tip
    change is what gives fan blades their characteristic twist.
    """
    s = np.linspace(0.0, 1.0, n_chord)
    s = 0.5 - 0.5 * np.cos(s * math.pi)          # cluster points at leading/trailing edges
    camber_line = camber * 4 * s * (1 - s)
    half_thick = thickness * (1.48 * np.sqrt(s) - 0.63 * s - 1.76 * s**2 + 1.42 * s**3 - 0.5 * s**4) / 2
    half_thick = np.maximum(half_thick, 0.0)
    # closed loop: upper surface LE->TE, lower surface TE->LE (skip duplicate end points)
    upper = np.stack([s, camber_line + half_thick], axis=1)
    lower = np.stack([s, camber_line - half_thick], axis=1)[::-1][1:-1]
    loop = np.vstack([upper, lower])            # (L, 2) in chord units: (axial, tangential)
    L = len(loop)

    verts = []
    for k in range(n_span):
        t = k / (n_span - 1)
        r = r_hub + (r_tip - r_hub) * t
        chord = chord_hub + (chord_tip - chord_hub) * t
        ang = math.radians(stagger_hub + (stagger_tip - stagger_hub) * t)
        a = (loop[:, 0] - 0.5) * chord
        b = loop[:, 1] * chord
        # rotate (axial, tangential) by the stagger angle
        za = a * math.cos(ang) - b * math.sin(ang)
        ta = a * math.sin(ang) + b * math.cos(ang)
        verts.append(np.stack([np.full(L, r), ta, za + z_center], axis=1))
    verts = np.vstack(verts)

    faces = []
    for k in range(n_span - 1):
        for i in range(L):
            i2 = (i + 1) % L
            a, b = k * L + i, k * L + i2
            c, d = (k + 1) * L + i, (k + 1) * L + i2
            faces += [(a, b, c), (b, d, c)]
    # caps
    root_c = len(verts)
    tip_c = root_c + 1
    tip_off = (n_span - 1) * L
    verts = np.vstack([verts, verts[:L].mean(axis=0), verts[tip_off:].mean(axis=0)])
    for i in range(L):
        i2 = (i + 1) % L
        faces.append((root_c, i2, i))
        faces.append((tip_c, tip_off + i, tip_off + i2))
    return MeshData(verts, np.asarray(faces, dtype=np.int64))


def ring_of(mesh: MeshData, count: int, phase: float = 0.0) -> MeshData:
    return combine(*(mesh.rotated_z(phase + 2 * math.pi * i / count) for i in range(count)))


def rotor_stage(r_hub, r_tip, z, chord, count, stagger_hub=35, stagger_tip=55, disk_width=None,
                thickness=0.1, segments=40) -> MeshData:
    """Bladed disk: a ring of blades on a hub rim."""
    disk_width = disk_width or chord * 0.9
    blades = ring_of(blade(r_hub, r_tip, z, chord, chord * 0.9, stagger_hub, stagger_tip,
                           thickness=thickness, n_span=4, n_chord=5), count)
    rim = tube(r_hub * 0.55, r_hub, z - disk_width / 2, z + disk_width / 2, segments)
    return combine(blades, rim)


def annulus_envelope(r_in, r_out, z0, z1, segments=20) -> MeshData:
    """Cheap swept volume used as a low-poly picking collider for rotors."""
    return tube(r_in, r_out, z0, z1, segments)
