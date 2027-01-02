@echo off
rem Windows: starts ./film with the Bash of Git for Windows, so that ./film also works in PowerShell and the command prompt.
setlocal
set "HERE=%~dp0"
set "HERE=%HERE:\=/%"
set "GITBASH="
for %%P in ("%ProgramFiles%\Git\bin\bash.exe" "%LocalAppData%\Programs\Git\bin\bash.exe" "%ProgramW6432%\Git\bin\bash.exe") do if not defined GITBASH if exist %%P set "GITBASH=%%~P"
if not defined GITBASH for /f "delims=" %%G in ('where git 2^>nul') do if not defined GITBASH if exist "%%~dpG..\bin\bash.exe" set "GITBASH=%%~dpG..\bin\bash.exe"
if not defined GITBASH (
  echo Git for Windows is missing. Install it with:  winget install --id Git.Git -e
  echo Then close this window, restart the app and try again.
  exit /b 1
)
"%GITBASH%" "%HERE%film" %*
exit /b %ERRORLEVEL%
