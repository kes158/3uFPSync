@echo off
setlocal
cd /d "%~dp0"

if not exist "run.py" goto missing_files
if not exist "requirements.txt" goto missing_files
if not exist "apps\LocalDevVPN_1.3.0.c1f2.ipa" goto missing_files

echo 3uFPSync - Windows installer
echo Connect and unlock your iPhone, then accept its Trust prompt.
echo iTunes for Windows must be installed for Apple Mobile Device Service.
echo.

call :find_python
if defined PYTHON goto python_ready

where winget >nul 2>&1
if errorlevel 1 (
    echo Python 3.13 is missing and winget is unavailable.
    echo Install Python 3.13 from https://www.python.org/downloads/ and rerun this file.
    goto failed
)
echo Python 3.13 is not installed. Installing Python 3.13 now...
winget install --id Python.Python.3.13 --exact --source winget --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto failed
call :find_python
if not defined PYTHON (
    echo Python installation finished, but Python 3.13 could not be found.
    goto failed
)
echo Python 3.13 is ready. Continuing installation...

:python_ready
if not exist ".venv313\Scripts\python.exe" (
    echo Creating Python 3.13 environment...
    "%PYTHON%" -m venv .venv313
    if errorlevel 1 goto failed
)

echo Installing dependencies...
".venv313\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

echo Checking the connected iPhone...
".venv313\Scripts\pymobiledevice3.exe" usbmux list
if errorlevel 1 goto failed
".venv313\Scripts\pymobiledevice3.exe" apps list
if errorlevel 1 goto failed

echo Running FairPlay sync and LocalDevVPN installation...
".venv313\Scripts\python.exe" run.py %*
if errorlevel 1 goto failed
echo.
echo Script finished. Check the iPhone for LocalDevVPN.
pause
exit /b 0

:missing_files
echo Required files are missing. Extract the entire repository ZIP first,
echo then run this file from the extracted folder.
:failed
echo.
echo Installation stopped. Keep this window open and share the error above if you need help.
pause
exit /b 1

:find_python
set "PYTHON="
for /f "delims=" %%P in ('py -3.13 -c "import sys; print(sys.executable)" 2^>nul') do set "PYTHON=%%P"
if defined PYTHON exit /b 0
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if defined PYTHON exit /b 0
if exist "%ProgramFiles%\Python313\python.exe" set "PYTHON=%ProgramFiles%\Python313\python.exe"
if defined PYTHON exit /b 0
for %%K in (HKCU HKLM) do for /f "tokens=2,*" %%A in ('reg query "%%K\Software\Python\PythonCore\3.13\InstallPath" /ve 2^>nul ^| findstr "REG_SZ"') do if exist "%%Bpython.exe" set "PYTHON=%%Bpython.exe"
exit /b 0
