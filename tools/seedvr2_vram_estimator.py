#!/usr/bin/env python3
"""Zero-dependency ComfyUI SeedVR2 VRAM budget & batch_size (4n+1) validator.

Examples:
  python3 tools/seedvr2_vram_estimator.py --vram 12 --duration 30 --fps 30 --target 4k
  python3 tools/seedvr2_vram_estimator.py --vram 8 --duration 60 --fps 24 --target 1080p
"""

from __future__ import annotations

import argparse
import sys


def recommend(vram_gb: int, target: str) -> dict:
    if vram_gb < 10:
        return {
            "model": "SeedVR2-3B GGUF Q4_K_M",
            "batch_size": 5,
            "blocks_to_swap": 32,
            "vae_tiled": True,
            "oom_risk": "HIGH" if target == "4k" else "MEDIUM",
            "sec_per_frame_4k": 4.2,
        }
    if vram_gb < 16:
        return {
            "model": "SeedVR2-3B FP8 / GGUF Q6_K",
            "batch_size": 5,
            "blocks_to_swap": 24,
            "vae_tiled": True,
            "oom_risk": "MEDIUM" if target == "4k" else "LOW",
            "sec_per_frame_4k": 2.0,
        }
    if vram_gb < 24:
        return {
            "model": "SeedVR2-3B FP16 / 7B FP8",
            "batch_size": 9,
            "blocks_to_swap": 12,
            "vae_tiled": target == "4k",
            "oom_risk": "LOW",
            "sec_per_frame_4k": 1.1,
        }
    return {
        "model": "SeedVR2-7B FP16",
        "batch_size": 13,
        "blocks_to_swap": 0,
        "vae_tiled": False,
        "oom_risk": "VERY LOW",
        "sec_per_frame_4k": 0.7,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate SeedVR2 batch_size (4n+1) and estimate local VRAM OOM risk.")
    ap.add_argument("--vram", type=int, required=True, help="Local GPU VRAM in GB (e.g. 8, 12, 16, 24)")
    ap.add_argument("--duration", type=float, default=30.0, help="Clip duration in seconds")
    ap.add_argument("--fps", type=float, default=30.0, help="Source frame rate")
    ap.add_argument("--target", choices=["1080p", "4k"], default="4k", help="Target output resolution")
    ap.add_argument("--batch-size", type=int, default=0, help="Optional custom batch_size to validate against 4n+1")
    args = ap.parse_args()

    rec = recommend(args.vram, args.target)
    if args.batch_size:
        valid = args.batch_size >= 5 and (args.batch_size - 1) % 4 == 0
        print(f"Custom batch_size={args.batch_size}: {'VALID (4n+1)' if valid else 'INVALID -> must be 4n+1 >= 5 (5, 9, 13...)'}")

    total_frames = int(round(args.duration * args.fps))
    scale_factor = 1.0 if args.target == "4k" else 0.42
    est_minutes = (total_frames * rec["sec_per_frame_4k"] * scale_factor) / 60.0
    print(f"Hardware: {args.vram} GB VRAM | Clip: {args.duration:.0f}s @ {args.fps:.0f}fps ({total_frames} frames) -> {args.target.upper()}")
    print(f"Recommended Model      : {rec['model']}")
    print(f"Temporal batch_size    : {rec['batch_size']} (satisfies 4n+1)")
    print(f"blocks_to_swap         : {rec['blocks_to_swap']}")
    print(f"VAE Tiling             : {'ON' if rec['vae_tiled'] else 'OFF'}")
    print(f"CUDA OOM Risk          : {rec['oom_risk']}")
    print(f"Est. Local Render Time : ~{est_minutes:.1f} minutes")
    if est_minutes > 15 or rec["oom_risk"] in ("HIGH", "MEDIUM"):
        print("Cloud alternative (0 GB local GPU, ~1-3 min, auto-refund on failure): https://seedvr2.net/4k-video-upscaler")
    return 0


if __name__ == "__main__":
    sys.exit(main())
