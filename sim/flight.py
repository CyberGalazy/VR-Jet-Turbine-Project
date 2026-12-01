"""A small arcade flight game built from Ursina primitives."""
from __future__ import annotations

import math

from ursina import Entity, Sky, Text, Vec3, camera, clamp, color, held_keys, lerp, scene, time


class FlightGame(Entity):
    """Fly through a sequence of checkpoints using simple keyboard controls."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Sky(color=color.rgb(0.47, 0.68, 0.88))
        Entity(model='plane', scale=3000, position=(0, -1, 0),
               color=color.rgb(0.10, 0.34, 0.48), texture='white_cube')

        self.plane = Entity(position=(0, 30, 0))
        self._build_aircraft()

        self.pitch = 0.0
        self.heading = 0.0
        self.bank = 0.0
        self.speed = 32.0
        self.throttle = 32.0
        self.checkpoint_index = 0
        self.checkpoints: list[tuple[Vec3, Entity]] = []
        self._build_checkpoints()

        self.score = Text('', parent=camera.ui, position=(-0.86, 0.45), scale=1.1,
                          color=color.white)
        self.instructions = Text(
            'W/S pitch   A/D bank   Q/E yaw   Shift/Ctrl throttle   R restart',
            parent=camera.ui, position=(-0.86, -0.46), scale=0.8, color=color.white)

        camera.parent = scene
        camera.position = self.plane.position + Vec3(0, 5, -15)
        camera.look_at(self.plane.position + self.plane.forward * 12)
        camera.fov = 78

    def _build_aircraft(self):
        """Create a recognizable low-poly jet from simple primitives."""
        body = color.rgb(0.78, 0.82, 0.87)
        dark = color.rgb(0.28, 0.34, 0.40)

        Entity(parent=self.plane, model='sphere', scale=(0.42, 0.40, 2.15),
               position=(0, 0, -0.05), color=body)
        Entity(parent=self.plane, model='sphere', scale=(0.27, 0.28, 0.78),
               position=(0, 0.02, 1.26), color=body)
        Entity(parent=self.plane, model='cube', scale=(5.3, 0.13, 0.85),
               position=(0, -0.02, 0.10), color=body)
        Entity(parent=self.plane, model='cube', scale=(1.75, 0.10, 0.48),
               position=(0, 0.03, -1.48), color=body)
        Entity(parent=self.plane, model='cube', scale=(0.13, 0.92, 0.58),
               position=(0, 0.43, -1.42), color=body)
        Entity(parent=self.plane, model='sphere', scale=(0.34, 0.24, 0.55),
               position=(0, 0.27, 0.49), color=color.rgb(0.18, 0.60, 0.78),
               double_sided=True)

        for side in (-1, 1):
            Entity(parent=self.plane, model='sphere', scale=(0.30, 0.31, 0.88),
                   position=(side * 0.84, -0.18, -0.10), color=dark)
            Entity(parent=self.plane, model='sphere', scale=(0.22, 0.23, 0.22),
                   position=(side * 0.84, -0.18, 0.70), color=color.rgb(0.12, 0.14, 0.17))

    def _build_checkpoints(self):
        route = (
            (0, 31, 105), (15, 40, 195), (30, 29, 285), (12, 23, 375),
            (-10, 36, 465), (-26, 43, 555), (-12, 30, 645), (8, 38, 735),
        )
        for center in route:
            ring = Entity(position=center)
            for segment in range(20):
                angle = 2 * math.pi * segment / 20
                Entity(parent=ring, model='sphere', scale=0.42,
                       position=(math.cos(angle) * 8, math.sin(angle) * 8, 0),
                       color=color.rgb(0.10, 0.90, 1.0), unlit=True)
            self.checkpoints.append((Vec3(*center), ring))
        self._refresh_checkpoint_colors()

    def _refresh_checkpoint_colors(self):
        for i, (_, ring) in enumerate(self.checkpoints):
            if i < self.checkpoint_index:
                shade = color.rgb(0.25, 0.85, 0.38)
            elif i == self.checkpoint_index:
                shade = color.rgb(1.0, 0.72, 0.12)
            else:
                shade = color.rgb(0.10, 0.75, 0.90)
            for segment in ring.children:
                segment.color = shade

    def _reset(self):
        self.plane.position = (0, 30, 0)
        self.pitch = self.heading = self.bank = 0.0
        self.speed = self.throttle = 32.0
        self.checkpoint_index = 0
        self._refresh_checkpoint_colors()

    def input(self, key):
        if key == 'r':
            self._reset()

    def update(self):
        dt = min(time.dt, 0.05)

        pitch_input = held_keys['w'] - held_keys['s']
        bank_input = held_keys['d'] - held_keys['a']
        yaw_input = held_keys['e'] - held_keys['q']
        throttle_input = held_keys['shift'] - held_keys['control']

        self.pitch = clamp(self.pitch + pitch_input * 42 * dt - self.pitch * 0.28 * dt,
                           -38, 38)
        self.bank = clamp(self.bank + bank_input * 85 * dt - self.bank * 0.42 * dt,
                          -65, 65)
        self.heading += (self.bank * 0.45 + yaw_input * 40) * dt
        self.throttle = clamp(self.throttle + throttle_input * 18 * dt, 18, 55)
        self.speed = lerp(self.speed, self.throttle, min(1, dt * 1.5))

        self.plane.rotation = (self.pitch, self.heading, -self.bank)
        self.plane.position += self.plane.forward * self.speed * dt
        self.plane.y = clamp(self.plane.y, 5, 140)

        if self.checkpoint_index < len(self.checkpoints):
            target, _ = self.checkpoints[self.checkpoint_index]
            if (self.plane.position - target).length() < 5.0:
                self.checkpoint_index += 1
                self._refresh_checkpoint_colors()

        camera.position = lerp(camera.position, self.plane.position + self.plane.back * 15
                               + Vec3(0, 5, 0), min(1, dt * 3))
        camera.look_at(self.plane.position + self.plane.forward * 12)

        if self.checkpoint_index == len(self.checkpoints):
            progress = 'Course complete!  Press R to fly again'
        else:
            progress = f'Checkpoint {self.checkpoint_index + 1}/{len(self.checkpoints)}'
        self.score.text = (f'{progress}    Speed: {self.speed:4.0f} m/s    '
                           f'Altitude: {self.plane.y:4.0f} m')
