@echo off
title SCI 引用格式检查工具
cd /d C:\Users\admin\sci-citation-checker
echo 正在启动 SCI 引用格式检查工具...
echo 服务器运行中，关闭此窗口即可停止服务。
echo.
start "" cmd /c "timeout /t 2 /nobreak > nul && start http://localhost:5000"
C:\Users\admin\anaconda3\python.exe app.py
pause
