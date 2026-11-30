@echo off
chcp 65001 >nul
setlocal

REM ============================================================
REM  nRF52 无线 DAPLink 一键刷写（无需 JLink / 无需拖拽 UF2）
REM  用法:  flash.bat [固件.uf2]
REM  不给参数时，默认使用 ..\firmware\wireless_daplink_v7.1.1_hs_pins.uf2
REM ============================================================

set "HERE=%~dp0"
set "FW=%~1"
if "%FW%"=="" set "FW=%HERE%..\firmware\wireless_daplink_v7.1.1_hs_pins.uf2"

if not exist "%FW%" (
    echo [错误] 找不到固件: %FW%
    pause
    exit /b 1
)

set "PY="
where py >nul 2>nul && set "PY=py"
if "%PY%"=="" ( where python >nul 2>nul && set "PY=python" )
if "%PY%"=="" (
    echo [错误] 没找到 Python，请先安装 Python 3 并勾选 Add to PATH
    pause
    exit /b 1
)

echo [1/2] UF2 -> BIN 转换
%PY% "%HERE%uf2_to_bin.py" "%FW%" "%HERE%app.bin"
if errorlevel 1 (
    echo [错误] 转换失败
    pause
    exit /b 1
)

echo.
echo [2/2] 串口 DFU 刷写
%PY% "%HERE%dfu_flash.py" "%HERE%app.bin"
if errorlevel 1 (
    echo.
    echo [失败] 请检查：
    echo   1^) 板子 USB 是否插好（数据线，不是充电线）
    echo   2^) 是否被其他程序占用串口（串口助手 / 上位机工具先关掉）
    echo   3^) 重新插拔板子再试一次
    pause
    exit /b 1
)

echo.
echo 刷写完成。板子会自动重启，稍等几秒看是否出现 WIRELESSDAP 盘和 CMSIS-DAP 设备。
pause
