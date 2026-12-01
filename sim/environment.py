"""Hangar surroundings: floor, sky, lights and the engine display stand."""
from __future__ import annotations

from ursina import Entity, Sky, Text, color, scene

from .shaders import ShaderGlobals, metal_shader

ENGINE_HEIGHT = 3.0   # height of the engine axis above the floor


def build_environment():
    Sky(color=color.rgb(0.62, 0.70, 0.80))

    floor = Entity(model='plane', scale=80, texture='white_cube', texture_scale=(80, 80),
                   color=color.rgb(0.42, 0.44, 0.47), shader=metal_shader)
    # painted safety boundary around the display area
    for x, z, sx, sz in ((0, 4.5, 14, 0.15), (0, -4.5, 14, 0.15), (7, 0, 0.15, 9), (-7, 0, 0.15, 9)):
        Entity(model='cube', position=(x, 0.01, z), scale=(sx, 0.02, sz), color=color.rgb(0.95, 0.75, 0.1))

    # display stand: two cradles under the engine
    stand_color = color.rgb(0.25, 0.27, 0.30)
    for x, radius in ((0.25, 1.08), (3.45, 0.47)):
        top = ENGINE_HEIGHT - radius
        Entity(model='cube', position=(x, top / 2, 0), scale=(0.25, top, 0.25),
               color=stand_color, shader=metal_shader)
        Entity(model='cube', position=(x, 0.05, 0), scale=(0.6, 0.1, 1.6), color=stand_color,
               shader=metal_shader)

    sign = Text('HIGH-BYPASS TURBOFAN  -  interactive cutaway', parent=scene, position=(1.8, 0.6, 4.6),
                scale=8, color=color.black, origin=(0, 0), billboard=False)
    sign.rotation_y = 180

    floor.set_shader_input('metallic', 0.0)
    floor.set_shader_input('gloss', 12.0)
    # soft contact shadow under the engine (cheap stand-in for real shadow mapping)
    Entity(model='quad', texture='radial_gradient', color=color.rgba(0, 0, 0, 0.55), rotation_x=90,
           position=(2.1, 0.015, 0.25), scale=(7.5, 3.2))
    ShaderGlobals()
    return floor
