"""
General N-channel FET DC bias analyzer for Lab 06.
Supports: JFET, d-MOSFET, e-MOSFET
Bias methods: fixed, self, voltage_divider, drain_feedback

Units convention (matches lab reference cases):
- Voltage: V
- Current: mA
- Resistance: kOhm
- K (e-MOSFET): mA/V^2
Therefore mA * kOhm = V.

All calculations use user-provided current inputs only (ER-01).
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
import math

DEVICE_LABELS = {
    "jfet": "N-channel JFET",
    "dmos": "N-channel Depletion MOSFET",
    "emos": "N-channel Enhancement MOSFET",
}
BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "voltage_divider": "Voltage-Divider Bias",
    "drain_feedback": "Drain-to-Gate Feedback Bias",
}
SUPPORTED_CASES = {
    ("jfet", "fixed"): "EE01",
    ("jfet", "self"): "EE02",
    ("jfet", "voltage_divider"): "EE03",
    ("dmos", "fixed"): "EE04",
    ("dmos", "self"): "EE05",
    ("dmos", "voltage_divider"): "EE06",
    ("emos", "fixed"): "EE07",
    ("emos", "voltage_divider"): "EE08",
    ("emos", "drain_feedback"): "EE09",
}


@dataclass
class AnalysisResult:
    case: str | None
    device: str
    device_label: str
    bias: str
    bias_label: str
    inputs: dict
    idq_ma: float | None
    vgsq_v: float | None
    vdsq_v: float | None
    vg_v: float | None
    vs_v: float | None
    vd_v: float | None
    status: str  # OK / CUTOFF / WARNING / ERROR
    region: str
    model_valid: bool
    warnings: list[str]
    notes: list[str]
    equations: list[str]
    transfer_curve: list[dict]
    bias_line: list[dict]
    load_line: list[dict]
    operating_point: dict | None

    def to_dict(self) -> dict:
        return asdict(self)


def _fnum(v, digits=6):
    if v is None:
        return None
    if abs(v) < 1e-12:
        v = 0.0
    return round(v + 0.0, digits)


def _err(device, bias, inputs, messages, notes=None, equations=None):
    return AnalysisResult(
        case=SUPPORTED_CASES.get((device, bias)),
        device=device,
        device_label=DEVICE_LABELS.get(device, device),
        bias=bias,
        bias_label=BIAS_LABELS.get(bias, bias),
        inputs=inputs,
        idq_ma=None, vgsq_v=None, vdsq_v=None, vg_v=None, vs_v=None, vd_v=None,
        status="ERROR", region="Invalid input", model_valid=False,
        warnings=[], notes=(notes or []) + messages, equations=equations or [],
        transfer_curve=[], bias_line=[], load_line=[], operating_point=None,
    )


def _quad_roots(a, b, c):
    if abs(a) < 1e-15:
        if abs(b) < 1e-15:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc < -1e-12:
        return []
    if disc < 0:
        disc = 0.0
    s = math.sqrt(disc)
    return [(-b + s) / (2 * a), (-b - s) / (2 * a)]


def _shockley_id(idss, vp, vgs):
    return idss * (1 - (vgs / vp)) ** 2


def _emos_id(k, vt, vgs):
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def _as_float(inputs, name, default=None):
    v = inputs.get(name, default)
    if v is None or v == "":
        return None
    return float(v)


def analyze_fet(device: str, bias: str, inputs: dict) -> AnalysisResult:
    """
    Analyze DC bias and Q-point.

    Required inputs (depending on case):
      vdd, rd, rs, rg(optional), r1,r2 (divider), vgg (fixed), idss,vp (jfet/dmos), vt,k (emos)
    """
    device = str(device).lower().strip()
    bias = str(bias).lower().strip()
    inputs = dict(inputs or {})

    if device not in DEVICE_LABELS:
        return _err(device, bias, inputs, [f"ไม่รองรับชนิดอุปกรณ์: {device}"])
    if bias not in BIAS_LABELS:
        return _err(device, bias, inputs, [f"ไม่รองรับวิธีไบอัส: {bias}"])
    if (device, bias) not in SUPPORTED_CASES:
        return _err(device, bias, inputs, [f"ชุด {device}/{bias} ไม่อยู่ในกรณี EE01-EE09 ที่กำหนด"])

    notes = []
    warnings = []
    equations = []

    # Common inputs
    try:
        vdd = _as_float(inputs, "vdd")
        rd = _as_float(inputs, "rd")
        rs = _as_float(inputs, "rs", 0.0)
        rg = _as_float(inputs, "rg", None)
        r1 = _as_float(inputs, "r1", None)
        r2 = _as_float(inputs, "r2", None)
        vgg = _as_float(inputs, "vgg", None)
    except Exception as e:
        return _err(device, bias, inputs, [f"ค่าอินพุตไม่ถูกต้อง: {e}"])

    if vdd is None or rd is None or rs is None:
        return _err(device, bias, inputs, ["ต้องระบุ VDD, RD, RS (ถ้าไม่มี RS ให้ใส่ 0)"])
    if vdd <= 0:
        return _err(device, bias, inputs, ["VDD ต้องมากกว่า 0 V"])
    if rd < 0 or rs < 0:
        return _err(device, bias, inputs, ["RD และ RS ต้องไม่ติดลบ"])
    if rg is not None and rg < 0:
        return _err(device, bias, inputs, ["RG ต้องไม่ติดลบ"])

    # Device params
    try:
        idss = _as_float(inputs, "idss", None)
        vp = _as_float(inputs, "vp", None)
        vt = _as_float(inputs, "vt", None)
        k = _as_float(inputs, "k", None)
    except Exception as e:
        return _err(device, bias, inputs, [f"ค่าพารามิเตอร์อุปกรณ์ไม่ถูกต้อง: {e}"])

    if device in ("jfet", "dmos"):
        if idss is None or vp is None:
            return _err(device, bias, inputs, ["JFET/d-MOSFET ต้องระบุ IDSS และ VP"])
        if idss <= 0:
            return _err(device, bias, inputs, ["IDSS ต้องมากกว่า 0 mA"])
        if vp >= 0:
            return _err(device, bias, inputs, ["VP (VGS(off)) ต้องน้อยกว่า 0 V สำหรับนิยาม N-channel ในระบบนี้"])
        equations.append("สมการอุปกรณ์ (Shockley): ID = IDSS * (1 - VGS/VP)^2")
    else:
        if vt is None or k is None:
            return _err(device, bias, inputs, ["e-MOSFET ต้องระบุ VT และ K"])
        if k <= 0:
            return _err(device, bias, inputs, ["K ต้องมากกว่า 0 mA/V^2"])
        if vt < 0:
            return _err(device, bias, inputs, ["VT ไม่ควรติดลบสำหรับ N-channel e-MOSFET ในแบบจำลองนี้"])
        equations.append("สมการอุปกรณ์ (e-MOSFET): ID = K * (VGS - VT)^2 เมื่อ VGS > VT, และ ID = 0 เมื่อ VGS <= VT")

    # Bias relation => VGS = Vbias - A*ID
    if bias == "fixed":
        if vgg is None:
            return _err(device, bias, inputs, ["Fixed bias ต้องระบุ VG (แรงดันไบอัสที่ gate)"])
        vbias = vgg
        a_coef = rs
        vg_node_expr = "VG = VGG (กำหนดโดยแหล่งไบอัส gate)"
        notes.append("Fixed bias: สมมติ source อ้างกราวด์/หรือรวมผลเป็น VG ที่กำหนด; ถ้ามี RS จะทำให้ VGS = VG - ID*RS")
        equations.append("สมการไบอัส (Fixed): VGS = VG - ID*RS")
    elif bias == "self":
        if device == "emos":
            return _err(device, bias, inputs, ["Self-bias แบบ JFET (gate ลงกราวด์ผ่าน RG) ไม่เหมาะกับ e-MOSFET พื้นฐาน จึงไม่รองรับใน Lab นี้"])
        vbias = 0.0
        a_coef = rs
        vg_node_expr = "VG ≈ 0 V (gate ต่อกราวด์ผ่าน RG, IG ≈ 0)"
        equations.append("สมการไบอัส (Self-bias): VG ≈ 0, VS = ID*RS, VGS = -ID*RS")
    elif bias == "voltage_divider":
        if r1 is None or r2 is None:
            return _err(device, bias, inputs, ["Voltage-divider bias ต้องระบุ R1 และ R2"])
        if r1 <= 0 or r2 <= 0:
            return _err(device, bias, inputs, ["R1 และ R2 ต้องมากกว่า 0 kOhm"])
        vbias = vdd * r2 / (r1 + r2)
        a_coef = rs
        vg_node_expr = f"VG = VDD*R2/(R1+R2) = { _fnum(vbias) } V"
        equations.append("สมการไบอัส (Voltage divider): VG = VDD*R2/(R1+R2), VGS = VG - ID*RS")
    elif bias == "drain_feedback":
        if device != "emos":
            return _err(device, bias, inputs, ["Drain-to-gate feedback ในโจทย์นี้กำหนดสำหรับ e-MOSFET (EE09)"])
        # Gate tied to drain through RG, IG~0, source grounded
        vbias = vdd
        a_coef = rd + rs
        vg_node_expr = "VG = VD = VDD - ID*RD (ผ่าน RG, IG ≈ 0)"
        equations.append("สมการไบอัส (Drain feedback): VGS = VDD - ID*(RD+RS)")
        if rs != 0:
            notes.append("มี RS ด้วย: ใช้ VGS = VDD - ID*(RD+RS) และ VS = ID*RS")
    else:
        return _err(device, bias, inputs, ["bias ไม่ถูกต้อง"])

    equations.append("สมการวงจร Drain: VD = VDD - ID*RD, VS = ID*RS, VDS = VD - VS")

    # Solve for VGS/ID
    result_notes = list(notes)
    result_warnings = list(warnings)

    if device in ("jfet", "dmos"):
        # VGS = vbias - a_coef * IDSS * (1 - VGS/VP)^2
        qa = a_coef * idss / (vp * vp)
        qb = 1 - 2 * a_coef * idss / vp
        qc = -vbias + a_coef * idss
        roots = _quad_roots(qa, qb, qc)
        result_notes.append(f"สมการจุดตัด Transfer-Bias: { _fnum(qa) }*VGS^2 + { _fnum(qb) }*VGS + { _fnum(qc) } = 0")
        candidates = []
        for vgs in roots:
            idq = _shockley_id(idss, vp, vgs)
            candidates.append((vgs, idq))
        # physical root selection
        valid = []
        for vgs, idq in candidates:
            in_model = (vp - 1e-9 <= vgs <= 1e-9) if device == "jfet" else (vgs >= vp - 1e-9)
            if not in_model:
                continue
            if idq < -1e-9 or idq > idss * 100:  # sanity
                continue
            # jfet should not be forward-biased gate in this model
            if device == "jfet" and vgs > 1e-9:
                continue
            valid.append((vgs, idq))
        # remove duplicates
        uniq = []
        for vgs, idq in valid:
            if not any(abs(vgs - u[0]) < 1e-6 for u in uniq):
                uniq.append((vgs, idq))
        status = "OK"
        region = "Saturation (assumed for Shockley equation)"
        model_valid = True
        vgsq = idq = None
        if not uniq:
            # cutoff possibility
            vgs_at_id0 = vbias  # since VGS = vbias - A*ID
            if vgs_at_id0 <= vp + 1e-9:
                vgsq, idq = vgs_at_id0, 0.0
                status = "CUTOFF"
                region = "Cutoff"
                model_valid = True
                result_notes.append("ไม่พบรากที่นำกระแสในช่วงโมเดล แต่ bias line ให้ VGS <= VP ที่ ID=0 จึงสรุปเป็น Cutoff")
            else:
                return _err(device, bias, inputs, ["ไม่พบ physical root ที่อยู่ในช่วงโมเดล Shockley"], notes=result_notes, equations=equations)
        else:
            if len(uniq) > 1:
                # prefer physically sensible root: for jfet in (VP,0], for dmos prefer smaller |deviation|
                if device == "jfet":
                    pref = [x for x in uniq if x[0] <= 1e-9]
                    uniq = pref or uniq
                uniq.sort(key=lambda x: (abs(x[0] - 0.0), -x[0]))
                result_warnings.append(f"พบหลายรากเชิงคณิตศาสตร์ เลือกรากที่สอดคล้องช่วงโมเดล: VGS={_fnum(uniq[0][0])} V")
            vgsq, idq = uniq[0]
            # check cutoff-like boundary
            if vgsq <= vp + 1e-9 or idq <= 1e-9:
                status = "CUTOFF"
                region = "Cutoff"
                idq = max(0.0, idq)

        # JFET positive VGS warning (should be blocked by validation above)
        if device == "jfet" and vgsq is not None and vgsq > 1e-9:
            return _err(device, bias, inputs, ["JFET ได้ VGS > 0 ซึ่งขัดกับสมมติฐาน reverse-biased gate junction"], notes=result_notes, equations=equations)
        # dMOS positive VGS is allowed
        if device == "dmos" and vgsq is not None and vgsq > 0:
            result_notes.append("d-MOSFET: VGS เป็นบวกได้ (enhancement/depletion mode) ภายใต้แบบจำลอง Shockley ที่ใช้")

    else:
        # e-MOSFET
        # active region quadratic: VGS = vbias - a_coef*k*(VGS-VT)^2
        qa = a_coef * k
        qb = 1 - 2 * a_coef * k * vt
        qc = -vbias + a_coef * k * vt * vt
        roots = _quad_roots(qa, qb, qc)
        result_notes.append(f"สมการจุดตัด Transfer-Bias (active): { _fnum(qa) }*VGS^2 + { _fnum(qb) }*VGS + { _fnum(qc) } = 0")
        active = []
        for vgs in roots:
            if vgs > vt + 1e-9:
                active.append((vgs, _emos_id(k, vt, vgs)))
        uniq = []
        for vgs, idq in active:
            if not any(abs(vgs-u[0]) < 1e-6 for u in uniq):
                uniq.append((vgs, idq))
        status = "OK"
        region = "Saturation (assumed for square-law model)"
        model_valid = True
        vgsq = idq = None
        if uniq:
            # choose root with smaller VGS first (usually physical for load line), but verify later via VDS
            uniq.sort(key=lambda x: x[0])
            vgsq, idq = uniq[0]
            if len(uniq) > 1:
                # keep both candidates; choose one that passes saturation if possible
                pass
        else:
            # cutoff check
            vgs_at_id0 = vbias
            if vgs_at_id0 <= vt + 1e-9:
                vgsq, idq = vgs_at_id0, 0.0
                status = "CUTOFF"
                region = "Cutoff"
                result_notes.append("VGS <= VT (หรือ bias line ไม่ตัดในเขตนำกระแส) จึงได้ ID=0 mA (Cutoff)")
            else:
                return _err(device, bias, inputs, ["ไม่พบรากที่เหมาะสมสำหรับ e-MOSFET"], notes=result_notes, equations=equations)

    # Compute node voltages
    vs = idq * rs
    vd = vdd - idq * rd
    vds = vd - vs
    if bias == "drain_feedback":
        vg_node = vd
    elif bias == "voltage_divider":
        vg_node = vbias
    elif bias == "self":
        vg_node = 0.0
    else:  # fixed
        vg_node = vbias

    # If eMOS had multiple active roots, pick one with valid saturation if available
    if device == "emos" and status == "OK":
        # Re-evaluate candidates for saturation
        qa = a_coef * k
        qb = 1 - 2 * a_coef * k * vt
        qc = -vbias + a_coef * k * vt * vt
        roots = _quad_roots(qa, qb, qc)
        cands = []
        for vgs_c in roots:
            if vgs_c > vt + 1e-9:
                id_c = _emos_id(k, vt, vgs_c)
                vs_c = id_c * rs
                vd_c = vdd - id_c * rd
                vds_c = vd_c - vs_c
                sat = vds_c >= (vgs_c - vt) - 1e-9
                cands.append((vgs_c, id_c, vs_c, vd_c, vds_c, sat))
        if len(cands) > 1:
            sat_cands = [c for c in cands if c[5] and c[4] >= -1e-9]
            chosen = sat_cands[0] if sat_cands else cands[0]
            vgsq, idq, vs, vd, vds = chosen[0], chosen[1], chosen[2], chosen[3], chosen[4]
            if len(cands) > 1:
                result_warnings.append("พบหลายรากที่ VGS>VT; เลือกรากที่สอดคล้องเงื่อนไข saturation มากที่สุด")

    # Region / model validity checks
    if status != "ERROR":
        if vds < -1e-9:
            result_warnings.append(f"VDS={_fnum(vds)} V เป็นค่าติดลบ (ไม่สมเหตุสมผลสำหรับการวิเคราะห์ DC นี้)")
            status = "WARNING"
            model_valid = False
            region = "Invalid/non-physical operating point"
        elif status == "CUTOFF":
            model_valid = True
            region = "Cutoff"
        else:
            if device in ("jfet", "dmos"):
                limit = vgsq - vp
                cond = vds >= limit - 1e-9
                eqn = "VDS >= VGS - VP"
            else:
                limit = vgsq - vt
                cond = vds >= limit - 1e-9
                eqn = "VDS >= VGS - VT"
            if cond:
                region = "Saturation region (เงื่อนไขผ่านตามโมเดลที่ใช้)"
                model_valid = True
            else:
                result_warnings.append(
                    f"ไม่ผ่านเงื่อนไข saturation: ต้องมี {eqn} แต่ VDS={_fnum(vds)} V, ขอบเขต={_fnum(limit)} V"
                )
                result_warnings.append("โมเดลที่ใช้ (Shockley/square-law ใน saturation) อาจไม่ครอบคลุมจุดนี้ จึงไม่ควรยืนยันว่าเป็น Q-point ใช้งานได้จริง")
                status = "WARNING"
                model_valid = False
                region = "Outside saturation model assumption"

    # Build graph data
    transfer_curve = []
    bias_line = []
    load_line = []

    # Transfer curve range
    if device in ("jfet", "dmos"):
        vgs_min = min(vp - 0.5, (vgsq - 1) if vgsq is not None else vp - 0.5)
        vgs_max = max(0.5, (vgsq + 1) if vgsq is not None else 0.5)
        if device == "dmos":
            vgs_max = max(vgs_max, 1.5, abs(vp) * 0.6)
            vgs_min = min(vgs_min, vp - 0.5)
        # sensible range
        vgs_min = min(vgs_min, vp)
        vgs_max = max(vgs_max, 0.0)
        n = 160
        for i in range(n + 1):
            vgs = vgs_min + (vgs_max - vgs_min) * i / n
            if device == "jfet" and vgs > 0:
                idv = None
            elif vgs <= vp:
                idv = 0.0
            else:
                idv = _shockley_id(idss, vp, vgs)
            transfer_curve.append({"vgs": _fnum(vgs, 6), "id": _fnum(idv, 6) if idv is not None else None})
    else:
        # eMOS
        vgs_min = min(0.0, vt - 1.0, (vgsq - 1) if vgsq is not None else 0.0)
        vgs_max = max(vt + 3.0, (vgsq + 1.5) if vgsq is not None else vt + 3.0)
        n = 160
        for i in range(n + 1):
            vgs = vgs_min + (vgs_max - vgs_min) * i / n
            if vgs <= vt:
                idv = 0.0
            else:
                idv = _emos_id(k, vt, vgs)
            transfer_curve.append({"vgs": _fnum(vgs, 6), "id": _fnum(idv, 6)})

    # Bias line on VGS-ID plane
    # VGS = vbias - a_coef * ID  => ID = (vbias - VGS)/a_coef
    id_max_plot = max([p["id"] for p in transfer_curve if p.get("id") is not None] + [idq or 0, 1.0])
    id_max_plot = max(id_max_plot * 1.2, (idq or 0) * 1.3, 1.0)
    if abs(a_coef) < 1e-12:
        # vertical line VGS = vbias
        for idv in [0.0, id_max_plot]:
            bias_line.append({"vgs": _fnum(vbias, 6), "id": _fnum(idv, 6)})
    else:
        # line across id range
        for idv in [0.0, id_max_plot]:
            vgs_line = vbias - a_coef * idv
            bias_line.append({"vgs": _fnum(vgs_line, 6), "id": _fnum(idv, 6)})

    # Drain load line on VDS-ID plane
    r_total = rd + rs
    vds_max_plot = max(vdd, (vds or 0) * 1.2, 1.0)
    if abs(r_total) < 1e-12:
        # vertical? VDS = VDD
        for idv in [0.0, id_max_plot]:
            load_line.append({"vds": _fnum(vdd, 6), "id": _fnum(idv, 6)})
    else:
        id_at_0 = vdd / r_total
        load_line.append({"vds": _fnum(vdd, 6), "id": 0.0})
        load_line.append({"vds": 0.0, "id": _fnum(id_at_0, 6)})

    operating_point = None
    if vgsq is not None and idq is not None:
        operating_point = {
            "vgsq": _fnum(vgsq),
            "idq": _fnum(idq),
            "vdsq": _fnum(vds),
        }

    # Notes for display
    result_notes.insert(0, vg_node_expr)
    result_notes.append(f"VDS = VDD - ID*(RD+RS) = { _fnum(vdd) } - { _fnum(idq) }*({ _fnum(rd) }+{ _fnum(rs) }) = { _fnum(vds) } V" if idq is not None else "คำนวณ VDS ไม่ได้")

    result = AnalysisResult(
        case=SUPPORTED_CASES.get((device, bias)),
        device=device,
        device_label=DEVICE_LABELS[device],
        bias=bias,
        bias_label=BIAS_LABELS[bias],
        inputs={
            "vdd": vdd, "rd": rd, "rs": rs, "rg": rg, "r1": r1, "r2": r2,
            "vgg": vgg, "idss": idss, "vp": vp, "vt": vt, "k": k,
        },
        idq_ma=_fnum(idq),
        vgsq_v=_fnum(vgsq),
        vdsq_v=_fnum(vds),
        vg_v=_fnum(vg_node),
        vs_v=_fnum(vs),
        vd_v=_fnum(vd),
        status=status,
        region=region,
        model_valid=model_valid,
        warnings=result_warnings,
        notes=result_notes,
        equations=equations,
        transfer_curve=transfer_curve,
        bias_line=bias_line,
        load_line=load_line,
        operating_point=operating_point,
    )
    return result


def preset_cases():
    """Reference cases from Lab 06 handout (plus reasonable EE01/EE05)."""
    return {
        "EE01": {"device":"jfet","bias":"fixed","vdd":15,"rd":2,"rs":0,"rg":1000,"vgg":-2,"idss":8,"vp":-4,
                 "note":"ตัวอย่าง Fixed bias (เลือกค่าให้เหมาะสม): VG=-2V, RS=0"},
        "EE02": {"device":"jfet","bias":"self","vdd":15,"rd":2,"rs":1,"rg":1000,"idss":8,"vp":-4},
        "EE03": {"device":"jfet","bias":"voltage_divider","vdd":15,"rd":1,"rs":1,"rg":1000,"r1":400,"r2":100,"idss":8,"vp":-4},
        "EE04": {"device":"dmos","bias":"fixed","vdd":15,"rd":0.5,"rs":0,"rg":1000,"vgg":1,"idss":8,"vp":-4},
        "EE05": {"device":"dmos","bias":"self","vdd":15,"rd":1.5,"rs":0.75,"rg":1000,"idss":8,"vp":-4,
                 "note":"ตัวอย่าง Self-bias (เลือกค่าให้เหมาะสม)"},
        "EE06": {"device":"dmos","bias":"voltage_divider","vdd":15,"rd":0.5,"rs":0.2,"rg":1000,"r1":400,"r2":100,"idss":8,"vp":-4},
        "EE07": {"device":"emos","bias":"fixed","vdd":15,"rd":2,"rs":0,"rg":1000,"vgg":4,"vt":2,"k":1},
        "EE08": {"device":"emos","bias":"voltage_divider","vdd":15,"rd":2,"rs":0.5,"rg":1000,"r1":200,"r2":100,"vt":2,"k":0.5},
        "EE09": {"device":"emos","bias":"drain_feedback","vdd":12,"rd":2,"rs":0,"rg":10000,"vt":2,"k":1},
    }


if __name__ == "__main__":
    # quick manual smoke
    for code, p in preset_cases().items():
        r = analyze_fet(p["device"], p["bias"], p)
        print(code, r.status, r.vgsq_v, r.idq_ma, r.vdsq_v, r.region)
