@echo off
chcp 65001 >nul
rem L-01: استئناف استخراج المغني بعد تجدّد حصة Gemini المجانية (يتخطّى القطع المنجزة)
cd /d %~dp0..\factory
set PYTHONIOENCODING=utf-8
for /l %%i in (0,1,3) do start "" /b cmd /c "set EXTRACT_SHARD=%%i/4&& python -m fiqhlab_factory.extract faraid src:al-mughni "كتاب الفرائض" > store\raw\ext_m%%i.log 2>&1"
