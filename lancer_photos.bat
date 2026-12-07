@echo off
rem Lance le telechargement des photos par double-clic ; la sortie est copiee dans photos_log.txt.
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PY=python
where python >nul 2>nul || set PY=py -3
%PY% -c "import httpx" >nul 2>nul || %PY% -m pip install httpx
%PY% telecharger_photos.py > photos_log.txt 2>&1
echo FIN code=%ERRORLEVEL% >> photos_log.txt
type photos_log.txt
echo.
echo Telechargement termine. Vous pouvez fermer cette fenetre.
pause
