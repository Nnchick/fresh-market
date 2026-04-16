@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  Django будет доступен в Wi-Fi по адресу http://ВАШ_IP:8000
echo  Узнайте IP: ipconfig ^(IPv4-адрес беспроводной сети^)
echo  Остановка: Ctrl+C
echo.
python manage.py runserver 0.0.0.0:8000
pause
