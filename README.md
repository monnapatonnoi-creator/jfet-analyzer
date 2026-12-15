# JFET Analyzer (Lab 05)

โปรเจกต์เดี่ยวสำหรับรายวิชา ENG29 2121: วิเคราะห์ N-channel JFET แบบ DC ด้วยโมเดล Shockley และวงจร Self-bias

## สิ่งที่โปรแกรมทำได้ (Step 5-6)
- คำนวณ Transfer Characteristic (`ID` vs `VGS`) สำหรับ N-channel JFET
- แสดงตารางค่า `VGS (V)`, `ID (mA)`, `Status`
- พล็อตกราฟ `ID (mA)` vs `VGS (V)` และบันทึกเป็นรูป PNG
- คำนวณ Self-bias Q-point (`IDQ, VGSQ, VDSQ`) พร้อมตรวจเงื่อนไขโมเดล
- ตรวจช่วงโมเดล/สถานะ:
  - `VGS > 0` -> ERROR (นอกขอบเขตโมเดล Shockley ใน Lab นี้)
  - `VGS <= VP` -> CUTOFF (`ID = 0 mA`)
  - `IDSS <= 0` หรือ `VP >= 0` -> ERROR (พารามิเตอร์ไม่ถูกต้อง)
  - Q-point ไม่อยู่ในช่วง `VP <= VGS <= 0` -> WARNING (ไม่ใช่ physical root)
  - `VDS < VGS - VP` -> WARNING (ไม่ผ่านเงื่อนไข saturation / model not applicable)

## โครงสร้างโปรเจกต์
```text
jfet-analyzer/
├── README.md
├── src/
│   ├── jfet_model.py      # Transfer model + validation
│   ├── transfer_cli.py    # CLI สำหรับพล็อต/ตาราง transfer curve
│   ├── self_bias.py       # Self-bias solver + saturation check
│   └── self_bias_cli.py   # CLI สำหรับคำนวณ Q-point
├── docs/
│   ├── ideas.md           # Before AI + AI Review
│   ├── design.md          # Requirements/Contract/Diagram
│   └── validation.md      # ผลตรวจสอบ J1/J3/J4/J5
└── outputs/
    └── transfer_curve.png
```

## ข้อกำหนดระบบ
- Python 3 (ทดสอบด้วยคำสั่ง `py`)
- matplotlib

ติดตั้ง matplotlib (ถ้ายังไม่มี):
```powershell
py -m pip install matplotlib
```

## วิธีรัน (CLI)

### 1) Transfer Characteristic (Step 5)
```powershell
cd "C:\Users\B6829162\Documents\jfet-analyzer"
py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5 --points -2
```

ผลที่ได้:
- ตาราง `VGS/ID/Status` บนหน้าจอ
- ไฟล์กราฟ `outputs/transfer_curve.png`

ตัวอย่างเปลี่ยน IDSS เพื่อดูผลกราฟเปลี่ยน:
```powershell
py src/transfer_cli.py --idss 10 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5 --out outputs/transfer_curve_idss10.png
```

### 2) Self-bias Q-point (Step 6)
```powershell
py src/self_bias_cli.py --vdd 15 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
```

ตัวอย่างกรณี Warning (VDD ต่ำ):
```powershell
py src/self_bias_cli.py --vdd 6 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
```

## ตัวอย่าง Input/Output ที่ตรวจแล้ว

### Transfer (J1/J2/J3 รวมใน sweep)
Input:
```powershell
py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5 --points -2
```
Output (ย่อ):
```text
VGS=-4  -> ID=0 mA (CUTOFF)
VGS=-2  -> ID=2 mA (OK)
VGS=0   -> ID=8 mA (OK)
Saved plot: outputs/transfer_curve.png
```

### Self-bias (J4)
Input:
```powershell
py src/self_bias_cli.py --vdd 15 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
```
Output (ย่อ):
```text
IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, Status=OK
```

### Self-bias (J5, Warning)
Input:
```powershell
py src/self_bias_cli.py --vdd 6 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
```
Output (ย่อ):
```text
IDQ=2 mA, VGSQ=-2 V, VDSQ=0 V, Status=WARNING
Warning: VDSQ < VGSQ-VP -> model not applicable
```

## หมายเหตุเรื่องหน่วย
- กระแสใช้ `mA`, แรงดันใช้ `V`
- ความต้านทานรับได้ `ohm`, `kohm`, `mohm` (เลือกหน่วยได้) และโปรแกรมแปลงเป็น `kOhm` ก่อนคำนวณ
- ใช้ความสัมพันธ์ `mA * kOhm = V`
- `RG` รับและแสดงผลได้ แต่ใน self-bias DC สมมติ `IG ≈ 0` จึงไม่กระทบ Q-point

## เอกสารอ้างอิงในโปรเจกต์
- `docs/ideas.md` (แนวคิดก่อนใช้ AI + บันทึก AI review)
- `docs/design.md` (FR/NFR/Contract/Diagram/Acceptance Criteria)
- `docs/validation.md` (ตารางทดสอบและคำนวณมือ)
