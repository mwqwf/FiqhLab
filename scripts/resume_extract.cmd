@echo off
chcp 65001 >nul
rem L-01 آلياً بعد تجدّد حصة Gemini المجانية: استخراج ← قفل المعرّفات ← تعاضد المصدرين ← فحص.
rem كل خطوة تتخطّى ما أُنجز، فإعادة التشغيل آمنة. السجل في factory\store\raw\pipeline.log
cd /d %~dp0..\factory
set PYTHONIOENCODING=utf-8
echo ==== %date% %time% بدء خط الإنتاج >> store\raw\pipeline.log

rem (1) استخراج المغني على أربع عمليات متوازية (يتخطّى القطع المنجزة)
del /q store\raw\ext_done_*.txt 2>nul
for /l %%i in (0,1,3) do start "" /b cmd /c "set EXTRACT_SHARD=%%i/4&& python -m fiqhlab_factory.extract faraid src:al-mughni "كتاب الفرائض" > store\raw\ext_m%%i.log 2>&1 & echo done > store\raw\ext_done_%%i.txt"
rem الانتظار بعلامات هذه العمليات وحدها، لا بمسح كل عمليات python (قد تكون لغيرنا)
:wait
timeout /t 60 /nobreak >nul
set COUNT=0
for /l %%i in (0,1,3) do if exist store\raw\ext_done_%%i.txt set /a COUNT+=1
if %COUNT% lss 4 goto wait

rem (2) قفل المعرّفات (INV-08)
python -m fiqhlab_factory.claims --lock >> store\raw\pipeline.log 2>&1

rem (3) تعاضد المصدرين: مسائل المغني ← مسائل بداية المجتهد (R1 ← R2)
python -m fiqhlab_factory.corroborate faraid bidayat_al_mujtahid al_mughni >> store\raw\pipeline.log 2>&1
python -m fiqhlab_factory.claims --lock >> store\raw\pipeline.log 2>&1

rem (4) الفحص الكامل
cd ..
"C:\Program Files\Git\bin\bash.exe" scripts/check.sh >> factory\store\raw\pipeline.log 2>&1
echo ==== %date% %time% انتهى خط الإنتاج (rc=%errorlevel%) >> factory\store\raw\pipeline.log
