# Validation Report (Step 7)

โปรแกรม: JFET Analyzer (N-channel, Shockley + Self-bias DC)  
รูปแบบหน่วย: mA, V, kOhm (รับความต้านทานเป็น ohm/kOhm/MOhm แล้วแปลงก่อนคำนวณ)

## วิธีตรวจ
- รันโปรแกรมจริงด้วย CLI (`py src/transfer_cli.py ...`, `py src/self_bias_cli.py ...`)
- เปรียบเทียบค่าที่ได้กับการคำนวณมือจากสมการใน `design.md`
- บันทึกผลแบบ Input -> Expected -> Observed -> PASS/FAIL

## ตารางผลทดสอบ (อย่างน้อย 4 เคส)

| Case | Input | Expected (จากทฤษฎี/เกณฑ์) | Observed (จากโปรแกรม) | PASS/FAIL |
|---|---|---|---|---|
| J1 (Transfer) | IDSS=8 mA, VP=-4 V, VGS=0 V | ID = 8 mA (ที่ VGS=0 ต้องได้ IDSS) | ID=8 mA, Status=OK | PASS |
| J3 (Transfer) | IDSS=8 mA, VP=-4 V, VGS=-2 V | ID = 2 mA | ID=2 mA, Status=OK | PASS |
| J4 (Self-bias) | VDD=15 V, RD=2 kOhm, RS=1 kOhm, RG=1 MOhm, IDSS=8 mA, VP=-4 V | ได้ physical root ในช่วง VP<=VGS<=0; คำนวณได้ IDQ,VGSQ,VDSQ และผ่านเงื่อนไข saturation | IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, VS=2 V, VD=11 V, Status=OK | PASS |
| J5 (Self-bias warning) | VDD=6 V, RD=2 kOhm, RS=1 kOhm, RG=1 MOhm, IDSS=8 mA, VP=-4 V | โมเดลไม่ครอบคลุม/ไม่ผ่าน saturation -> ต้องแสดง Warning (ไม่ใช่ success ปกติ) | IDQ=2 mA, VGSQ=-2 V, VDSQ=0 V, Status=WARNING, Warning: `VDSQ=0 V < VGSQ-VP=2 V` (model not applicable) | PASS |

## คำนวณมืออ้างอิง (อย่างน้อย 1 Transfer + 1 Self-bias)

### Transfer (J3)
สูตร Shockley (ช่วง VP <= VGS <= 0):  
`ID = IDSS * (1 - VGS/VP)^2`

แทนค่า: IDSS=8 mA, VP=-4 V, VGS=-2 V  
`ID = 8 * (1 - (-2)/(-4))^2 = 8 * (1 - 0.5)^2 = 8 * (0.25) = 2 mA`

ตรงกับผลโปรแกรม: `ID=2 mA` (PASS)

### Self-bias (J4)
สูตร self-bias DC:
- `VGS = -ID * RS`
- `ID = IDSS * (1 - VGS/VP)^2`
- `VDS = VDD - ID*(RD + RS)`

แทนค่า: VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V

จาก `VGS = -ID*RS = -1*ID` (เพราะ RS=1 kOhm และ mA*kOhm=V)  
ลอง physical root ที่ `VGS = -2 V`:
- `ID = 8 * (1 - (-2)/(-4))^2 = 8 * (0.5)^2 = 2 mA`
- ตรวจสมการ self-bias: `VGS = -ID*RS = -(2)*(1) = -2 V` (สอดคล้อง)

คำนวณจุดทำงาน:
- `IDQ = 2 mA`
- `VGSQ = -2 V` (อยู่ในช่วง VP<=VGS<=0 จึงเป็น physical root)
- `VDSQ = 15 - 2*(2+1) = 15 - 6 = 9 V`

ตรวจเงื่อนไข saturation (N-channel):  
`VDS >= VGS - VP` -> `9 >= (-2) - (-4)` -> `9 >= 2` (ผ่าน)

ตรงกับผลโปรแกรม: `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, Status=OK` (PASS)

## หมายเหตุ/ข้อจำกัด
- J5 ให้ผล IDQ/VGSQ เดิมจากการแก้สมการโหลดไลน์กับ Shockley แต่สถานะเป็น WARNING เพราะไม่ผ่านเงื่อนไข saturation ของโมเดลที่ใช้ใน Lab นี้ จึงไม่รายงานว่าเป็น Q-point ที่เชื่อถือได้แบบปกติ
- โปรแกรมรองรับหน่วยความต้านทาน ohm/kOhm/MOhm โดยแปลงเป็น kOhm ก่อนคำนวณ (mA*kOhm=V)
- RG รับเป็นอินพุตและแสดงผลได้ แต่ไม่ใช้คำนวณ Q-point DC เพราะสมมติ IG ≈ 0

## คำสั่งที่ใช้รันทดสอบ
```powershell
py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5 --points -2
py src/transfer_cli.py --idss 8 --vp -4 --vgs-start 0 --vgs-end 0 --step 1 --points 0
py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -2 --vgs-end -2 --step 1 --points -2
py src/self_bias_cli.py --vdd 15 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
py src/self_bias_cli.py --vdd 6  --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
```
