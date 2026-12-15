"""
CLI for Step 6: N-channel JFET Self-bias Q-point.

Example:
  py src/self_bias_cli.py --vdd 15 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
  py src/self_bias_cli.py --vdd 6  --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
"""

from __future__ import annotations

import argparse

from self_bias import solve_self_bias_qpoint


def fmt(value: float | None, digits: int = 6) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}g}"


def main() -> int:
    p = argparse.ArgumentParser(description="JFET Self-bias Q-point CLI (Step 6)")
    p.add_argument("--vdd", type=float, required=True, help="VDD (V)")
    p.add_argument("--rd", type=float, required=True, help="RD value")
    p.add_argument("--rd-unit", type=str, required=True, help="RD unit: ohm/kohm/mohm")
    p.add_argument("--rs", type=float, required=True, help="RS value")
    p.add_argument("--rs-unit", type=str, required=True, help="RS unit: ohm/kohm/mohm")
    p.add_argument("--rg", type=float, required=True, help="RG value (รับค่า/แสดงผล; ไม่กระทบ Q-point DC)")
    p.add_argument("--rg-unit", type=str, required=True, help="RG unit: ohm/kohm/mohm")
    p.add_argument("--idss", type=float, required=True, help="IDSS (mA)")
    p.add_argument("--vp", type=float, required=True, help="VP = VGS(off) (V, negative for N-channel)")
    args = p.parse_args()

    result = solve_self_bias_qpoint(
        vdd_v=args.vdd,
        rd_value=args.rd,
        rd_unit=args.rd_unit,
        rs_value=args.rs,
        rs_unit=args.rs_unit,
        rg_value=args.rg,
        rg_unit=args.rg_unit,
        idss_ma=args.idss,
        vp_v=args.vp,
    )

    print("N-channel JFET Self-bias Q-point")
    print("--------------------------------")
    print(f"Input: VDD={args.vdd:g} V, IDSS={args.idss:g} mA, VP={args.vp:g} V")
    print(f"       RD={args.rd:g} {args.rd_unit}, RS={args.rs:g} {args.rs_unit}, RG={args.rg:g} {args.rg_unit}")
    print()
    print(f"IDQ  = {fmt(result.idq_ma)} mA")
    print(f"VGSQ = {fmt(result.vgsq_v)} V")
    print(f"VDSQ = {fmt(result.vdsq_v)} V")
    print(f"VS   = {fmt(result.vs_v)} V")
    print(f"VD   = {fmt(result.vd_v)} V")
    print(f"Status: {result.status}")

    if result.notes:
        print("\nNotes:")
        for n in result.notes:
            print(f"- {n}")
    if result.warnings:
        print("\nWarnings:")
        for w in result.warnings:
            print(f"- {w}")

    # Return non-zero when invalid input prevents a result (ERROR). Warnings still return 0.
    return 1 if result.status == "ERROR" else 0


if __name__ == "__main__":
    raise SystemExit(main())
