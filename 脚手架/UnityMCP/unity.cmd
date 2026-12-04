@echo off
setlocal
if not exist "%UNITY_EDITOR%" (
    echo Set UNITY_EDITOR to the full path of the project's Unity.exe. 1>&2
    exit /b 2
)
"%UNITY_EDITOR%" %*
exit /b %errorlevel%
