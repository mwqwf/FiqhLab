# L-01 آلياً بعد تجدّد حصة Gemini المجانية: استخراج ← قفل المعرّفات ← تعاضد المصدرين ← فحص.
# كل خطوة تتخطّى ما أُنجز، فإعادة التشغيل آمنة. السجل في factory\store\raw\pipeline.log
# (كُتب بـPowerShell لا cmd: أوامر cmd تتعثّر بالنصّ العربي في الملف نفسه.)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$factory = Join-Path $root 'factory'
$log = Join-Path $factory 'store\raw\pipeline.log'
$env:PYTHONIOENCODING = 'utf-8'
function Note($m) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $m" | Out-File -FilePath $log -Append -Encoding utf8 }

Note '==== بدء خط الإنتاج'
Set-Location $factory

# (1) استخراج المغني على أربع عمليات متوازية (تتخطّى القطع المنجزة)
$jobs = 0..3 | ForEach-Object {
    Start-Job -ArgumentList $factory, $_ -ScriptBlock {
        param($dir, $i)
        Set-Location $dir
        $env:PYTHONIOENCODING = 'utf-8'
        $env:EXTRACT_SHARD = "$i/4"
        python -m fiqhlab_factory.extract faraid src:al-mughni 'كتاب الفرائض' *> "store\raw\ext_m$i.log"
    }
}
$jobs | Wait-Job -Timeout 10800 | Out-Null
$jobs | Remove-Job -Force
$parts = @(Get-ChildItem (Join-Path $root 'claims\faraid') -Filter 'al_mughni.*' -ErrorAction SilentlyContinue).Count
Note "انتهى الاستخراج — قطع المغني: $parts"

# (2) تعاضد المصدرين قبل القفل: المطابقة تدمج مسائل وتنقل معرّفات، والقفل بعدها لا قبلها
python -m fiqhlab_factory.corroborate faraid bidayat_al_mujtahid al_mughni *>> $log

# (3) ترجمة ما لم يُترجم بعدُ (M3.9): تُكتب المتحقَّقة وحدها، والمرفوض في طابورٍ بسببه
python -m fiqhlab_factory.translate faraid --limit 40 *>> $log

# (4) قفل المعرّفات (INV-08) بعد أن استقرّت
python -m fiqhlab_factory.claims --lock *>> $log

# (5) الفحص الكامل
Set-Location $root
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
& 'C:\Program Files\Git\bin\bash.exe' scripts/check.sh *>> $log
Note "==== انتهى خط الإنتاج (فحص: $LASTEXITCODE)"
