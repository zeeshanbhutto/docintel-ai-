@echo off
cd /d D:\docintel-ai-starter\docintel-ai-starter
docker compose -f docker-compose.prod.yml up -d
echo.
echo DocIntel AI is running:
echo Frontend: http://localhost:3000
echo Backend:  http://localhost:8000/health
pause