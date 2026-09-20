# 🚀 How to Start the App

## One-Command (using start.py)

```powershell
cd C:\Users\aman1\Desktop\IoT\School_Of_Polytechnic\3rd_year\j1p24k1
python start.py
```

> Press `Ctrl+C` to stop both servers.

---

## Manual (two terminals)

### Terminal 1 — Backend

```powershell
cd C:\Users\aman1\Desktop\IoT\School_Of_Polytechnic\3rd_year\j1p24k1\backend
python -m uvicorn main:app --reload
```

### Terminal 2 — Frontend

```powershell
cd C:\Users\aman1\Desktop\IoT\School_Of_Polytechnic\3rd_year\j1p24k1\frontend
npm run dev
```

---

## URLs

| Service  | URL                      |
|----------|--------------------------|
| Frontend | http://localhost:5173     |
| Backend  | http://localhost:8000     |
| API Docs | http://localhost:8000/docs|

## Login Credentials

| Role    | ID         | Password      |
|---------|------------|---------------|
| Admin   | admin      | admin         |
| Teacher | 12345      | Ritesh@1234   |
| Student | 12407347   | Aman@1234     |
| Student | 12401883   | Chandni@1234  |
| Student | 12406752   | Suhaan@1234   |

## ESP32-CAM Setup

Edit `backend/.env` and change:

```
CAMERA_SOURCE=http://<YOUR_ESP32_IP>:81/stream
```

## 📱 Mobile Access (Same WiFi)

Your PC's current IP: **192.168.0.101**

1. Connect your phone to the **same WiFi** as your PC
2. Open your phone's browser and go to:

| Service  | Mobile URL                              |
|----------|-----------------------------------------|
| Frontend | http://192.168.0.101:5173               |
| Backend  | http://192.168.0.101:8000               |

> All features work on mobile: Admin Dashboard, Add Student (auto-trains face model), Live ESP32-CAM feed, Attendance Sessions, etc.

> **Note:** If your PC's IP changes, update `CORS_ORIGINS` in `backend/.env` with the new IP.
