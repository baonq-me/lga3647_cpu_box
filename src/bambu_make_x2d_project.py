"""Build a Bambu Studio project (.3mf) for the Bambu Lab X2D, 0.4 mm nozzle, PETG, with Bambu Studio's command line.
usage: bambu_make_x2d_project.py MODEL.stl OUT.3mf   (macOS paths; writes the flattened presets to the current directory)"""
import json, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bambu_flatten_presets as F
B = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
STL, OUT = sys.argv[1], sys.argv[2]
mach = F.resolve(F.index("machine"), "Bambu Lab X2D 0.4 nozzle")
proc = F.resolve(F.index("process"), "0.20mm Standard @BBL X2D")
fil = F.resolve(F.index("filament"), "Generic PETG @BBL X2D 0.4 nozzle")
OVR = {"wall_loops": "4",                      # 1.7 mm solid walls; the 1.6 mm dividers print as pure perimeters
       "top_shell_layers": "5", "bottom_shell_layers": "5",    # 1.0 mm solid skins on the 3 mm floor
       "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",   # no self-crossing lines (PETG strings/blobs on crossings)
       "enable_support": "0", "brim_type": "no_brim", "enable_prime_tower": "0"}
proc.update(OVR)
mach["extruder_nozzle_stats"] = ["Standard#1", "Standard#1"]     # one standard 0.4 nozzle on each extruder, as Bambu Studio saves it
json.dump(mach, open("x2d_machine.json", "w"), indent=1); json.dump(proc, open("x2d_process.json", "w"), indent=1); json.dump(fil, open("x2d_filament.json", "w"), indent=1)
def run(args):
    r = subprocess.run([B, "--debug", "2"] + args, capture_output=True, text=True, timeout=900)
    print("exit", r.returncode, (r.stdout + r.stderr)[-600:]); return r.returncode
rc = run(["--curr-bed-type", "Textured PEI Plate", "--load-settings", "x2d_machine.json;x2d_process.json", "--load-filaments", "x2d_filament.json", "--arrange", "1", "--export-3mf", os.path.abspath(OUT), STL])
json.dump(OVR, open("x2d_overrides.json", "w"))
