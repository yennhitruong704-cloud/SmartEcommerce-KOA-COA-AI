@echo off
echo ===============================================================================
echo   HE THONG GOI Y THUONG MAI DIEN TU (KOA/COA + CF) - KHOI CHAY HE THONG
echo ===============================================================================
echo.
echo [1/3] Dang khoi dong AI Backend (Python Flask - Port 5000)...
pushd "%~dp0AI_Backend"
if exist ".venv\Scripts\python.exe" (
    start "AI Backend (Flask Port 5000)" cmd /k ".venv\Scripts\python.exe app.py"
) else (
    start "AI Backend (Flask Port 5000)" cmd /k "python app.py"
)
popd
echo [2/3] Cho 4 giay de AI Engine nap mo hinh...
timeout /t 4 /nobreak > nul
echo [3/3] Dang khoi dong Website E-Commerce (ASP.NET Core - Port 5001)...
pushd "%~dp0SmartEcommerce"
start "Website E-Commerce (ASP.NET Core Port 5001)" cmd /k "dotnet run"
popd
echo.
echo Dang mo trinh duyet tai dia chi: http://localhost:5001 ...
timeout /t 4 /nobreak > nul
start http://localhost:5001
echo.
echo ===============================================================================
echo   HE THONG DA DUOC KHOI DONG THANH CONG!
echo   - AI Backend API : http://localhost:5000/health
echo   - Website Demo   : http://localhost:5001
echo   - Tai khoan Khach hang : customer1 / Password123@
echo   - Tai khoan Quan tri   : admin1    / Password123@
echo ===============================================================================
pause