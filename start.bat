@echo off
chcp 65001 >nul
title Factory ERP

echo =====================================
echo  تشغيل نظام إدارة المعامل
echo =====================================
echo.

:: قتل أي عمليات سابقة
echo جاري إيقاف العمليات السابقة ...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8001 " ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173 " ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>&1
timeout /t 2 >nul

:: تشغيل الباك إند
echo [1/2] تشغيل السيرفر ...
start "Backend" cmd /c "cd /d "%~dp0backend" && set PYTHONPATH=%~dp0backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001"
timeout /t 4 >nul

:: تشغيل الفرونت إند
echo [2/2] تشغيل الواجهة ...
start "Frontend" cmd /c "cd /d "%~dp0frontend" && npx vite --port 5173"

echo.
echo =====================================
echo  تم التشغيل بنجاح ✅
echo.
echo  السيرفر:    http://localhost:8001
echo  الواجهة:    http://localhost:5173
echo  كلمة السر:  1234
echo =====================================
echo.
echo  أغلق هذه النافذة لإيقاف جميع الخدمات
pause
