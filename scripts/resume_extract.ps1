# L-01 آلياً بعد تجدّد حصة Gemini المجانية: استخراج ← تعاضد المصدرين ← ترجمة ← قفل المعرّفات ← فحص.
# كل خطوة تتخطّى ما أُنجز، فإعادة التشغيل آمنة. السجل في factory\store\raw\pipeline.log
# (كُتب بـPowerShell لا cmd: أوامر cmd تتعثّر بالنصّ العربي في الملف نفسه.)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$factory = Join-Path $root 'factory'
$log = Join-Path $factory 'store\raw\pipeline.log'
$env:PYTHONIOENCODING = 'utf-8'
# ترميز السجلّ: بلا هذا يُكتب ناتجُ بايثون مشوّهاً فلا يُقرأ صباحاً
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Text.UTF8Encoding]::new($false)
function Run($what) { & ([scriptblock]::Create($what)) 2>&1 | Out-File -FilePath $log -Append -Encoding utf8 }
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

# (1ب) إصلاح «شرطٌ يقرأ متغيّراً ليس من المسألة»: علّةُ مصنعٍ لا حسمٌ بشريّ،
#      تُعلَن المتغيّراتُ الغائبة ثم يمرّ القولُ على التدقيق العاديّ (M3.6).
Run 'python -m fiqhlab_factory.repair faraid'
Run 'python -m fiqhlab_factory.trust --reindex'

# (1ب١) إعادةُ استخراجِ المقتطفات التي لم تُلصق («غير موجود» و«يعبر عنواناً»):
#       تُعاد قراءةُ صفحتها وحدها ويُنسخ المقتطفُ من مقطعٍ واحد، ثم المسارُ العاديّ.
#       وبندٌ قال النموذجُ مرّتين إنّ صفحته لا تدلّ عليه يُحوَّل إلى الإنسان ولا يُعاد سؤاله.
Run 'python -m fiqhlab_factory.reextract faraid'

# (1ب٢) نصوصُ قيم المتغيّرات المعدودة (INV-11): القيمةُ تُعرض نصّاً لا رمزاً لاتينياً.
#       حارسُ الشحن في `pack.py` يمنع الحزمة حتى تكتمل، وهذا الشوط يملؤها شيئاً فشيئاً.
Run 'python -m fiqhlab_factory.repair values faraid'

# (1د) التحكيم الآليّ في الطابور (D-048): نموذجٌ ثالثٌ يرى سياقَ الصفحة واعتراضَ المدقّق.
#      وقبله معايرةٌ بدعاوى مزوّرة: حَكَمٌ لا يميّز التزوير يُوقَف شوطُه.
Run 'python -m fiqhlab_factory.adjudicate faraid'
Run 'python -m fiqhlab_factory.trust --reindex'

# (1ج) كتبُ المذاهب الثلاثة (D-047): قراءةٌ بصرية ← مخزن ← استخراج، كتاباً بعد كتاب.
#      تُقدَّم على الترجمة في ترتيب الحصة: المحتوى أوّلاً، والترجمة تلحق.
$booksScript = Join-Path $PSScriptRoot 'books_pipeline.ps1'
Run "& '$booksScript'"

# (2) تعاضد المصدرين قبل القفل: المطابقة تدمج مسائل وتنقل معرّفات، والقفل بعدها لا قبلها
Run 'python -m fiqhlab_factory.corroborate faraid bidayat_al_mujtahid al_mughni'

# (3) ترجمة ما لم يُترجم بعدُ (M3.9): تُكتب المتحقَّقة وحدها، والمرفوض في طابورٍ بسببه
Run 'python -m fiqhlab_factory.translate faraid --limit 40'

# (4) قفل المعرّفات (INV-08) بعد أن استقرّت
Run 'python -m fiqhlab_factory.claims --lock'

# (5) الفحص الكامل
Set-Location $root
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
Run '& ''C:\Program Files\Git\bin\bash.exe'' scripts/check.sh'
Note "==== انتهى خط الإنتاج (فحص: $LASTEXITCODE)"
