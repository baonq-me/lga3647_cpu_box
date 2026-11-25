"""Flatten Bambu Studio system presets (resolve 'inherits' and 'include') so the CLI can load them."""
import json, glob, os, sys
P = "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"
def index(kind):
    out = {}
    for f in glob.glob(f"{P}/{kind}/*.json"):
        try: d = json.load(open(f))
        except Exception: continue
        out[d.get("name", os.path.basename(f)[:-5])] = d
    return out
def resolve(idx, name):
    d = idx[name]; base = resolve(idx, d["inherits"]) if d.get("inherits") else {}
    for inc in d.get("include", []) or []:
        base.update({k: v for k, v in resolve(idx, inc).items() if k not in ("name", "type", "from", "instantiation", "setting_id", "inherits", "include")})
    base.update({k: v for k, v in d.items() if k not in ("inherits", "include")})
    return base
if __name__ == "__main__":
    for kind, name in (("machine", "Bambu Lab X2D 0.4 nozzle"), ("process", "0.20mm Standard @BBL X2D"), ("filament", "Generic PETG @BBL X2D 0.4 nozzle"), ("filament", "Bambu PETG HF @BBL X2D 0.4 nozzle")):
        d = resolve(index(kind), name); json.dump(d, open(f"flat_{kind}_{name.replace(' ', '_').replace('@', '')}.json", "w"), indent=1)
        print(kind, name, len(d), "keys")
        show = dict(machine=("printer_model", "printable_height", "nozzle_diameter", "machine_max_speed_x", "default_bed_type", "support_chamber_temp_control", "printer_structure"),
                    process=("layer_height", "initial_layer_print_height", "wall_loops", "top_shell_layers", "bottom_shell_layers", "sparse_infill_density", "sparse_infill_pattern", "outer_wall_speed", "inner_wall_speed", "sparse_infill_speed", "initial_layer_speed", "brim_type", "enable_support", "seam_position", "wall_generator", "enable_prime_tower", "elefant_foot_compensation", "top_shell_thickness", "bottom_shell_thickness", "wall_sequence", "bridge_speed", "default_acceleration", "outer_wall_acceleration"),
                    filament=("filament_type", "nozzle_temperature", "nozzle_temperature_initial_layer", "textured_plate_temp", "textured_plate_temp_initial_layer", "hot_plate_temp", "eng_plate_temp", "cool_plate_temp", "supertack_plate_temp", "filament_max_volumetric_speed", "filament_flow_ratio", "fan_min_speed", "fan_max_speed", "fan_cooling_layer_time", "slow_down_layer_time", "close_fan_the_first_x_layers", "overhang_fan_speed", "filament_density", "chamber_temperatures", "temperature_vitrification", "nozzle_temperature_range_low", "nozzle_temperature_range_high", "filament_retraction_length", "filament_extruder_variant", "activate_air_filtration", "filament_vendor"))[kind]
        for k in show: print("   ", k, "=", str(d.get(k))[:130])
