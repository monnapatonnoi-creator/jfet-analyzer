"""
CLI for Step 5: N-channel JFET Transfer Characteristic (Shockley model).

Example:
  py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5
  py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5 --points -2,-1.5
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from jfet_model import build_transfer_table, generate_vgs_sweep, validate_device_params


def parse_points(points_text: str | None) -> list[float]:
    if not points_text:
        return []
    values = []
    for part in points_text.split(","):
        part = part.strip()
        if part:
            values.append(float(part))
    return values


def format_id(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:.6g}"


def print_table(rows) -> None:
    print("\nTransfer Characteristic (N-channel JFET)")
    print(f"{'VGS (V)':>10} | {'ID (mA)':>12} | {'Status':<8} | Note")
    print("-" * 78)
    for row in rows:
        print(
            f"{row.vgs_v:>10.4g} | {format_id(row.id_ma):>12} | {row.status:<8} | {row.note}"
        )


def save_plot(rows, idss_ma: float, vp_v: float, output_path: Path) -> None:
    # Plot only calculated points (OK/CUTOFF have numeric ID). Skip ERROR points.
    plot_rows = [r for r in rows if r.id_ma is not None]
    x = [r.vgs_v for r in plot_rows]
    y = [r.id_ma for r in plot_rows]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(x, y, marker="o", linewidth=1.8, label="ID (calculated)")
    ax.set_title(f"N-channel JFET Transfer Curve (IDSS={idss_ma:g} mA, VP={vp_v:g} V)")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="JFET Transfer Characteristic CLI (Step 5)")
    parser.add_argument("--idss", type=float, required=True, help="IDSS ในหน่วย mA (ต้อง > 0)")
    parser.add_argument("--vp", type=float, required=True, help="VP=VGS(off) ในหน่วย V (N-channel ต้อง < 0)")
    parser.add_argument("--vgs-start", type=float, required=True, help="ค่า VGS เริ่มต้น (V)")
    parser.add_argument("--vgs-end", type=float, required=True, help="ค่า VGS สิ้นสุด (V)")
    parser.add_argument("--step", type=float, required=True, help="ช่วง step ของ VGS (V, > 0)")
    parser.add_argument(
        "--points",
        type=str,
        default="",
        help="จุด VGS เฉพาะเพิ่มเติม คั่นด้วย comma เช่น -2,-1.5",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="outputs/transfer_curve.png",
        help="ไฟล์กราฟเอาต์พุต",
    )
    args = parser.parse_args()

    errors = validate_device_params(args.idss, args.vp)
    if errors:
        print("INPUT ERROR:")
        for e in errors:
            print(f"- {e}")
        return 1

    try:
        sweep = generate_vgs_sweep(args.vgs_start, args.vgs_end, args.step)
        extra = parse_points(args.points)
        rows = build_transfer_table(args.idss, args.vp, sweep_vgs=sweep, extra_vgs=extra)
    except ValueError as e:
        print(f"INPUT ERROR: {e}")
        return 1

    print_table(rows)

    out_path = Path(args.out)
    save_plot(rows, args.idss, args.vp, out_path)
    print(f"\nSaved plot: {out_path.as_posix()}")
    print("Units: VGS=V, ID=mA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
