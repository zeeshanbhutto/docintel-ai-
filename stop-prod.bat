@echo off
cd /d D:\docintel-ai-starter\docintel-ai-starter
docker compose -f docker-compose.prod.yml down
echo.
echo DocIntel AI stopped.
pause