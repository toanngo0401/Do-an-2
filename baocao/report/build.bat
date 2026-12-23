@echo off
rem Bien dich du so luot: muc luc, danh sach hinh/bang, ?? va tai lieu tham khao
cd /d %~dp0
latexmk -C main.tex
latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex
if errorlevel 1 (echo LOI: xem main.log & exit /b 1)
copy /y main.pdf ..\BaoCao_BitBLT.pdf
