﻿# خطُّ كتب المذاهب (D-047): لكل كتابٍ في factory\books.json — قراءةٌ بصرية ← إدخالٌ للمخزن ← استخراجُ الباب.
# كلُّ خطوةٍ تتخطّى ما أُنجز (الاستئناف في ocr_gemini بالأوراق، وفي extract بالقطع)، فإعادةُ التشغيل آمنة.
# ونفادُ الحصة ليس فشلاً: يُكتب ما قُرئ، ويُستأنف في الغد.
#
# ⛔ الترتيبُ مقصود: الكتابُ الأوّل يُستكمل قبل أن يُبدأ الثاني — فباب مذهبٍ تامٌّ خيرٌ من بابَين مبتورَين.
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$factory = Join-Path $root 'factory'
$log = Join-Path $factory 'store\raw\books.log'
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
function Note($m) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $m" | Tee-Object -Append -FilePath $log }

Set-Location $factory
$books = (Get-Content -Raw 'books.json' | ConvertFrom-Json).books
foreach ($b in $books) {
    if ($b.done) { continue }   # أُدخل المخزنَ فلا يُعاد قراءته
    $ocr = "store\raw\$($b.store)_ocr.jsonl"
    $a = $b.leaves[0]; $z = $b.leaves[1]
    Note "بدء $($b.store): الأوراق $a–$z من $($b.archive)"
    if ($b.layout -eq 'top-bottom') { $env:OCR_LAYOUT = 'top-bottom' } else { Remove-Item Env:OCR_LAYOUT -ErrorAction SilentlyContinue }
    python -m fiqhlab_factory.ocr_gemini $b.archive $a $z $ocr *>> $log
    $done = 0
    if (Test-Path $ocr) { $done = @(Get-Content $ocr).Count }
    Note "$($b.store): قُرئ $done من $($z - $a + 1) ورقة"
    if ($done -lt ($z - $a + 1)) {
        Note "$($b.store): لم يكتمل (حصة) — يُستأنف غداً، ولا يُدخل المخزن ناقصاً"
        break
    }
    python -m fiqhlab_factory.ingest $b.store $ocr *>> $log
    python -m fiqhlab_factory.extract faraid $b.source_id 'كتاب الفرائض' *>> $log
    Note "$($b.store): أُدخل المخزن واستُخرج بابه"
}
Note '==== انتهى خط الكتب'
