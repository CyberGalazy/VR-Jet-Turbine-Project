"""Jet Engine VR Simulation - interactive, explodable high-bypass turbofan.

    python main.py                 normal desktop window
    python main.py --stereo        side-by-side stereo for a phone VR viewer (Cardboard)
    python main.py --rebuild-glb   regenerate assets/turbofan.glb before starting
"""
from __future__ import annotations

import argparse
import sys

from engine.glb_export import DEFAULT_PATH, export_glb


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--stereo', action='store_true', help='side-by-side stereo rendering')
    ap.add_argument('--fly', action='store_true', help='start the arcade flight game')
    ap.add_argument('--rebuild-glb', action='store_true', help='re-export assets/turbofan.glb')
    ap.add_argument('--fullscreen', action='store_true')
    # automation helpers (used for testing / screenshots)
    ap.add_argument('--explode', type=float, default=0.0, help='start with this explode amount (0-1)')
    ap.add_argument('--select', help='part id to select at start, e.g. hpt')
    ap.add_argument('--cutaway', action='store_true', help='start with the outer casings hidden')
    ap.add_argument('--snapshot', help='render a few frames, save a screenshot to this path and exit')
    return ap.parse_args()


def main():
    args = parse_args()

    if args.rebuild_glb or not DEFAULT_PATH.exists():
        print(f'Exporting {export_glb()}')

    if args.stereo:
        from panda3d.core import loadPrcFileData
        loadPrcFileData('', 'side-by-side-stereo 1')

    from ursina import Ursina, Vec3, application, camera, invoke, window

    app = Ursina(title='Jet Flight Game' if args.fly else 'Jet Engine VR Simulation',
                 size=(1600, 900), borderless=False,
                 fullscreen=args.fullscreen, development_mode=False)
    window.fps_counter.enabled = False
    window.exit_button.enabled = False
    camera.fov = 70

    if args.fly:
        from sim.flight import FlightGame
        FlightGame()
    else:
        from engine.model import EngineModel
        from engine.parts import PARTS
        from sim.environment import ENGINE_HEIGHT, build_environment
        from sim.explode import ExplodeController
        from sim.interaction import Inspector
        from sim.player import CameraRig
        from sim.ui import HUD

        build_environment()
        # engine axis along world +x, intake at x=0
        engine = EngineModel(position=(0, ENGINE_HEIGHT, 0), rotation_y=90)
        rig = CameraRig(target=Vec3(2.1, ENGINE_HEIGHT - 0.2, 0), distance=8.5, yaw=48, pitch=12)

        hud_ref = {}
        explode = ExplodeController(engine, on_change=lambda v: hud_ref['hud'].set_slider(v)
                                    if 'hud' in hud_ref else None)
        inspector_ref = {}
        hud = HUD(PARTS, on_pick=lambda pid: inspector_ref['i'].select(pid),
                  on_slider=explode.set_amount)
        hud_ref['hud'] = hud
        inspector = Inspector(engine, hud, rig, explode)
        inspector_ref['i'] = inspector

        if args.stereo:
            # each eye gets half the window width; also keep the view uncluttered for a phone viewer
            camera.lens.setAspectRatio(window.aspect_ratio / 2)
            camera.lens.setInterocularDistance(0.065)
            camera.lens.setConvergenceDistance(8.0)
            hud.toggle_help()

        if args.explode:
            explode.set_amount(args.explode)
            if args.explode >= 0.5:
                rig.home = (Vec3(2.1, ENGINE_HEIGHT, 0), 12.5, 20, 10)
                rig.reset()
        if args.cutaway:
            inspector.cutaway = True
            inspector._refresh_visibility()
        if args.select:
            inspector.select(args.select, focus=False)

    if args.snapshot:
        from panda3d.core import Filename

        def snap():
            app.graphicsEngine.renderFrame()
            app.win.saveScreenshot(Filename.fromOsSpecific(args.snapshot))
            print(f'saved {args.snapshot}')
            application.quit()
        invoke(snap, delay=2.5)

    app.run()


if __name__ == '__main__':
    sys.exit(main())
