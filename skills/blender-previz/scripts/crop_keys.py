# Turn crop keys into an ffmpeg expression of t for compare_layout.sh (BIAS, BIAS_A, BIAS_B).
# usage: python crop_keys.py "0:0.5 5:0.42 5:0.2 8:0.2 10:0.4"
# Each key is time:position. Position 0 keeps the left / top edge, 1 the right / bottom edge.
# Between keys the crop moves linearly; two keys at the same time make it jump (use that on a cut).
import sys


def expr(keys):
    e = "%.3f" % keys[-1][1]
    for (t0, b0), (t1, b1) in reversed(list(zip(keys, keys[1:]))):
        if t1 - t0 < 1e-6:
            continue
        if abs(b1 - b0) < 1e-6:
            seg = "%.3f" % b0
        else:
            seg = "(%.3f+(%.3f)*(t-%.3f)/%.3f)" % (b0, b1 - b0, t0, t1 - t0)
        e = "if(lt(t\\,%.3f)\\,%s\\,%s)" % (t1, seg, e)
    return e


if __name__ == "__main__":
    keys = [tuple(float(x) for x in k.split(":")) for k in sys.argv[1].split()]
    sys.stdout.write(expr(keys))
