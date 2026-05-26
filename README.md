# 99 Nine LED Lightbox Chatbot

เว็บแชทบอท Flask สำหรับร้านป้ายไฟ 99 Nine LED Lightbox  
มีหน้าแชทลูกค้า, Admin Dashboard, FAQ Manager, Unknown Questions และ Export Logs CSV

## โครงสร้างไฟล์

```text
99-nine-led-chatbot/
├── app.py
├── faq.json
├── requirements.txt
├── Procfile
├── render.yaml
├── data/
│   ├── faq.json
│   └── chat_log.txt
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── admin.html
│   ├── logs.html
│   ├── unknown.html
│   ├── add_faq.html
│   ├── faqs.html
│   └── edit_faq.html
└── static/
    ├── style.css
    ├── chat.js
    └── faq.js
```

## วิธีรันในเครื่อง

ติดตั้ง Python 3.10+ ก่อน แล้วเปิด Terminal ในโฟลเดอร์โปรเจกต์

```bash
pip install -r requirements.txt
python app.py
```

จากนั้นเปิดเว็บ:

```text
http://127.0.0.1:5000
```

## เข้าหลังบ้าน

```text
/admin
```

ค่าเริ่มต้น:

```text
Username: admin
Password: change-me-now
```

ก่อนใช้งานจริงควรเปลี่ยนผ่าน Environment Variables:

```text
ADMIN_USERNAME
ADMIN_PASSWORD
SECRET_KEY
```

## Deploy บน Render

1. อัปโหลดโฟลเดอร์นี้ขึ้น GitHub
2. เข้า Render
3. New Web Service
4. Connect GitHub repo
5. ตั้งค่า

```text
Build Command: pip install -r requirements.txt
Start Command: gunicorn app:app
```

หรือใช้ `render.yaml` ใน repo เพื่อให้ Render ตั้งค่าให้อัตโนมัติ

## หมายเหตุสำคัญ

ถ้าใช้ Render Free ไฟล์ที่ระบบเขียนเพิ่ม เช่น `data/chat_log.txt` และ `data/faq.json` อาจไม่ถาวรเมื่อ server restart/redeploy  
ถ้าต้องการใช้จริงระยะยาว แนะนำเพิ่ม Persistent Disk แล้วตั้ง Environment Variable:

```text
DATA_DIR=/var/data
```

หรือเปลี่ยนระบบจัดเก็บข้อมูลไปใช้ Database ในเวอร์ชันถัดไป
