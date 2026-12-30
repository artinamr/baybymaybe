"""The save: everything needed to make the person again goes into the farm's folder (film/sims/person), so that it lives in git too. Run it at every natural stop: python gather.py"""
import filecmp
import os
import re
import shutil
import subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "C:/Nerodyn/story-film/person/"
FARM = os.environ.get("FARM", "C:/Nerodyn/wt/farm-day")          # (the working copy it goes into: the person's own branch, farm/day)
OUT = FARM + "/film/sims/person/"
MAKE = """make common view wheel_start nets measure body hand savegrip gripper grip_fit grip_one boots head garments sim details fuller take figure
opt_helm way_check way_fit way_fit2 strip start_lab start_fit fall chain first_step splice bake publish in_place gather cam_table pack_takes""".split()
LOOK = """close_strip open_check fall_near reach_lg kinks arm_way feet_slide motion motion_strip motion_num motion_look speed_plot head_px head_still give_all give_num
joins join_num tremble grip_check reach_check letgo_check cloth_jumps clear_need check_acts check_all sizes seen close crops sheet_of shot_next helm_legs lamp_num legs_num
hand_way ankle_now foot_look away_num closure keys_of strip_jpg same_npz
px_jolts camcorner through inside tall bell cuff_see hang_num waist waist_see crop_big pair mats_try zoom zoom_at asfilm sheet3 table_near petals way_diff steady
weight step_plan set_over keep_walk folds_diff table_deep pass_try pass_scan3 rows
arcs heights sheet_rows sheet_some inside_max same_set same_but before_after left_try left_table left_diff left_reach left_patch one_arm who_jumps""".split()
# the person by day (film/byday.py): the sketch, the ways in, the speeds, the hands on what they touch, the words over the picture
DAY = """base plan views frame outline speed check clear enter jump hand st lampstate scan_way scan3 try_key cam2 pagewords pt words2 hands two crop tx table3 flat flat_card flat_send
thumb_try touchskin cup inside_day seat seat_same wrist wristpic spot blocks dark namefree namelift elbow_try elbow_send posture lampview seatpic rests closer table4 two_rests elbowpic elbow_even elbow_ways crook_where skip skip2 where_sam table7 strip elbow_real headmove sheets3 write_save sweep runs iron iron_same iron_jump sleeve reach foot
lampfold lefthand left_ways scipy_free left_all xray xr2 where_left elbow_lamp seat_lamp crook_ways lamp_steps lamp_jolt lamp_same lamp_poke lamp_poke2 card_poke even_size under sleeve_gap table8 lamp_sheet poke_all poke_test neck_see neck_deep slim_see slim_seen dark_neck""".split()
C = ["cloth.c", "cloth2.dll", "rast.c", "rast.dll", "build.py", "stub/corecrt.h", "stub/malloc.h"]
files = {f + ".py": ROOT + "dev/" + f + ".py" for f in MAKE + LOOK}
files.update({"c/" + f: ROOT + "dev/c/" + f for f in C})
files.update({"day/" + f + ".py": ROOT + "dev/day/" + f + ".py" for f in DAY if os.path.exists(ROOT + "dev/day/" + f + ".py")})
files["day/keysD.txt"], files["day/keysF.txt"] = ROOT + "dev/day/keysD.txt", ROOT + "dev/day/keysF.txt"
files["check_set.sh"] = ROOT + "dev/check_set.sh"
files["strips.sh"] = ROOT + "dev/strips.sh"
files["env.sh"] = ROOT + "dev/env.sh"
files["from_nothing.sh"] = ROOT + "dev/from_nothing.sh"
files["left_all.sh"] = ROOT + "dev/left_all.sh"
# what was looked at and accepted, and the grip that was fitted; the acting as it stands
for a, b in (("kept/moves.npz", "lab/data/person/moves.npz"), ("kept/rig.npz", "lab/data/person/rig.npz"), ("kept/dressed.npz", "work/final/dressed.npz"), ("kept/grip.npz", "work/grip.npz"),
             ("kept/grip_new.npz", "work/grip_new.npz"), ("kept/helm_X.npy", "work/helm_X.npy"), ("kept/start_poses.npz", "work/start_poses.npz")):
    files[a] = ROOT + b
text = lambda f: open(f, encoding="utf-8").read()
if text(ROOT + "lab/person.py") != text(FARM + "/film/person.py"):
    files["lab/person.py"] = ROOT + "lab/person.py"             # (the acting in work, until it is published)
elif os.path.exists(OUT + "lab/person.py"):
    os.remove(OUT + "lab/person.py")
    os.rmdir(OUT + "lab")
# MakeHuman's files (CC0) that body.py reads
D = ROOT + "mpfb/data/"
src = ["3dobjs/base.obj", "rigs/standard/rig.default.json", "rigs/standard/weights.default.json"]
for s in ("female", "male"):
    for y in ("young", "old"):
        src += [f"targets/macrodetails/{r}-{s}-{y}.target.gz" for r in ("african", "asian", "caucasian")]
        for m in ("averagemuscle", "maxmuscle"):
            for w in ("averageweight", "maxweight"):
                src += [f"targets/macrodetails/universal-{s}-{y}-{m}-{w}.target.gz", f"targets/breast/{s}-{y}-{m}-{w}-mincup-averagefirmness.target.gz"]
src += [f"targets/hands/{s}-hand-{k}.target.gz" for s in "lr" for k in ("fingers-diameter-incr", "scale-incr")]
src += ["targets/arms/measure-upperarm-length-incr.target.gz", "targets/arms/measure-lowerarm-length-incr.target.gz", "targets/torso/measure-shoulder-dist-incr.target.gz"]
files.update({"source/" + f: D + f for f in src if os.path.exists(D + f)})
# (whoever owns this machine: their name must not stand in any of it)
own = [os.environ.get("USERNAME", "")] + [subprocess.run(["git", "-C", FARM, "config", k], capture_output=True, text=True).stdout.strip() for k in ("user.name", "user.email")]
own = [re.escape(w) for w in own if len(w) > 2]
NAMES = re.compile(r"\b(" + "|".join(own + [r"[\w.]+@[\w-]+\.(com|co|nz|org|net)"]) + r")\b", re.I)
n = big = 0
for a, b in files.items():
    s = os.path.getsize(b)
    assert s < 5.2e6, (b, s)
    if b.endswith((".py", ".c", ".h", ".sh")):
        t = open(b, encoding="utf-8").read()
        assert not NAMES.search(t), "a name or an address stands in " + b
    big += s
    if not (os.path.exists(OUT + a) and filecmp.cmp(OUT + a, b, shallow=False)):
        os.makedirs(os.path.dirname(OUT + a), exist_ok=True)
        shutil.copyfile(b, OUT + a)
        n += 1
print(len(files), "files,", round(big / 1e6, 1), "MB;", n, "new or changed, in", OUT)
