# Lab 06 Validation Evidence (FET Q-Point Analyzer)

เอกสารนี้บันทึกหลักฐานการตรวจตาม Lab 06 (ER-06) โดยอ้างอิงผลจากโค้ด `src/fet_model.py` และการใช้งาน Web UI (`src/web_app.py`)

> หมายเหตุ: screenshot การใช้งาน Web UI จริงควรถ่ายเพิ่มจากเครื่องผู้ใช้ (หน้าเว็บ `http://127.0.0.1:8000`) เพื่อแนบเป็นหลักฐานการใช้งานจริง

## 1) Coverage (EE01–EE09)

ระบบรองรับกรณีตามใบงานครบ:
- EE01 JFET / Fixed Bias
- EE02 JFET / Self-Bias
- EE03 JFET / Voltage-Divider Bias
- EE04 d-MOSFET / Fixed Bias
- EE05 d-MOSFET / Self-Bias
- EE06 d-MOSFET / Voltage-Divider Bias
- EE07 e-MOSFET / Fixed Bias
- EE08 e-MOSFET / Voltage-Divider Bias
- EE09 e-MOSFET / Drain-to-Gate Feedback

หลักฐานในโค้ด: `SUPPORTED_CASES` และ `preset_cases()` ใน `src/fet_model.py`, ตัวเลือก preset/กรณีใน `web/index.html`

## 2) Equation consistency (อย่างน้อย 3 ตัวอย่าง ครอบคลุม 3 ชนิด)

หน่วยที่ใช้: V, kΩ, mA, mA/V² (ดังนั้น mA·kΩ = V)

### 2.1 EE02 (JFET, Self-Bias)
Input: VDD=15 V, RD=2 kΩ, RS=1 kΩ, RG=1 MΩ, IDSS=8 mA, VP=-4 V

สมการ:
- Self-bias: `VGS = -ID*RS`
- Shockley: `ID = IDSS*(1 - VGS/VP)^2`
- วงจร: `VS = ID*RS`, `VD = VDD - ID*RD`, `VDS = VD - VS`

คำนวณมือ (จุดที่สอดคล้อง):
- ลอง `VGS = -2 V` => `ID = 8*(1 - (-2)/(-4))^2 = 8*(1 - 0.5)^2 = 8*(0.25) = 2 mA`
- จาก bias: `VGS = -ID*RS = -(2)*(1) = -2 V` (สอดคล้อง)
- `VS = 2*1 = 2 V`, `VD = 15 - 2*2 = 11 V`, `VDS = 11 - 2 = 9 V`

ผลจากโปรแกรม: `IDQ=2.0 mA, VGSQ=-2.0 V, VDSQ=9.0 V, VG=0 V, VS=2.0 V, VD=11.0 V, Status=OK`

### 2.2 EE04 (d-MOSFET, Fixed Bias)
Input: VDD=15 V, RD=0.5 kΩ, RS=0 kΩ, VG=+1 V, IDSS=8 mA, VP=-4 V

สมการ:
- Fixed bias (RS=0): `VGS = VG = 1 V`
- Shockley: `ID = IDSS*(1 - VGS/VP)^2`
- `VDS = VDD - ID*RD` (เพราะ RS=0)

คำนวณมือ:
- `ID = 8*(1 - 1/(-4))^2 = 8*(1 + 0.25)^2 = 8*(1.5625) = 12.5 mA`
- `VDS = 15 - (12.5*0.5) = 15 - 6.25 = 8.75 V`

ผลจากโปรแกรม: `IDQ=12.5 mA, VGSQ=1.0 V, VDSQ=8.75 V, VG=1.0 V, VS=0 V, VD=8.75 V, Status=OK`

### 2.3 EE08 (e-MOSFET, Voltage-Divider Bias)
Input: VDD=15 V, RD=2 kΩ, RS=0.5 kΩ, R1=200 kΩ, R2=100 kΩ, VT=2 V, K=0.5 mA/V²

สมการ:
- Divider: `VG = VDD*R2/(R1+R2)`
- Bias: `VGS = VG - ID*RS`
- e-MOSFET: `ID = K*(VGS - VT)^2` (เมื่อ `VGS > VT`)
- `VDS = VDD - ID*(RD+RS)`

คำนวณมือ:
- `VG = 15*100/(200+100) = 15*1/3 = 5 V`
- ลอง `VGS = 4 V` => `ID = 0.5*(4-2)^2 = 0.5*4 = 2 mA`
- ตรวจ bias: `VGS = VG - ID*RS = 5 - (2*0.5) = 5 - 1 = 4 V` (สอดคล้อง)
- `VS = 2*0.5 = 1 V`, `VD = 15 - 2*2 = 11 V`, `VDS = 11 - 1 = 10 V`
- ตรวจ saturation: `VDS = 10 V >= VGS-VT = 2 V` ผ่าน

