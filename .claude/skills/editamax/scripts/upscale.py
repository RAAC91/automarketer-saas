"""Run the UpscalerJS ESRGAN-thick (idealo RRDN) tfjs layers model in PyTorch.

usage: upscale.py <model_dir> <in_frames_dir> <out_frames_dir> [--test]
"""
import json, os, sys, glob, time
import numpy as np, torch, torch.nn.functional as F
from PIL import Image

torch.set_num_threads(os.cpu_count())
mdir, src, dst = sys.argv[1:4]
m = json.load(open(os.path.join(mdir, "model.json")))
layers = m["modelTopology"]["model_config"]["config"]["layers"]

# load weights (concatenated shards, float32, in manifest order)
W = {}
for grp in m["weightsManifest"]:
    buf = b"".join(open(os.path.join(mdir, p), "rb").read() for p in grp["paths"])
    off = 0
    for w in grp["weights"]:
        n = int(np.prod(w["shape"]))
        W[w["name"]] = np.frombuffer(buf, np.float32, n, off).reshape(w["shape"])
        off += n * 4

convs = {}
for l in layers:
    if l["class_name"] == "Conv2D":
        n = l["config"]["name"]
        k = [v for key, v in W.items() if key.endswith(n + "/kernel")][0]
        b = [v for key, v in W.items() if key.endswith(n + "/bias")][0]
        convs[n] = (torch.from_numpy(k.transpose(3, 2, 0, 1).copy()),
                    torch.from_numpy(b.copy()), l["config"]["activation"])


last_use = {}
for idx, l in enumerate(layers):
    for i in (l["inbound_nodes"][0] if l["inbound_nodes"] else []):
        last_use[i[0]] = idx


@torch.inference_mode()
def run_tile(x):  # x: 1x3xHxW in [0,1]
    t = {}
    for l in layers:
        c, n = l["class_name"], l["config"]["name"]
        ins = [t[i[0]] for i in l["inbound_nodes"][0]] if l["inbound_nodes"] else []
        if c == "InputLayer":
            y = x
        elif c == "Conv2D":
            k, b, act = convs[n]
            y = F.conv2d(ins[0], k, b, padding=k.shape[-1] // 2)
            if act == "relu":
                y = F.relu(y)
        elif c == "Activation":
            y = F.relu(ins[0]) if l["config"]["activation"] == "relu" else ins[0]
        elif c == "Concatenate":
            y = torch.cat(ins, 1)
        elif c == "Add":
            y = ins[0]
            for z in ins[1:]:
                y = y + z
        elif c == "MultiplyBeta":
            y = ins[0] * l["config"]["beta"]
        elif c == "UpSampling2D":
            y = F.interpolate(ins[0], scale_factor=l["config"]["size"][0], mode="nearest")
        elif c.startswith("PixelShuffle"):
            # tf depth_to_space (DCR) == torch pixel_shuffle on channels_last ordering
            s = l["config"]["scale"]
            N, C, H, Wd = ins[0].shape
            y = ins[0].permute(0, 2, 3, 1).reshape(N, H, Wd, s, s, C // (s * s))
            y = y.permute(0, 5, 1, 3, 2, 4).reshape(N, C // (s * s), H * s, Wd * s)
        else:
            raise RuntimeError(c)
        t[n] = y
        for i in (l["inbound_nodes"][0] if l["inbound_nodes"] else []):
            if last_use.get(i[0]) == layers.index(l):
                t.pop(i[0], None)
    return t[layers[-1]["config"]["name"]]


def run(x, tile=128, pad=12, s=3):
    _, _, H, Wd = x.shape
    out = torch.zeros(1, 3, H * s, Wd * s)
    for y0 in range(0, H, tile):
        for x0 in range(0, Wd, tile):
            y1, x1 = min(y0 + tile, H), min(x0 + tile, Wd)
            py0, px0 = max(y0 - pad, 0), max(x0 - pad, 0)
            py1, px1 = min(y1 + pad, H), min(x1 + pad, Wd)
            r = run_tile(x[:, :, py0:py1, px0:px1])
            out[:, :, y0*s:y1*s, x0*s:x1*s] = r[:, :, (y0-py0)*s:(y0-py0+y1-y0)*s, (x0-px0)*s:(x0-px0+x1-x0)*s]
    return out


os.makedirs(dst, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, "*.png")))
if "--test" in sys.argv:
    files = files[:1]
t0 = time.time()
for i, f in enumerate(files):
    out = os.path.join(dst, os.path.basename(f))
    if os.path.exists(out):
        continue
    a = np.asarray(Image.open(f).convert("RGB"), np.float32) / 255.0
    x = torch.from_numpy(a).permute(2, 0, 1)[None]
    y = run(x)[0].clamp(0, 1).permute(1, 2, 0).numpy()
    Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(out, compress_level=1)
    if i % 10 == 0:
        print(f"{i+1}/{len(files)} {(time.time()-t0)/(i+1):.2f}s/frame", flush=True)
print("done", time.time() - t0)
