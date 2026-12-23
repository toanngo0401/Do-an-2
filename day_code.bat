@echo off
cd /d "%~dp0"
if not exist .git (echo LOI: hay dat tep nay trong thu muc Do-an-2-moi & pause & exit /b 1)
findstr /c:"a_wr_addr_match" code\tb\bitblt_sva.sv >nul || (echo LOI: tb chua phai ban moi, hay giai nen lai day_code.zip & pause & exit /b 1)
findstr /c:"SVA violations: 1482658" code\chenloi.txt >nul && echo CANH BAO: code\chenloi.txt van la so lieu CU, chua khop bao cao.

git rm -r -q --cached .
git add -A
git commit -m "Cap nhat testbench, them README va .gitignore, don kho"
if errorlevel 1 (echo LOI khi commit & pause & exit /b 1)
echo.
git ls-files code/tb code/rtl
echo.
echo Nhan phim bat ky de day len GitHub, hoac dong cua so de huy.
pause >nul
git push
if errorlevel 1 (echo PUSH LOI: chup man hinh gui lai) else (echo DA DAY XONG)
pause
