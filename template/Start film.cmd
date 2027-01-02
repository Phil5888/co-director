@echo off
rem Double-click: starts render queue and review tool (./film start) and opens the browser. Leave the window open.
cd /d "%~dp0"
title Film: review and queue
call film.cmd start
if errorlevel 1 echo Something went wrong. Send these lines to the assistant.
pause