ผลจากโปรแกรม: `IDQ=2.0 mA, VGSQ=4.0 V, VDSQ=10.0 V, VG=5.0 V, VS=1.0 V, VD=11.0 V, Status=OK`

## 3) Graphical Q-point (การตรวจบนเว็บ)

การตรวจบน Web UI:
- กราฟ A (`Transfer Curve + Bias Line`) ต้องได้จุดตัดเดียวกับค่า `VGSQ, IDQ` ที่แสดงในผลลัพธ์
- กราฟ B (`DC Drain Load Line + Q`) ต้องได้จุด `VDSQ, IDQ` อยู่บนเส้นโหลด `VDS = VDD - ID*(RD+RS)`
- เมื่อเปลี่ยน input ค่า Q และกราฟต้องเปลี่ยนตามทันที (ไม่มีค่าค้าง)

กรณีตรวจที่แนะนำ (ถ่าย screenshot):
- EE02: จุดตัดควรอยู่ที่ (-2 V, 2 mA) และ load-line point ที่ (9 V, 2 mA)
- EE04: จุดตัดที่ (1 V, 12.5 mA)
- EE08: จุดตัดที่ (4 V, 2 mA) และ load-line point ที่ (10 V, 2 mA)

## 4) Sensitivity study (เปลี่ยนพารามิเตอร์แล้วอธิบาย)

### 4.1 EE03 (JFET Voltage Divider) เปลี่ยน RS
ฐาน: VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=-4
- ผลฐาน: `IDQ=4.127 mA, VGSQ=-1.127 V, VDSQ=6.746 V`

เปลี่ยนเป็น `RS=2 kΩ`:
- ผลใหม่: `IDQ=2.404 mA, VGSQ=-1.807 V, VDSQ=7.789 V`

อธิบาย: เมื่อเพิ่ม RS เส้น bias feedback ทำให้สำหรับกระแสเดิม `VGS` ต้องติดลบมากขึ้น (`VGS=VG-ID*RS`) ทำให้จุดตัดเลื่อนลงไปทางกระแสน้อยลง (`IDQ` ลดลง) และ `VDS` เพิ่มขึ้นเพราะแรงดันตกคร่อมตัวต้านทานรวมลดลงจากกระแสที่ลดลง

### 4.2 EE07 (e-MOSFET Fixed Bias) เปลี่ยน VG เทียบ VT
ฐาน: VDD=15, RD=2, RS=0, VG=4, VT=2, K=1
- ผลฐาน: `VGSQ=4 V, IDQ=4 mA, VDSQ=7 V, Status=OK`

เปลี่ยนเป็น `VG=1.5 V` (ต่ำกว่า VT):
- ผลใหม่: `VGSQ=1.5 V, IDQ=0 mA, VDSQ=15 V, Status=CUTOFF`

อธิบาย: e-MOSFET จะนำกระแสเมื่อ `VGS > VT` เท่านั้น เมื่อ VG ลดต่ำกว่า VT อุปกรณ์เข้าสู่ cutoff จึงไม่มี drain current และ `VD` ถูกดึงขึ้นใกล้ `VDD`

## 5) Model limit / warning case

### 5.1 EE02 แต่ลด VDD ให้ต่ำ (region ไม่ผ่าน saturation)
Input: VDD=6 V, RD=2 kΩ, RS=1 kΩ, RG=1 MΩ, IDSS=8 mA, VP=-4 V

ผลจากโปรแกรม:
- `IDQ=2.0 mA, VGSQ=-2.0 V, VDSQ=0.0 V`
- `Status=WARNING`
- `Region=Outside saturation model assumption`
- Warning: `VDS < VGS-VP` (เงื่อนไข saturation ไม่ผ่าน) จึงไม่ควรยืนยันว่าเป็น Q-point ที่ใช้ Shockley/square-law saturation ได้

อธิบาย: จุดตัดสมการ DC ยังให้ค่าเดียวกันทางคณิตศาสตร์บางส่วน แต่ค่าที่ได้ไม่ผ่านเงื่อนไข saturation (`VDS >= VGS-VP`) ดังนั้นระบบต้องเตือนและไม่ยืนยันผลว่าใช้งานได้ตามโมเดลนี้

## 6) วิธีรันเว็บ (สำหรับเก็บ screenshot หลักฐาน)

```powershell
cd "C:\Users\B6829162\Documents\jfet-analyzer"
py src/web_app.py
```
เปิด `http://127.0.0.1:8000` แล้วทดสอบกรณี EE01–EE09, ปรับค่า, และจับภาพหน้าจอผลลัพธ์/กราฟ
