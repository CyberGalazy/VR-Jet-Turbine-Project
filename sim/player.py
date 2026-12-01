"""Camera rig with two modes:

  Orbit (default) - right-drag to orbit, scroll to zoom, middle-drag to pan,
                    WASD/Q/E moves the orbit centre. Left mouse stays free for picking.
  Fly   (Tab)     - first-person "walk around the exhibit": mouse look, WASD, Q/E down/up,
                    pick parts with the centre crosshair.
"""
from __future__ import annotations

from ursina import Entity, Vec3, camera, clamp, held_keys, lerp, mouse, time, color


class CameraRig(Entity):
    def __init__(self, target=Vec3(0, 0, 0), distance=9.0, yaw=48.0, pitch=12.0, **kwargs):
        super().__init__(**kwargs)
        self.pivot = Entity(position=target, rotation=(pitch, yaw, 0))
        self.home = (Vec3(target), distance, yaw, pitch)
        self.distance = self.target_distance = distance
        self.focus_target = None          # smooth-move destination for the pivot
        self.mode = 'orbit'
        self.move_speed = 3.0
        self.look_sensitivity = 90.0
        self.crosshair = Entity(parent=camera.ui, model='quad', scale=0.008, color=color.white,
                                enabled=False)
        self._attach_orbit()

    # ----------------------------------------------------------------- modes
    def _attach_orbit(self):
        camera.parent = self.pivot
        camera.position = (0, 0, -self.distance)
        camera.rotation = (0, 0, 0)
        mouse.locked = False
        self.crosshair.enabled = False

    def toggle_mode(self):
        if self.mode == 'orbit':
            world_pos, world_rot = camera.world_position, camera.world_rotation
            camera.parent = None
            camera.world_position, camera.rotation = world_pos, world_rot
            mouse.locked = True
            self.crosshair.enabled = True
            self.mode = 'fly'
        else:
            # put the orbit centre a few metres in front of where we are looking
            self.pivot.position = camera.world_position + camera.forward * self.distance
            self.pivot.rotation = (camera.rotation_x, camera.rotation_y, 0)
            self.focus_target = None
            self._attach_orbit()
            self.mode = 'orbit'

    def focus(self, world_point: Vec3, distance: float | None = None):
        if self.mode == 'fly':
            self.toggle_mode()
        self.focus_target = Vec3(world_point)
        if distance:
            self.target_distance = distance

    def reset(self):
        if self.mode == 'fly':
            self.toggle_mode()
        target, distance, yaw, pitch = self.home
        self.focus_target = Vec3(target)
        self.target_distance = distance
        self.pivot.rotation = (pitch, yaw, 0)

    # ----------------------------------------------------------------- per-frame
    def update(self):
        speed = self.move_speed * (3 if held_keys['shift'] else 1) * time.dt
        move = (camera.forward * (held_keys['w'] - held_keys['s'])
                + camera.right * (held_keys['d'] - held_keys['a']))
        move.y = 0 if self.mode == 'orbit' else move.y
        move += Vec3(0, 1, 0) * (held_keys['e'] - held_keys['q'])

        if self.mode == 'fly':
            camera.rotation_y += mouse.velocity[0] * self.look_sensitivity * 2
            camera.rotation_x = clamp(camera.rotation_x - mouse.velocity[1] * self.look_sensitivity * 2, -89, 89)
            camera.position += move * speed
            camera.y = max(camera.y, 0.3)
            return

        if move.length() > 0:
            self.focus_target = None
            self.pivot.position += move * speed
        if mouse.right:
            self.pivot.rotation_y += mouse.velocity[0] * self.look_sensitivity * 2
            self.pivot.rotation_x = clamp(self.pivot.rotation_x - mouse.velocity[1] * self.look_sensitivity * 2,
                                          -85, 85)
        if mouse.middle:
            pan = (camera.right * -mouse.velocity[0] + camera.up * -mouse.velocity[1]) * self.distance * 1.2
            self.pivot.position += pan
            self.focus_target = None
        if self.focus_target is not None:
            self.pivot.position = lerp(self.pivot.position, self.focus_target, min(1, time.dt * 5))
            if (self.pivot.position - self.focus_target).length() < 0.01:
                self.focus_target = None
        self.distance = lerp(self.distance, self.target_distance, min(1, time.dt * 8))
        camera.z = -self.distance

    def input(self, key):
        if self.mode != 'orbit' or mouse.hovered_entity and mouse.hovered_entity.has_ancestor(camera.ui):
            return
        if key == 'scroll up':
            self.target_distance = max(1.0, self.target_distance * 0.88)
        elif key == 'scroll down':
            self.target_distance = min(40.0, self.target_distance * 1.12)
