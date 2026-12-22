# FET Bias & Q-Point Analyzer (Lab 06 ต่อยอดจาก Lab 05)

โปรเจกต์เดี่ยวรายวิชา ENG29 2121 (ต่อยอดจาก Lab 5) สำหรับวิเคราะห์ DC Bias และ Q-point ของทรานซิสเตอร์ FET ผ่าน Web UI

## รองรับกรณี EE01–EE09
- JFET (N-channel): Fixed / Self-bias / Voltage-Divider (`EE01-EE03`)
- d-MOSFET (N-channel): Fixed / Self-bias / Voltage-Divider (`EE04-EE06`)
- e-MOSFET (N-channel): Fixed / Voltage-Divider / Drain-to-Gate Feedback (`EE07-EE09`)

## ฟีเจอร์
- เลือกชนิดอุปกรณ์ + วิธีไบอัส + ใส่พารามิเตอร์ (มี preset EE01–EE09 และแก้ค่าเองได้)
- คำนวณจากอินพุตปัจจุบันจริง (อัปเดตทันทีเมื่อแก้ค่า)
- แสดง `IDQ, VGSQ, VDSQ` และ `VG, VS, VD` พร้อมสถานะ/หมายเหตุ
- แสดงสมการเชิงสัญลักษณ์ตามอุปกรณ์และวงจรที่เลือก
- กราฟ Transfer curve + bias line + จุด Q และกราฟ DC drain load line + จุด Q
- ตรวจเงื่อนไขโมเดล (Shockley / square-law), physical root, cutoff, และ saturation warning

## โครงสร้างโปรเจกต์
```text
jfet-analyzer/
├── README.md
├── src/
│   ├── fet_model.py       # โมเดลคำนวณ Q-point (EE01-EE09) + ตรวจ cutoff/region
│   ├── web_app.py         # เว็บเซิร์ฟเวอร์ (stdlib) + API
│   ├── jfet_model.py      # (Lab 05) transfer model
│   ├── transfer_cli.py    # (Lab 05) CLI transfer
│   ├── self_bias.py       # (Lab 05) self-bias solver
│   └── self_bias_cli.py   # (Lab 05) self-bias CLI
├── web/
│   └── index.html         # Web UI
├── docs/
│   ├── lab06_validation.md # หลักฐานตรวจ ER-06
│   ├── ideas.md           # Lab 05 ideas
│   ├── design.md          # Lab 05 design
│   └── validation.md      # Lab 05 validation
└── outputs/
```

## วิธีรัน Web UI (Lab 06)
ข้อกำหนด: Python 3 (ใช้คำสั่ง `py` บน Windows) ไม่ต้องติดตั้งไลบรารีเพิ่ม

```powershell
cd "C:\Users\B6829162\Documents\jfet-analyzer"
py src/web_app.py
```

เปิดเบราว์เซอร์ที่:
- `http://127.0.0.1:8000`

หยุดเซิร์ฟเวอร์ด้วย `Ctrl+C`  
ถ้าแก้โค้ดแล้วหน้าไม่เปลี่ยน ให้กด `Ctrl+F5`

## วิธีใช้งาน
1. เลือก Preset (EE01–EE09) หรือเลือกชนิด FET/วิธีไบอัสเอง
2. ปรับค่าพารามิเตอร์ (VDD, RD, RS, R1/R2, VG, IDSS/VP หรือ VT/K)
3. ดูผล `IDQ, VGSQ, VDSQ, VG, VS, VD` และสถานะ (`OK / CUTOFF / WARNING / ERROR`)
4. ดูกราฟจุดตัด Transfer-Bias และ DC Load Line
5. กดเปิด Step 2 เพื่อดูสมการ symbolic และรูปวงจรอ้างอิง

## หลักฐานตรวจสอบ (Lab 06)
ดู `docs/lab06_validation.md` ซึ่งมี:
- Coverage EE01–EE09
- Equation consistency 3 ตัวอย่าง (JFET/d-MOSFET/e-MOSFET) เทียบคำนวณมือ
- Sensitivity study (เปลี่ยน RS / เปลี่ยน VG เทียบ VT)
- Model limit case (Cutoff และ VDS ไม่ผ่านเงื่อนไข saturation)

หมายเหตุ: ควรถ่าย screenshot หน้าเว็บจริงเพิ่มเติม (กรณี EE01–EE09, กราฟ Q-point, กรณี warning/cutoff) เพื่อแนบเป็นหลักฐานการใช้งานจริง

## วิธีรัน CLI เดิม (Lab 05)
```powershell
py src/transfer_cli.py --idss 8 --vp -4 --vgs-start -4 --vgs-end 0 --step 0.5 --points -2
py src/self_bias_cli.py --vdd 15 --rd 2 --rd-unit kohm --rs 1 --rs-unit kohm --rg 1 --rg-unit Mohm --idss 8 --vp -4
```

## หมายเหตุหน่วย
- แรงดัน: `V`
- กระแส: `mA`
- ความต้านทาน: `kΩ`
- ค่าคงที่ e-MOSFET: `mA/V²`
- ความสัมพันธ์หน่วย: `mA * kΩ = V`
