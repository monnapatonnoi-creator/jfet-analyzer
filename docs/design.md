# Lab 05 JFET Analyzer - Design Spec

> สถานะ: ฉบับออกแบบที่ตรวจและอนุมัติแล้ว (Step 3-4) สำหรับใช้พัฒนา Step 5-6

## 1) Problem Statement
- ผู้ใช้: นักศึกษาปี 2 ที่ต้องการเช็กคำตอบแลป/การบ้านเรื่อง N-channel JFET
- ปัญหา: การคำนวณ I_D จากสมการ Shockley มักผิดช่วง (ใช้สูตรนอกช่วง VP<=VGS<=0 หรือไม่ตรวจ cutoff/พารามิเตอร์)
- ประโยชน์: โปรแกรมช่วยคำนวณ Transfer และ Q-point แบบ self-bias พร้อมแสดงหน่วย/สถานะ/คำเตือน เพื่อให้ตรวจคำตอบได้

## 2) Scope
### Minimum Features (ทำในคาบนี้)
- คำนวณและแสดงตาราง Transfer Characteristic (I_D ตาม V_GS)
- พล็อตกราฟ I_D-V_GS พร้อมหน่วยแกน
- คำนวณ Self-bias Q-point (I_DQ, V_GSQ, V_DSQ) พร้อมสถานะ/Warning
- ตรวจ input/model validity และแปลงหน่วยความต้านทานก่อนคำนวณ

### Out of Scope
- AC analysis
- MOSFET
- Web UI
- ngspice/SPICE simulation

## 3) Functional Requirements (FR)
- FR-01: โปรแกรมรับค่า IDSS (mA), VP (V, VP<0) และช่วง/จุด VGS (V) แล้วคำนวณ I_D (mA) ตามโมเดล Shockley เฉพาะช่วง VP <= VGS <= 0
  - Input: IDSS, VP, VGS_start, VGS_end, step/จำนวนจุด, และ/หรือรายการ VGS เฉพาะจุด
  - Output: ตาราง V_GS (V), I_D (mA), Status
- FR-02: โปรแกรมแสดงกราฟ Transfer Characteristic (แกน I_D เป็น mA, แกน V_GS เป็น V) จากข้อมูลที่คำนวณได้
  - Input: ชุดข้อมูล V_GS/I_D ที่ผ่านการคำนวณ
  - Output: กราฟบนหน้าจอ/ไฟล์รูป (เช่น outputs/transfer_curve.png)
- FR-03: โปรแกรมรับค่า VDD (V), RD, RS, RG (พร้อมหน่วย Ω/kΩ/MΩ), IDSS (mA), VP (V) แล้วคำนวณ Self-bias Q-point
  - Input: VDD, RD, RS, RG, หน่วย R, IDSS, VP
  - Output: I_DQ (mA), V_GSQ (V), V_DSQ (V), Status/Warning
- FR-04: โปรแกรมตรวจความถูกต้องของช่วง/พารามิเตอร์และแสดงสถานะหรือ error ตามเงื่อนไขที่กำหนด
  - Input: ค่าพารามิเตอร์ทั้งหมด
  - Output: Valid result / Cutoff / Error / Warning (model not applicable)

## 4) Non-functional Requirements (NFR)
- NFR-01: แสดงหน่วยชัดเจนใน input/output/กราฟ (mA, V, Ω/kΩ/MΩ) และไม่ผสมหน่วยโดยไม่แปลง
- NFR-02: โปรแกรมต้องไม่แสดงผล Q-point เป็นคำตอบถูกต้องเมื่อคำตอบไม่ใช่ physical root หรือไม่ผ่านเงื่อนไขโมเดล saturation
- NFR-03: โค้ดแยกหน้าที่เป็นฟังก์ชัน/โมดูลที่อ่านง่าย (validation, transfer model, self-bias solver, display/plot)

## 5) Input / Output Contract
### Units & Conversion
- กระแส: mA
- แรงดัน: V
- ความต้านทาน input: Ω, kΩ, MΩ (เลือกจากรายการ)
- การแปลงภายในก่อนคำนวณ: แปลง R เป็น kΩ เพื่อใช้สูตร `V = I(mA) * R(kΩ)`
  - 1 kΩ = 1000 Ω
  - 1 MΩ = 1000 kΩ

### Transfer Inputs
| Name | Unit | Valid range / rule |
|---|---|---|
| IDSS | mA | > 0 |
| VP | V | < 0 (N-channel) |
| VGS_start, VGS_end | V | ใช้ค่าที่ผู้ใช้กรอกได้ แต่ต้องตรวจช่วงโมเดล |
| step หรือจำนวนจุด | V หรือ count | > 0 |
| VGS_point (optional) | V | ตรวจช่วงเหมือนกัน |

### Self-bias Inputs
| Name | Unit | Valid range / rule |
|---|---|---|
| VDD | V | > 0 (ใช้งานจริงเป็นแหล่งจ่ายบวก) |
| RD, RS, RG | value + (Ω/kΩ/MΩ) | > 0 |
| IDSS | mA | > 0 |
| VP | V | < 0 |

