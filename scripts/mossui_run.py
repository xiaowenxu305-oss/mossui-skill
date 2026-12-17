#!/usr/bin/env python3
"""mossui_run.py - one-command MOSS-Image-Base text-to-image via local mossui ComfyUI.

Defaults (validated on RTX 5070, 2026-12-17):
  width=1920 height=1088 steps=50 cfg=3.0 sampler=euler scheduler=sgm_uniform
  SLG layer 22 (0 -> 1.0)  ->  ~209 s  ->  50 steps at ~2 MP

Typical use:
  python mossui_run.py --prompt "your prompt" --seed 123 --out D:/ds/outputs/x.png
  python mossui_run.py --prompt-file prompt.txt --crop 1920x1080 --out D:/ds/outputs/x.png

Only stdlib is needed, except --crop which needs Pillow (present in the mossui venv Python).
Logs go to stderr; the final stdout is one line of JSON.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import struct
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_URL = os.environ.get("MOSS_URL", "http://127.0.0.1:8189").rstrip("/")
DEFAULT_OUTPUT_DIR = Path(os.environ.get("MOSS_OUTPUT_DIR", "D:/mossui/ComfyUI/output"))
DEFAULT_NEG = "nsfw, worst quality, bad anatomy, watermark, jpeg artifact"
CLIENT_ID = "dsh-mossui-skill"


def png_size(p: Path):
    with open(p, "rb") as f:
        head = f.read(24)
    if head[:8] != bytes([137, 80, 78, 71, 13, 10, 26, 10]):
        return None
    return struct.unpack(">II", head[16:24])


def http_json(url: str, payload=None, timeout: float = 30.0):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def build_graph(prompt: str, negative: str, args, seed: int) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {
            "unet_name": "moss_image_base_bf16.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "SkipLayerGuidanceDiTSimple", "inputs": {
            "double_layers": "", "single_layers": "22",
            "start_percent": 0.0, "end_percent": args.slg_end, "model": ["1", 0]}},
        "3": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": "qwen3.5_9b_int8_convrot.safetensors", "type": "moss_image", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["3", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["3", 0]}},
        "7": {"class_type": "EmptyFlux2LatentImage", "inputs": {
            "width": args.width, "height": args.height, "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": args.steps, "cfg": args.cfg,
            "sampler_name": args.sampler, "scheduler": args.scheduler, "denoise": 1.0,
            "model": ["2", 0], "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"filename_prefix": args.prefix, "images": ["9", 0]}},
    }


def parse_crop(text: str):
    try:
        a, b = text.lower().split("x")
        cw, ch = int(a), int(b)
        if cw <= 0 or ch <= 0:
            raise ValueError
        return cw, ch
    except Exception:
        raise SystemExit("--crop must look like 1920x1080 (got %r)" % text)


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="mossui (ComfyUI + MOSS-Image-Base) text-to-image one-shot", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--prompt", help="positive prompt text (English recommended)")
    src.add_argument("--prompt-file", type=Path, help="UTF-8 text file with the prompt")
    ap.add_argument("--negative", default=DEFAULT_NEG, help="negative prompt (default: recommended safety/quality tags)")
    ap.add_argument("--width", type=int, default=1920, help="multiple of 16 (default 1920)")
    ap.add_argument("--height", type=int, default=1088, help="multiple of 16 (default 1088); 1080 is NOT a multiple of 16")
    ap.add_argument("--steps", type=int, default=50, help="default 50 (best); 25 is a fast preview")
    ap.add_argument("--cfg", type=float, default=3.0, help="default 3.0")
    ap.add_argument("--sampler", default="euler", help="default euler")
    ap.add_argument("--scheduler", default="sgm_uniform", help="default sgm_uniform")
    ap.add_argument("--slg-end", type=float, default=1.0, help="SLG end_percent (template fast setting: 0.5 with 25 steps)")
    ap.add_argument("--seed", type=int, default=None, help="fixed seed; omitted = random, reported in result")
    ap.add_argument("--prefix", default="mossui", help="SaveImage filename_prefix (default mossui)")
    ap.add_argument("--out", type=Path, default=None, help="final path to copy/crop to (default: ./mossui_<seed>.png)")
    ap.add_argument("--crop", default=None, help="center crop WxH after generation, e.g. 1920x1080 (uses Pillow)")
    ap.add_argument("--timeout", type=float, default=1200.0, help="max seconds to wait (default 1200)")
    ap.add_argument("--poll", type=float, default=5.0, help="poll interval seconds (default 5)")
    ap.add_argument("--url", default=DEFAULT_URL, help="mossui base URL (default http://127.0.0.1:8189)")
    ap.add_argument("--dry-run", action="store_true", help="print the API payload instead of submitting")
    args = ap.parse_args(argv)

    if args.width % 16 or args.height % 16:
        print("ERROR: width/height must be multiples of 16. For 16:9 1080p use --width 1920 --height 1088 --crop 1920x1080", file=sys.stderr)
        return 2
    if args.width <= 0 or args.height <= 0 or args.width > 16384 or args.height > 16384:
        print("ERROR: width/height out of range", file=sys.stderr)
        return 2
    prompt = args.prompt if args.prompt is not None else args.prompt_file.read_text(encoding="utf-8-sig").strip()
    if not prompt:
        print("ERROR: empty prompt", file=sys.stderr)
        return 2
    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(0, 2**32)
    payload = {"prompt": build_graph(prompt, args.negative, args, seed), "client_id": CLIENT_ID}

    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    base = args.url.rstrip("/")
    t0 = time.time()
    try:
        ans = http_json(base + "/prompt", payload, timeout=90)
    except urllib.error.HTTPError as e:
        print("ERROR HTTP %s from /prompt:" % e.code, file=sys.stderr)
        print(e.read().decode("utf-8", "replace")[:4000], file=sys.stderr)
        return 2
    except Exception as e:
        print("ERROR submitting to %s/prompt: %r" % (base, e), file=sys.stderr)
        print("Is mossui running? Expected ComfyUI at 127.0.0.1:8189 (mossui), NOT 8188.", file=sys.stderr)
        return 2
    pid = ans.get("prompt_id")
    if not pid:
        print("ERROR: no prompt_id in response: " + json.dumps(ans)[:1000], file=sys.stderr)
        return 2
    if ans.get("node_errors"):
        print("node_errors: " + json.dumps(ans["node_errors"], ensure_ascii=False)[:2000], file=sys.stderr)
    print("[mossui] queued %s  seed=%s  %dx%d  steps=%d cfg=%s %s/%s" % (
        pid, seed, args.width, args.height, args.steps, args.cfg, args.sampler, args.scheduler), file=sys.stderr, flush=True)

    entry = None
    deadline = t0 + args.timeout
    last_note = 0.0
    while time.time() < deadline:
        time.sleep(min(max(args.poll, 0.5), max(0.1, deadline - time.time())))
        try:
            h = http_json(base + "/history/" + pid, timeout=30)
        except Exception as e:
            print("[mossui] history poll hiccup: %r" % (e,), file=sys.stderr, flush=True)
            continue
        if pid in h:
            entry = h[pid]
            st = entry.get("status") or {}
            if st.get("status_str") == "error":
                print("ERROR: workflow failed. status messages (tail):", file=sys.stderr)
                msgs = st.get("messages") or []
                print(json.dumps(msgs[-6:], ensure_ascii=False)[:3000], file=sys.stderr)
                return 3
            outs = entry.get("outputs") or {}
            has_img = any(isinstance(v, dict) and v.get("images") for v in outs.values())
            if has_img:
                break
        el = time.time() - t0
        if el - last_note >= 30:
            last_note = el
            print("[mossui] still generating ... %.0fs" % el, file=sys.stderr, flush=True)
    else:
        print("ERROR: timed out after %ss waiting for %s" % (args.timeout, pid), file=sys.stderr)
        return 4

    imgs = None
    for v in (entry.get("outputs") or {}).values():
        if isinstance(v, dict) and v.get("images"):
            imgs = v["images"]
            break
    if not imgs:
        print("ERROR: finished but no images in outputs", file=sys.stderr)
        return 5
    info = next((i for i in imgs if i.get("type", "output") == "output"), imgs[0])
    source = DEFAULT_OUTPUT_DIR / info.get("subfolder", "") / info["filename"]
    if not source.exists():
        print("ERROR: output file not found: %s" % source, file=sys.stderr)
        return 6

    out_path = args.out if args.out is not None else Path.cwd() / ("mossui_%s.png" % seed)
    out_path = Path(out_path).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_w, out_h = png_size(source) or (None, None)

    if args.crop:
        cw, ch = parse_crop(args.crop)
        try:
            from PIL import Image
        except Exception:
            print("ERROR: --crop needs Pillow; run this script with D:/mossui/ComfyUI/.venv/Scripts/python.exe", file=sys.stderr)
            return 7
        im = Image.open(source).convert("RGB")
        ow, oh = im.size
        if cw > ow or ch > oh:
            print("ERROR: crop %dx%d larger than generated %dx%d" % (cw, ch, ow, oh), file=sys.stderr)
            return 7
        left = (ow - cw) // 2
        top = (oh - ch) // 2
        im.crop((left, top, left + cw, top + ch)).save(out_path, optimize=True)
        out_w, out_h = cw, ch
    else:
        shutil.copyfile(source, out_path)

    result = {
        "ok": True, "prompt_id": pid, "seed": seed,
        "source": str(source), "output": str(out_path),
        "width": out_w, "height": out_h,
        "generated_width": args.width, "generated_height": args.height,
        "steps": args.steps, "cfg": args.cfg, "sampler": args.sampler, "scheduler": args.scheduler,
        "crop": args.crop, "prefix": args.prefix,
        "seconds": round(time.time() - t0, 1),
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
