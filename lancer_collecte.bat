@echo off
rem Lance la collecte (etape 1) par double-clic ; la sortie est copiee dans collecte_log.txt.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py -3
echo Interpreteur utilise : %PY% > collecte_log.txt
%PY% --version >> collecte_log.txt 2>&1
%PY% -c "import httpx" >nul 2>nul || %PY% -m pip install httpx >> collecte_log.txt 2>&1
%PY% etape1_collecte.py >> collecte_log.txt 2>&1
echo FIN code=%ERRORLEVEL% >> collecte_log.txt
type collecte_log.txt
echo.
echo Collecte terminee. Vous pouvez fermer cette fenetre.
pause
