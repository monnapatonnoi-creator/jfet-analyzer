"""
Self-bias (N-channel JFET) Q-point solver.
Units convention:
- IDSS in mA, voltages in V
- resistances entered as value + unit (ohm/kohm/mohm), converted to kOhm internally
- mA * kOhm = V
"""

from __future__ import annotations

from dataclasses import dataclass

from jfet_model import validate_device_params


RESISTANCE_UNITS = {
    "ohm": 0.001,      # ohm -> kOhm
    "kohm": 1.0,       # kOhm -> kOhm
    "mohm": 1000.0,    # MOhm -> kOhm
}


@dataclass
class QPointResult:
    idq_ma: float | None
    vgsq_v: float | None
    vdsq_v: float | None
    vs_v: float | None
    vd_v: float | None
    status: str
    warnings: list[str]
    notes: list[str]


def normalize_resistance_unit(unit: str) -> str:
    u = unit.strip().lower().replace("ω", "ohm")
    aliases = {
        "ohm": "ohm",
        "ohms": "ohm",
        "o": "ohm",
        "kohm": "kohm",
        "k": "kohm",
        "kiloohm": "kohm",
        "kiloohms": "kohm",
        "mohm": "mohm",
        "m": "mohm",
        "megaohm": "mohm",
        "megaohms": "mohm",
    }
    if u not in aliases:
        raise ValueError(f"หน่วยความต้านทานไม่รองรับ: {unit} (ใช้ ohm/kohm/mohm)")
    return aliases[u]


def resistance_to_kohm(value: float, unit: str) -> float:
    norm = normalize_resistance_unit(unit)
    if value <= 0:
        raise ValueError("ค่าความต้านทานต้องมากกว่า 0")
    return value * RESISTANCE_UNITS[norm]


def format_resistance(value: float, unit: str) -> str:
    norm = normalize_resistance_unit(unit)
    label = {"ohm": "ohm", "kohm": "kOhm", "mohm": "MOhm"}[norm]
    return f"{value:g} {label}"


def _shockley_id_ma(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    # Assumes VP <= VGS <= 0
    return idss_ma * (1 - (vgs_v / vp_v)) ** 2


def solve_self_bias_vgs(idss_ma: float, vp_v: float, rs_kohm: float) -> float:
    """
    Solve VGS = -ID*RS with Shockley equation using bisection.
    g(VGS) = VGS + IDSS*RS*(1 - VGS/VP)^2 = 0
    Search range is [VP, 0], which is the physical range for this model.
    """
    def g(vgs_v: float) -> float:
        return vgs_v + idss_ma * rs_kohm * (1 - (vgs_v / vp_v)) ** 2

    lo, hi = vp_v, 0.0
    g_lo, g_hi = g(lo), g(hi)

    # g(lo)=VP < 0, g(hi)=IDSS*RS >= 0 for valid inputs.
    if g_hi == 0:
        return 0.0
    if g_lo == 0:
        return vp_v

    for _ in range(120):
        mid = (lo + hi) / 2
        g_mid = g(mid)
        if abs(g_mid) < 1e-12 or (hi - lo) < 1e-12:
            return mid
        if g_lo * g_mid <= 0:
            hi, g_hi = mid, g_mid
        else:
            lo, g_lo = mid, g_mid
    return (lo + hi) / 2


def solve_self_bias_qpoint(
    *,
    vdd_v: float,
    rd_value: float,
    rd_unit: str,
    rs_value: float,
    rs_unit: str,
    rg_value: float,
    rg_unit: str,
    idss_ma: float,
    vp_v: float,
) -> QPointResult:
    warnings: list[str] = []
    notes: list[str] = [
        "DC self-bias: VG ~ 0 V (IG ~ 0), VGS = -ID*RS, VS = ID*RS",
        "หน่วยคำนวณ: mA * kOhm = V (แปลงความต้านทานก่อนคำนวณ)",
        f"RG = {format_resistance(rg_value, rg_unit)} (รับค่า/แสดงผล แต่ไม่กระทบ Q-point DC เพราะ IG ~ 0)",
    ]

    # Validate device params.
    param_errors = validate_device_params(idss_ma, vp_v)
    if param_errors:
        return QPointResult(None, None, None, None, None, "ERROR", warnings, param_errors)

    # Validate/convert resistances.
    try:
        rd_kohm = resistance_to_kohm(rd_value, rd_unit)
        rs_kohm = resistance_to_kohm(rs_value, rs_unit)
        _ = resistance_to_kohm(rg_value, rg_unit)
    except ValueError as e:
        return QPointResult(None, None, None, None, None, "ERROR", warnings, [str(e)])

    if vdd_v < 0:
        return QPointResult(None, None, None, None, None, "ERROR", warnings, ["VDD ต้องไม่ติดลบ"])

    notes.append(f"RD = {format_resistance(rd_value, rd_unit)} = {rd_kohm:g} kOhm")
    notes.append(f"RS = {format_resistance(rs_value, rs_unit)} = {rs_kohm:g} kOhm")

    # Solve for physical root in [VP, 0].
    vgsq_v = solve_self_bias_vgs(idss_ma, vp_v, rs_kohm)
    is_physical = (vp_v <= vgsq_v <= 0)
    if not is_physical:
        warnings.append("คำตอบ VGSQ ไม่อยู่ในช่วง VP <= VGS <= 0 (ไม่ใช่ physical root)")

    idq_ma = _shockley_id_ma(idss_ma, vp_v, vgsq_v)
    if idq_ma < -1e-9 or idq_ma > idss_ma + 1e-6:
        warnings.append("ค่า IDQ อยู่นอกช่วงที่คาดหวัง (0 ถึง IDSS)")

    vs_v = idq_ma * rs_kohm
    vd_v = vdd_v - (idq_ma * rd_kohm)
    vdsq_v = vdd_v - (idq_ma * (rd_kohm + rs_kohm))

    # Saturation check for N-channel JFET model used in this lab:
    # VDS >= VGS - VP  (equivalent to VGD <= VP, pinch-off/saturation region assumption)
    saturation_limit = vgsq_v - vp_v
    if vdsq_v < saturation_limit - 1e-9:
        warnings.append(
            f"VDSQ={vdsq_v:.6g} V < VGSQ-VP={saturation_limit:.6g} V -> ไม่ผ่านเงื่อนไข saturation (model not applicable)"
        )

    # Also warn if VDS is negative/non-physical for this simple model.
    if vdsq_v < -1e-9:
        warnings.append("VDSQ ติดลบ ซึ่งไม่สมเหตุสมผลสำหรับการวิเคราะห์ DC นี้")

    status = "OK" if not warnings else "WARNING"
    return QPointResult(
        idq_ma=idq_ma,
        vgsq_v=vgsq_v,
        vdsq_v=vdsq_v,
        vs_v=vs_v,
        vd_v=vd_v,
        status=status,
        warnings=warnings,
        notes=notes,
    )