### Outputs
- Transfer table: `VGS (V)`, `ID (mA)`, `status`
- Transfer plot: `ID (mA)` vs `VGS (V)`
- Q-point: `IDQ (mA)`, `VGSQ (V)`, `VDSQ (V)`, `status/warning`

### Error/Warning Rules
- `IDSS <= 0` หรือ `VP >= 0` -> Error: พารามิเตอร์ไม่ถูกต้อง
- `VGS > 0` -> Error: นอกขอบเขตโมเดล Shockley (ไม่คำนวณค่านั้น)
- `VGS <= VP` -> Cutoff: `ID = 0 mA` (แสดงสถานะ Cutoff)
- Q-point root ไม่อยู่ในช่วง `VP <= VGS <= 0` -> Warning: ไม่ใช่ physical root
- `VDS < VGS - VP` -> Warning: ไม่ผ่านเงื่อนไข saturation (model not applicable)
- RG รับและแสดงผลได้ แต่ไม่ใช้คำนวณ Q-point DC (เพราะ I_G ≈ 0)

## 6) Acceptance Criteria (อย่างน้อย 4)
- AC-01 (J1): เมื่อ IDSS=8 mA, VP=-4 V, VGS=0 V -> โปรแกรมต้องได้ I_D = 8 mA
- AC-02 (Cutoff): เมื่อ IDSS=8 mA, VP=-4 V, VGS=-4 V (หรือ <= VP) -> โปรแกรมต้องแสดง I_D ≈ 0 mA และสถานะ Cutoff
- AC-03 (Invalid range): เมื่อ VGS > 0 -> โปรแกรมต้องแจ้ง error/note ว่านอกขอบเขตโมเดล และไม่ใช้สูตร Shockley คำนวณค่านั้น
- AC-04 (Self-bias normal): เมื่อ VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V -> โปรแกรมต้องแสดง I_DQ, V_GSQ, V_DSQ และตรวจว่าค่าอยู่ในช่วง physical root
- AC-05 (Model not applicable): เมื่อเปลี่ยนจาก AC-04 เป็น VDD=6 V -> โปรแกรมต้องแสดง Warning/model not applicable หากไม่ผ่านเงื่อนไข saturation

> เกณฑ์ที่ใช้ตรวจจริง: AC-01 ถึง AC-05

## 7) Architecture / Data Flow (Step 4)

```mermaid
flowchart LR
    A[User Input\nCLI/Notebook] --> B[Input Parser + Unit Converter\nmA,V and R: Ω/kΩ/MΩ -> kΩ]
    B --> C[Validator\nIDSS>0, VP<0, VGS range,\nR>0, units valid]
    C -->|valid transfer input| D[Transfer Model\nShockley: ID=IDSS*(1-VGS/VP)^2\nVP<=VGS<=0; VGS<=VP => Cutoff]
    C -->|valid self-bias input| E[Self-bias Solver\nVGS=-ID*RS, solve physical root\ncheck VDS >= VGS-VP]
    C -->|invalid| X[Error Message\nno false result]
    D --> F[Transfer Table + Plot\nID(mA) vs VGS(V)]
    E --> G[Q-point Result\nIDQ,VGSQ,VDSQ + Status/Warning]
    F --> H[User Verify\ncompare with hand calc / AC]
    G --> H
```

### Module responsibilities (data flow)
- **Input Parser + Unit Converter**: รับค่าจากผู้ใช้ (IDSS, VP, VGS sweep/points, VDD, RD/RS/RG และหน่วย) แปลงความต้านทานเป็น kΩ ก่อนคำนวณ (mA*kΩ=V)
- **Validator**: ตรวจพารามิเตอร์/ช่วง (`IDSS<=0` หรือ `VP>=0` = error, `VGS>0` = error, `VGS<=VP` = cutoff, R<=0 = error) ไม่ส่งค่าผิดไปคำนวณเป็นผลปกติ
- **Transfer Model**: คำนวณ `I_D` ตาม Shockley ในช่วง valid; ถ้า cutoff ให้คืน `I_D=0 mA` พร้อมสถานะ
- **Self-bias Solver**: ใช้ `VGS = -ID*RS` หาคำตอบที่เป็น physical root (`VP<=VGS<=0`) แล้วคำนวณ `VDS=VDD-ID*(RD+RS)`; ถ้าไม่ผ่าน `VDS>=VGS-VP` ให้เตือน model not applicable
- **Result/Plot**: แสดงตาราง VGS/ID/status, กราฟมีหน่วย, และผล Q-point พร้อม warning
- **User Verify**: นักศึกษาตรวจกับการคำนวณมือ/Acceptance Criteria

## 8) Approval
- Design reviewed and approved by me: อนุมัติเพราะแผนการรับค่า การแปลงหน่วย การตรวจช่วง Shockley และการแยกโมดูล Transfer/Self-bias พร้อม warning ตรงกับโจทย์ที่ตั้งไว้และนำไปเขียนโค้ดได้จริง
