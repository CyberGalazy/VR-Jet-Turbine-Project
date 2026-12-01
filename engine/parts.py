"""Catalogue of turbofan parts: geometry builder, colour, motion group, explode offset
and the educational description shown in the simulator.

Engine-local frame: +z is the engine axis (intake at z=0, exhaust at z~4.3), y is up.
Dimensions are loosely based on a ~1.8 m fan, CFM56/LEAP-class high-bypass turbofan.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .geometry import (MeshData, annulus_envelope, blade, box, combine, cylinder, lathe,
                       oriented_cylinder, ring_of, rotor_stage, sphere, tube)


@dataclass
class Part:
    id: str
    name: str
    color: tuple                       # rgb 0..1
    group: str                         # 'static' | 'N1' (low-pressure spool) | 'N2' (high-pressure spool)
    explode: tuple                     # offset (x, y, z) in engine-local metres when fully exploded
    build: Callable[[], tuple]         # -> (render MeshData, collider MeshData)
    summary: str
    details: dict = field(default_factory=dict)
    _cache: tuple | None = field(default=None, repr=False)

    def meshes(self) -> tuple[MeshData, MeshData]:
        if self._cache is None:
            self._cache = self.build()
        return self._cache


# --------------------------------------------------------------------------- builders

def _inlet_cowl():
    prof = [(0.93, 0.50), (0.94, 0.30), (0.96, 0.14), (0.99, 0.04), (1.02, 0.005), (1.05, 0.0),
            (1.07, 0.02), (1.08, 0.08), (1.08, 0.30), (1.08, 0.50), (1.08, 0.50), (0.93, 0.50)]
    m = lathe(prof, 64, closed_profile=True)
    return m, lathe(prof, 20, closed_profile=True)


def _spinner():
    prof = [(0.31 * math.sin(t * math.pi / 2) ** 0.8, 0.22 + 0.36 * t) for t in np.linspace(0, 1, 14)]
    prof += [(0.31, 0.58), (0.31, 0.58), (0.0, 0.58)]
    m = lathe(prof, 48)
    return m, lathe(prof[::3] + prof[-3:], 16)


def _fan():
    blades = ring_of(blade(0.30, 0.91, 0.68, 0.22, 0.30, 25, 62, thickness=0.07, camber=0.07,
                           n_span=10, n_chord=9), 24)
    hub = tube(0.12, 0.31, 0.56, 0.82, 48)
    return combine(blades, hub), annulus_envelope(0.12, 0.91, 0.55, 0.82)


def _fan_case():
    prof = [(0.93, 0.50), (0.93, 1.90), (0.93, 1.90), (1.06, 1.90), (1.06, 1.90),
            (1.08, 1.50), (1.08, 0.50), (1.08, 0.50)]
    return lathe(prof, 64, closed_profile=True), lathe(prof, 20, closed_profile=True)


def _ogv():
    vanes = ring_of(blade(0.54, 0.94, 1.15, 0.16, 0.18, 8, 8, thickness=0.09, camber=0.12,
                          n_span=3, n_chord=6), 40)
    return vanes, annulus_envelope(0.54, 0.94, 1.06, 1.24)


def _lpc():
    stages = [rotor_stage(0.30, 0.46, z, 0.07, 48, 30, 50) for z in (0.90, 1.00, 1.10)]
    drum = tube(0.26, 0.30, 0.84, 1.15, 40)
    return combine(drum, *stages), annulus_envelope(0.16, 0.46, 0.84, 1.15)


def _hpc():
    zs = np.linspace(1.30, 1.85, 6)
    stages = []
    for i, z in enumerate(zs):
        f = i / (len(zs) - 1)
        stages.append(rotor_stage(0.24 + 0.05 * f, 0.42 - 0.08 * f, z, 0.06, 56, 30, 48))
    drum = combine(lathe([(0.20, 1.24), (0.20, 1.92), (0.20, 1.92), (0.24, 1.92), (0.29, 1.92),
                          (0.24, 1.24), (0.20, 1.24)], 40))
    return combine(drum, *stages), annulus_envelope(0.12, 0.42, 1.24, 1.92)


def _combustor():
    t = np.linspace(0, 2 * math.pi, 28)
    liner = lathe([(0.345 + 0.065 * math.cos(a), 2.15 + 0.19 * math.sin(a)) for a in t], 56)
    nozzles = []
    for k in range(20):
        ang = 2 * math.pi * k / 20
        d = np.array([math.cos(ang), math.sin(ang), 0.0])
        nozzles.append(oriented_cylinder(0.012, 0.13, d * 0.50 + [0, 0, 1.96], -d + [0, 0, 0.25], 8))
        nozzles.append(sphere(0.022, d * 0.375 + [0, 0, 1.985], 8))
    return combine(liner, *nozzles), annulus_envelope(0.26, 0.50, 1.94, 2.35)


def _hpt():
    stages = [rotor_stage(0.27, 0.37, z, 0.075, 60, -38, -52, thickness=0.14) for z in (2.46, 2.57)]
    return combine(*stages), annulus_envelope(0.14, 0.37, 2.41, 2.62)


def _lpt():
    zs = (2.72, 2.86, 3.00, 3.14)
    stages = [rotor_stage(0.27, 0.40 + 0.02 * i, z, 0.09, 70, -35, -55, thickness=0.12)
              for i, z in enumerate(zs)]
    return combine(*stages), annulus_envelope(0.14, 0.46, 2.66, 3.20)


def _lp_shaft():
    m = combine(cylinder(0.055, 0.60, 3.25, 24), tube(0.055, 0.14, 0.60, 0.66, 24),
                tube(0.055, 0.15, 3.10, 3.17, 24))
    return m, cylinder(0.08, 0.60, 3.25, 10)


def _hp_shaft():
    m = combine(tube(0.075, 0.105, 1.22, 2.62, 32), tube(0.105, 0.19, 1.24, 1.30, 32),
                tube(0.105, 0.18, 2.50, 2.55, 32))
    return m, tube(0.07, 0.19, 1.22, 2.62, 10)


def _core_cowl():
    prof = [(0.50, 0.82), (0.55, 1.00), (0.58, 1.40), (0.58, 2.20), (0.54, 2.90), (0.50, 3.25),
            (0.50, 3.25), (0.48, 3.25), (0.48, 3.25), (0.48, 0.90), (0.50, 0.82)]
    return lathe(prof, 56), lathe(prof, 18)


def _bypass_nozzle():
    prof = [(0.93, 1.90), (0.89, 2.40), (0.81, 2.92), (0.83, 2.95), (0.96, 2.45), (1.06, 1.90),
            (1.06, 1.90), (0.93, 1.90)]
    return lathe(prof, 64), lathe(prof, 18)


def _exhaust():
    shell = lathe([(0.50, 3.25), (0.45, 3.60), (0.40, 3.92), (0.40, 3.92), (0.42, 3.92),
                   (0.47, 3.60), (0.52, 3.25), (0.52, 3.25), (0.50, 3.25)], 56)
    cone = lathe([(0.0, 3.20), (0.30, 3.20), (0.30, 3.20), (0.28, 3.55), (0.20, 3.90),
                  (0.10, 4.12), (0.0, 4.25)], 48)
    collider = combine(lathe([(0.50, 3.25), (0.40, 3.92), (0.42, 3.92), (0.52, 3.25)], 16, True),
                       lathe([(0.0, 3.2), (0.3, 3.2), (0.2, 3.9), (0.0, 4.25)], 16))
    return combine(shell, cone), collider


def _gearbox():
    y = -1.22
    body = box((0.62, 0.20, 0.55), (0, y, 1.25))
    pumps = combine(
        oriented_cylinder(0.07, 0.18, (0.22, y - 0.05, 1.10), (0, -1, 0), 16),   # fuel pump
        oriented_cylinder(0.09, 0.22, (-0.18, y - 0.05, 1.30), (0, -1, 0), 16),  # generator (IDG)
        oriented_cylinder(0.06, 0.15, (0.05, y - 0.05, 1.42), (0, -1, 0), 16),   # oil pump
        oriented_cylinder(0.08, 0.12, (0.0, y - 0.05, 1.05), (0, -1, 0), 16),    # starter
        oriented_cylinder(0.03, 0.70, (0.0, y + 0.08, 1.25), (0, 1, 0), 12),     # tower (radial) shaft
    )
    m = combine(body, pumps)
    return m, box((0.65, 0.45, 0.6), (0, y - 0.1, 1.25))


# --------------------------------------------------------------------------- catalogue

PARTS: list[Part] = [
    Part("inlet_cowl", "Inlet Cowl (Nacelle Lip)", (0.86, 0.88, 0.92), "static", (0, 0, -2.9), _inlet_cowl,
         "Shapes and slows the incoming air so it reaches the fan smoothly and evenly.",
         {"Function": "Diffuses free-stream air to about Mach 0.5 at the fan face with minimal distortion, "
                      "at any flight attitude or crosswind.",
          "Material": "Aluminium alloy skins, acoustic honeycomb liners on the inner barrel.",
          "Conditions": "Lip is heated with hot bleed air from the compressor to prevent ice build-up.",
          "Did you know": "The inner acoustic liners absorb a large share of the fan's forward noise."}),
    Part("spinner", "Spinner (Nose Cone)", (0.22, 0.22, 0.25), "N1", (0, 0, -2.0), _spinner,
         "Streamlined cone that guides air into the roots of the fan blades.",
         {"Function": "Smooths flow at the fan hub, where the blades move slowest, and protects the fan disk.",
          "Material": "Composite or aluminium; often has a painted spiral so ground crew can see it turning.",
          "Conditions": "Rotates with the fan (N1 spool); its shape sheds ice and hail.",
          "Did you know": "The white swirl painted on many spinners warns ground crew the engine is running."}),
    Part("fan", "Fan", (0.58, 0.63, 0.70), "N1", (0, 0, -1.35), _fan,
         "The large front fan that produces most of the thrust in a high-bypass turbofan.",
         {"Function": "Accelerates a huge mass of air. Most of it bypasses the core and gives roughly "
                      "75-85% of total thrust.",
          "Material": "Titanium, or carbon-fibre composite with titanium leading edges.",
          "Conditions": "~5,000 rpm at take-off; blade tips move faster than sound (~Mach 1.4).",
          "Did you know": "The bypass ratio (bypass air : core air) is 5:1 on older engines and over 11:1 on the newest."}),
    Part("fan_case", "Fan Case (Containment Case)", (0.76, 0.78, 0.83), "static", (0, 2.7, 0.0), _fan_case,
         "Strong casing around the fan that must contain a broken blade.",
         {"Function": "Forms the outer wall of the fan duct and must hold in a blade released at full power "
                      "(the certification 'fan-blade-off' test).",
          "Material": "Aluminium or composite wrapped with Kevlar, with abradable rub strips over the blade tips.",
          "Conditions": "Carries large loads from the inlet, thrust reverser and engine mounts.",
          "Did you know": "The blade-off test is performed with an explosive bolt that releases a blade at full speed."}),
    Part("ogv", "Outlet Guide Vanes (Bypass Stators)", (0.60, 0.62, 0.67), "static", (0, 0, -0.6), _ogv,
         "Fixed vanes behind the fan that straighten the swirling bypass air.",
         {"Function": "Remove the swirl the fan adds and turn it into straight axial flow, recovering thrust.",
          "Material": "Aluminium or composite; in some engines they are also structural struts.",
          "Conditions": "Stationary; they sit in cold bypass air (near ambient temperature).",
          "Did you know": "Their number and spacing relative to the fan blades is chosen to reduce tonal noise."}),
    Part("lpc", "Low-Pressure Compressor (Booster)", (0.42, 0.60, 0.78), "N1", (0, 0, 0.42), _lpc,
         "First compression of the core air, turning at fan speed.",
         {"Function": "3-4 stages that raise core-air pressure by about 1.5-2x before the HP compressor.",
          "Material": "Titanium alloy blades and drum.",
          "Conditions": "On the low-pressure (N1) spool, so it turns at the same speed as the fan.",
          "Did you know": "Bleed valves after the booster dump air at low power so the compressor does not stall."}),
    Part("hpc", "High-Pressure Compressor", (0.33, 0.48, 0.80), "N2", (0, 0, 0.95), _hpc,
         "Many stages that squeeze the core air to very high pressure before combustion.",
         {"Function": "9-14 stages, each pairing a rotor and a stator. Overall pressure ratio reaches 30-50:1.",
          "Material": "Titanium at the front, nickel superalloys at the hot rear stages.",
          "Conditions": "~15,000 rpm on the N2 spool; exit air reaches ~600 °C purely from compression.",
          "Did you know": "Variable stator vanes at the front twist automatically to keep the airflow angle right."}),
    Part("combustor", "Combustion Chamber", (0.90, 0.52, 0.24), "static", (0, 0, 1.4), _combustor,
         "Annular chamber where fuel is sprayed in and burned continuously.",
         {"Function": "About 20 fuel nozzles atomise kerosene into the compressed air; the burning mixture "
                      "adds energy at nearly constant pressure.",
          "Material": "Nickel/cobalt superalloy liner with ceramic thermal-barrier coating.",
          "Conditions": "Flame core reaches ~2,000 °C; the liner survives thanks to films of cooling air.",
          "Did you know": "Only about a third of the core air takes part in burning; the rest cools and dilutes the gas."}),
    Part("hpt", "High-Pressure Turbine", (0.82, 0.34, 0.20), "N2", (0, 0, 1.95), _hpt,
         "Hottest rotating part: extracts energy from the gas to drive the HP compressor.",
         {"Function": "1-2 stages that expand the hot gas and drive the HP compressor through the HP shaft.",
          "Material": "Single-crystal nickel superalloy blades with internal cooling channels and film-cooling holes.",
          "Conditions": "Gas at 1,400-1,700 °C, above the metal's melting point; same speed as the HPC.",
          "Did you know": "Each tiny blade can extract hundreds of horsepower while glowing hot."}),
    Part("lpt", "Low-Pressure Turbine", (0.72, 0.52, 0.30), "N1", (0, 0, 2.45), _lpt,
         "Several larger stages that drive the fan and booster through the LP shaft.",
         {"Function": "4-7 stages extract the remaining useful energy to turn the fan and booster.",
          "Material": "Nickel superalloys; newer engines use lightweight titanium-aluminide blades.",
          "Conditions": "~800-900 °C gas, turning at fan speed (N1).",
          "Did you know": "Geared turbofans add a gearbox so the LPT can spin fast while the fan turns slowly."}),
    Part("lp_shaft", "Low-Pressure Shaft (N1)", (0.30, 0.75, 0.42), "N1", (0, -1.45, 1.1), _lp_shaft,
         "Long inner shaft linking the LP turbine to the fan and booster.",
         {"Function": "Carries the LPT's torque forward to the fan; it runs inside the hollow HP shaft.",
          "Material": "High-strength steel or nickel alloy.",
          "Conditions": "Long, thin and highly loaded in torque. It turns at N1 speed.",
          "Did you know": "The two concentric shafts often rotate in opposite directions to cut gyroscopic loads."}),
    Part("hp_shaft", "High-Pressure Shaft (N2)", (0.88, 0.76, 0.25), "N2", (0, -0.95, 1.3), _hp_shaft,
         "Hollow shaft linking the HP turbine to the HP compressor.",
         {"Function": "Two-spool design: lets the HP spool run fast while the LP spool runs slower; each is "
                      "near its own best speed.",
          "Material": "Nickel or titanium alloy tube.",
          "Conditions": "~15,000 rpm; also drives the accessory gearbox via a radial (tower) shaft.",
          "Did you know": "The starter turns this spool to start the engine; the fan follows by airflow alone."}),
    Part("core_cowl", "Core Cowl", (0.70, 0.72, 0.76), "static", (0, 1.75, 2.0), _core_cowl,
         "Fairing around the engine core that forms the inner wall of the bypass duct.",
         {"Function": "Keeps the bypass stream smooth and protects the core and its plumbing.",
          "Material": "Composite or aluminium panels with fire seals; hinged for maintenance access.",
          "Conditions": "Separates cold bypass air outside from the hot core zone inside.",
          "Did you know": "It hides the fuel lines, sensors and wiring harnesses that wrap around the core."}),
    Part("bypass_nozzle", "Bypass Nozzle / Thrust Reverser", (0.80, 0.82, 0.87), "static", (0, 2.7, 3.5),
         _bypass_nozzle,
         "Rear of the nacelle; accelerates bypass air, and reverses it on landing.",
         {"Function": "Converging nozzle for the cold fan stream. On landing a sleeve slides back and blocker "
                      "doors send the air forward through cascades.",
          "Material": "Composite and titanium; actuated hydraulically or electrically.",
          "Conditions": "Reverse thrust is used only on the ground, to help slow the aircraft.",
          "Did you know": "Reverse thrust can deliver up to about half of the forward thrust as braking force."}),
    Part("exhaust", "Exhaust Nozzle & Tail Cone", (0.40, 0.38, 0.42), "static", (0, 0, 2.95), _exhaust,
         "Accelerates the hot core gas out of the engine; the cone smooths the flow.",
         {"Function": "Converts the remaining gas pressure into velocity (thrust); the tail plug guides the "
                      "flow and reduces noise.",
          "Material": "Nickel alloy or ceramic-matrix composite (newer designs).",
          "Conditions": "Exhaust gas leaves at ~500-600 °C.",
          "Did you know": "Saw-tooth 'chevron' edges on some nozzles mix the jets gently and cut noise."}),
    Part("gearbox", "Accessory Gearbox", (0.36, 0.42, 0.36), "static", (0, -0.85, 0.0), _gearbox,
         "Drives the engine's and aircraft's accessories from the HP spool.",
         {"Function": "Powers the fuel pump, oil pumps, hydraulic pump and electrical generator (IDG); the "
                      "starter also connects here.",
          "Material": "Aluminium or magnesium housing with steel gears.",
          "Conditions": "Driven by the HP spool through a radial tower shaft and angle gearbox.",
          "Did you know": "On start-up, an air turbine starter spins the HP spool through this gearbox."}),
]

PARTS_BY_ID = {p.id: p for p in PARTS}

# Operating speeds (rpm at take-off), used for the visual spin animation.
SPOOL_RPM = {"N1": 5000.0, "N2": 15000.0}
