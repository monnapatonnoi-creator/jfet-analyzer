"""
JFET transfer model (N-channel, Shockley equation).
Units convention: IDSS in mA, VGS/VP in V, result ID in mA.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TransferPoint:
    vgs_v: float
    id_ma: float | None
    status: str
    note: str = ""


def validate_device_params(idss_ma: float, vp_v: float) -> list[str]:
    """Validate device parameters. Returns list of error messages."""
    errors = []
    if idss_ma <= 0:
        errors.append("IDSS ต้องมากกว่า 0 mA")
    if vp_v >= 0:
        errors.append("VP ต้องน้อยกว่า 0 V (N-channel JFET, VP = VGS(off))")
    return errors


def shockley_id_ma(idss_ma: float, vp_v: float, vgs_v: float) -> TransferPoint:
    """
    Calculate drain current ID for one VGS value.

    Rules (from approved design):
    - VGS > 0: error (out of Shockley model scope) -> no calculation
    - VGS <= VP: cutoff -> ID = 0 mA
    - VP < VGS <= 0: Shockley equation ID = IDSS * (1 - VGS/VP)^2
    """
    if vgs_v > 0:
        return TransferPoint(
            vgs_v=vgs_v,
            id_ma=None,
            status="ERROR",
            note="VGS > 0 อยู่นอกขอบเขตโมเดล Shockley (ไม่คำนวณ)",
        )
    if vgs_v <= vp_v:
        return TransferPoint(
            vgs_v=vgs_v,
            id_ma=0.0,
            status="CUTOFF",
            note="VGS <= VP ตัดวงจร (I_D ประมาณ 0 mA)",
        )

    id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
    return TransferPoint(
        vgs_v=vgs_v,
        id_ma=id_ma,
        status="OK",
        note="อยู่ในช่วง VP < VGS <= 0 (ใช้สมการ Shockley)",
    )


def generate_vgs_sweep(vgs_start_v: float, vgs_end_v: float, step_v: float) -> list[float]:
    """Generate VGS values from start to end (inclusive of end when close)."""
    if step_v <= 0:
        raise ValueError("step ต้องมากกว่า 0 V")
    points = []
    v = vgs_start_v
    # Support both increasing and decreasing sweeps.
    direction = 1 if vgs_end_v >= vgs_start_v else -1
    step_v = abs(step_v) * direction
    # Guard against infinite loop from bad inputs.
    for _ in range(100000):
        if (direction == 1 and v > vgs_end_v + 1e-9) or (direction == -1 and v < vgs_end_v - 1e-9):
            break
        points.append(round(v, 10))
        v += step_v
    # Ensure end point is included when user gave a compatible step.
    if not points or abs(points[-1] - vgs_end_v) > 1e-9:
        # Add end if it wasn't landed on exactly.
        if points:
            last = points[-1]
            if (direction == 1 and last < vgs_end_v) or (direction == -1 and last > vgs_end_v):
                points.append(round(vgs_end_v, 10))
        else:
            points.append(round(vgs_start_v, 10))
    return points


def build_transfer_table(
    idss_ma: float,
    vp_v: float,
    sweep_vgs: list[float],
    extra_vgs: list[float] | None = None,
) -> list[TransferPoint]:
    """Build transfer table for sweep points plus optional specific VGS points."""
    errors = validate_device_params(idss_ma, vp_v)
    if errors:
        raise ValueError("; ".join(errors))

    all_vgs = list(sweep_vgs)
    for v in (extra_vgs or []):
        if all(abs(v - existing) > 1e-9 for existing in all_vgs):
            all_vgs.append(v)

    # Sort for readable table/plot.
    all_vgs.sort()
    return [shockley_id_ma(idss_ma, vp_v, vgs) for vgs in all_vgs]
