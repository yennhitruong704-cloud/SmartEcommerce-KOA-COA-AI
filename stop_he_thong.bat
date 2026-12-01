@echo off
chcp 65001 > nul
echo Đang dừng các tiến trình của hệ thống...
taskkill /F /IM SmartEcommerce.exe 2>nul
taskkill /F /IM dotnet.exe 2>nul
echo Đã tắt các tiến trình máy chủ.
pause
