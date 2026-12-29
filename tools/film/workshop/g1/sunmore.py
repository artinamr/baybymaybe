import sys, math
sys.path.insert(0, "C:/Nerodyn/story-film/player/g1")
sys.dont_write_bytecode = True
from sunmodel import *
def along(t, low=27.0, soft=4.0, drift=0.0):
    a, b = A - 0.35, B + 0.40
    if not a < t < b: return dir_(50, 38), 1.0, 1.0
    u = 0.5 - 0.5 * math.cos(2 * math.pi * (t - a) / (b - a)); q = s5(t, a, a + 1.0) * (1 - s5(t, b - 1.15, b))
    el = 38 - (38 - low) * u; az = math.degrees(math.asin((0.980 - drift * u) * math.tan(math.radians(el))))
    return dir_(az, el), 1.0 + soft * q, 1 - 0.05 * u
test("the sun lower and lower along the louvres (38 to 27 degrees), nothing sideways", along)
test("the same, a sun of 1 degree", lambda t: along(t, soft=0.0))
test("the same and 0.35 sideways, louvres following", lambda t: along(t, drift=0.35))
test("the same and 0.35 sideways, louvres still", lambda t: along(t, drift=0.35), follow=False)
test("the working copy's swing halved (0.65), louvres still", lambda t: new(t, far=0.65), follow=False)
test("the working copy's swing halved (0.65), louvres following", lambda t: new(t, far=0.65))
for low in (38, 34, 30, 27):
    az = math.degrees(math.asin(0.98 * math.tan(math.radians(low)))); d = dir_(az, low)
    print(f"sun at {low} degrees, {az:.0f} round: the light under the wall's top (z 12) of the front edge of the roof... a louvre's light reaches {(ROOF) * -d[1] / d[2]:.1f} m further back at the floor than at the roof")
