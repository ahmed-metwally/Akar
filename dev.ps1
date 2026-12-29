# ============================================================================
#  مِلْك — مُشغِّلُ التطوير المحلّي
#
#  يبدأ الأربعةَ بالترتيب في نوافذَ مستقلّة:
#    قاعدةُ البيانات (docker) ← catalog_listings ← gateway ← عميلُ الويب
#
#  **ولمَ ملفٌّ واحد؟** كانت تُبدأ بيدٍ في كلِّ مرة، فيُنسى واحدٌ منها —
#  وأشيعُ ما يُنسى هو catalog_listings، فتعمل البوّابةُ وتُجيب «unreachable»
#  والواجهةُ تعرض انقطاعاً، فيبدو العطبُ في الواجهة وهو في خدمةٍ لم تُشغَّل.
#
#      .\dev.ps1                 # يبدأ الكلّ (خادمُ تطوير)
#      .\dev.ps1 -Clean          # يحذف web\.next أولاً ثم يبدأ
#      .\dev.ps1 -Prod           # بناءٌ إنتاجيٌّ ثم تشغيل — بلا HMR
#      .\dev.ps1 -Stop           # يُوقف الكلّ
#      .\dev.ps1 -Stop -Clean    # يُوقف ثم يحذف web\.next
#
#  **ولمَ الإيقافُ بالمنفذِ لا بالمسار؟** كان يبحث عن `node.exe` تحت مجلدِ
#  المشروع، وموضعُه `C:\Program Files\nodejs` — فلا يتحقّق الشرطُ أبداً،
#  ويُوقف docker وحدَه ثم يقول «تمّ». فيبقى خادمُ تطويرٍ قديمٌ حيّاً، وإن
#  جرى `npm install` بعده بُدِّلت `node_modules` من تحته: يحمل في ذاكرته
#  خريطةَ وحداتٍ قديمةً ويخدم مقاطعَ من جديدة، **فلا يكتمل ترطيبُ React**
#  ولا يعمل مكوّنُ عميلٍ واحد. والمنفذُ لا يكذب: مَن يستمع عليه يُقتل.
#
#  **ومتى `-Prod`؟** خادمُ التطوير يفتح مِقبسَ HMR (`ws://.../_next/hmr`).
#  وحيث يُحجَب ذلك المقبس — جدارُ حماية، أو مضادُّ فيروسات — لا يكتمل
#  الترطيبُ كذلك. والصفحةُ تظهر سليمةً لأن تصييرَ الخادم يعمل، **فيبدو
#  العطبُ في المكوّن وهو في المقبس**. والبناءُ الإنتاجيُّ بلا مقبسٍ أصلاً.
# ============================================================================
param([switch]$Stop, [switch]$Prod, [switch]$Clean)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# منافذُ خدماتِنا وحدَها. قاعدةُ البيانات ليست منها: يملكها docker ويُوقفها
# `docker compose stop`، وقتلُ مَن يستمع على 5433 يقتل عفريتَ docker نفسَه.
$ServicePorts = @{ 3000 = "الويب"; 8000 = "gateway"; 8101 = "catalog_listings"; 8102 = "verification"; 8103 = "identity" }

function Test-Port($port) {
  $c = New-Object System.Net.Sockets.TcpClient
  try { $c.Connect("127.0.0.1", $port); $c.Close(); return $true }
  catch { return $false }
  finally { $c.Dispose() }
}

function Stop-Port($port, $name) {
  $ids = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
           Select-Object -ExpandProperty OwningProcess -Unique)
  if (-not $ids) { Write-Host "  $port ($name): لا شيء" -ForegroundColor DarkGray; return }
  foreach ($id in $ids) {
    if ($id -and $id -ne 0) {
      Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
      Write-Host "  $port ($name): أوقفتُ pid $id" -ForegroundColor Yellow
    }
  }
}

function Remove-NextCache {
  $next = Join-Path $root "web\.next"
  if (-not (Test-Path $next)) { Write-Host "  web\.next: غيرُ موجود" -ForegroundColor DarkGray; return }
  try {
    Remove-Item -Recurse -Force $next
    Write-Host "  web\.next: حُذف" -ForegroundColor Green
  } catch {
    Write-Host "  web\.next: تعذّر حذفُه — خادمٌ ما زال يُمسكه. أوقفه أولاً." -ForegroundColor Red
    exit 1
  }
}

# ── إيقاف ───────────────────────────────────────────────────────────────────
if ($Stop) {
  Write-Host "`nإيقاف..." -ForegroundColor Yellow
  foreach ($p in @($ServicePorts.Keys | Sort-Object)) { Stop-Port $p $ServicePorts[$p] }
  docker compose -f "$root\docker-compose.yml" stop
  if ($Clean) { Write-Host "`nتنظيف..." -ForegroundColor Yellow; Start-Sleep -Seconds 2; Remove-NextCache }
  Write-Host "`nتمّ." -ForegroundColor Green
  exit 0
}

function Wait-Port($port, $name, $seconds = 60) {
  Write-Host "  أنتظر $name على $port ..." -NoNewline
  for ($i = 0; $i -lt $seconds; $i++) {
    if (Test-Port $port) { Write-Host " جاهز" -ForegroundColor Green; return $true }
    Start-Sleep -Seconds 1; Write-Host "." -NoNewline
  }
  Write-Host " لم يستجب" -ForegroundColor Red
  Write-Host "  السببُ في logs\ — انظر سجلَّ $name" -ForegroundColor Yellow
  return $false
}

# ── حارسٌ قبل البدء ─────────────────────────────────────────────────────────
#  بدءُ خادمٍ ثانٍ على منفذٍ مشغولٍ يفشل صامتاً في نافذةٍ أخرى، فتبقى تنظر
#  إلى خادمٍ قديمٍ وتظنّه الجديد. فالأولى أن نقف ونقول.
$busy = @($ServicePorts.Keys | Sort-Object | Where-Object { Test-Port $_ })
if ($busy.Count -gt 0) {
  Write-Host "`nمنافذُ مشغولةٌ سلفاً: $($busy -join ', ')" -ForegroundColor Red
  Write-Host "أوقف أولاً:   .\dev.ps1 -Stop" -ForegroundColor Red
  exit 1
}

# ── حارسٌ ثانٍ: بناءُ الويب أقدمُ من العقد ──────────────────────────────────
#  الخدماتُ تعمل بـ`StatReloader` فتلحق أيَّ تعديلٍ في لحظته، **وبناءُ الويب
#  جامد**. فحين بدّل إيداعٌ الحقلَ `approx_center` بـ`location` في العقد، مشت
#  الخدماتُ وبقي بناءُ الويب القديمُ مكانَه: أرجعت `toMapView` القيمةَ `null`
#  لكلِّ إعلان، **واختفى قسمُ الخريطة بالكامل** — ولا خطأٌ في الكونسول، لأن
#  الدالةَ مصمَّمةٌ تُرجع `null` لا تَرمي. فضاعت ساعةٌ في تتبُّعه.
#
#  **والقاعدةُ في `web\scripts\build-is-current.mjs` لا هنا**: يقرؤها هذا
#  المُشغِّلُ و`npm start` على لينكس معاً، فتصحيحُها موضعٌ واحد. وهذا المُشغِّلُ
#  يعرض وحدَه، لأنه وحدَه يعرف `-Prod` و`-Clean` فيقول العلاجَ الصحيح.
#
#  **وتحذيرٌ لا إيقاف**: `-Prod` يبني من جديدٍ قبل أن يُشغّل، وخادمُ التطوير
#  يُصرِّف عند الطلب. فالقِدَمُ ليس خطأً بذاته — المُهلِكُ أن يُخدَم ولا يُقال.
$freshness = $null
try {
  $freshness = (& node (Join-Path $root "web\scripts\build-is-current.mjs") 2>$null |
                Select-Object -Last 1)
} catch {
  # لا node في المسار: `run-web.ps1` يبحث عنه بنفسه ويقول إن لم يجده. ولا يصحّ
  # أن يُوقف حارسٌ تحذيريٌّ مُشغِّلاً كاملاً.
  $freshness = $null
}

if ($freshness -eq "stale") {
  if ($Prod -or $Clean) {
    Write-Host "`nالعقدُ أحدثُ من web\.next — وهذا التشغيلُ يُعيد البناء." -ForegroundColor DarkYellow
  } else {
    Write-Host "`ncontracts\openapi.yaml أحدثُ من بناء web\.next." -ForegroundColor Red
    Write-Host "البناءُ الجامدُ قد يقرأ أسماءَ حقولٍ لم تعُد تُرسَل، فيختفي قسمٌ" -ForegroundColor Red
    Write-Host "من الصفحة بلا خطأٍ في الكونسول. أعِد التوليدَ والبناء:" -ForegroundColor Red
    Write-Host "    cd web; npm run generate:client; cd .." -ForegroundColor Yellow
    Write-Host "    .\dev.ps1 -Stop; .\dev.ps1 -Clean" -ForegroundColor Yellow
    Write-Host "(أو .\dev.ps1 -Prod: يبني من جديدٍ قبل أن يُشغّل)" -ForegroundColor DarkGray
  }
} elseif ($null -eq $freshness) {
  Write-Host "`n  (لم أحكم على طزاجة البناء: تعذّر تشغيلُ node)" -ForegroundColor DarkGray
}

if ($Clean) { Write-Host "`n[0] تنظيف" -ForegroundColor Cyan; Remove-NextCache }

# ── سجلّات ──────────────────────────────────────────────────────────────────
#  **ولمَ ملفّات؟** كلُّ خدمةٍ تُفتح في نافذةٍ مستقلّة، وحين تسقط واحدةٌ يبقى
#  خطؤها حبيسَ نافذتِها: المُشغِّلُ يرى منفذاً لم يُفتح ولا يرى السبب، فيقول
#  «لم يستجب» وكأنّ العلّةَ في الانتظار. والسجلُّ يُخرج السببَ إلى ملفٍّ يُقرأ.
#
#  **والتحويلُ `*>` لا `Tee-Object`**: الأنبوبُ داخل نافذةٍ مُستحدَثةٍ عبر
#  `Start-Process` لم يُنشئ ملفاً واحداً — جُرّب فأخفق. والتحويلُ المباشر
#  يكتب بلا وسيط. وثمنُه أن نافذةَ البناء تصمت، فنُنبّه فيها قبل أن تصمت.
#  ويُسجَّل البناءُ وحدَه: هو ما يسقط ويُخفي سببَه، والخدماتُ تُظهر خطأها.
$logs = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null

# ── 1) قاعدةُ البيانات ──────────────────────────────────────────────────────
Write-Host "`n[1/5] قاعدةُ البيانات (docker)" -ForegroundColor Cyan
docker compose -f "$root\docker-compose.yml" up -d db
if (-not (Wait-Port 5433 "Postgres")) { exit 1 }

# ── 2) catalog_listings ─────────────────────────────────────────────────────
#  **البوّابةُ تحتاجه**: بغيره تُجيب `{"detail":"unreachable"}` على كلِّ مسار.
Write-Host "`n[2/5] catalog_listings :8101" -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
  "-NoExit","-ExecutionPolicy","Bypass","-Command",
  "`$env:CATALOG_LISTINGS_BASE_URL='http://127.0.0.1:8101'; " +
  "& '$root\services\run-service.ps1' -Service catalog_listings -Port 8101"
)
if (-not (Wait-Port 8101 "catalog_listings")) { exit 1 }

# ── 3) verification ─────────────────────────────────────────────────────────
#  **تلزم البذرةَ ومسارَ الإثبات**: `db/seed_demo.py` يُرسل الدليلَ إليها
#  ويقرأ طابورَ المراجعة منها، والبوّابةُ تُحيل إليها مسارَ التحقّق.
Write-Host "`n[3/5] verification :8102" -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
  "-NoExit","-ExecutionPolicy","Bypass","-Command",
  "& '$root\services\run-service.ps1' -Service verification -Port 8102"
)
if (-not (Wait-Port 8102 "verification")) { exit 1 }

# ── 4) gateway ──────────────────────────────────────────────────────────────
#  المنفذُ 8000 لأن `web/.env.local` يشير إليه.
Write-Host "`n[4/5] gateway :8000" -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
  "-NoExit","-ExecutionPolicy","Bypass","-Command",
  "`$env:CATALOG_LISTINGS_BASE_URL='http://127.0.0.1:8101'; " +
  "`$env:VERIFICATION_BASE_URL='http://127.0.0.1:8102'; " +
  "`$env:IDENTITY_BASE_URL='http://127.0.0.1:8103'; " +
  "& '$root\services\run-service.ps1' -Service gateway -Port 8000"
)
if (-not (Wait-Port 8000 "gateway")) { exit 1 }

# ── 5) عميلُ الويب ──────────────────────────────────────────────────────────
if ($Prod) {
  Write-Host "`n[5/5] الويب :3000 — بناءٌ إنتاجيٌّ (بلا HMR)" -ForegroundColor Cyan
  $webArgs = @("-ExecutionPolicy", "Bypass", "-File", "$root\run-web.ps1", "-Prod")
} else {
  Write-Host "`n[5/5] الويب :3000 — خادمُ تطوير" -ForegroundColor Cyan
  $webArgs = @("-ExecutionPolicy", "Bypass", "-File", "$root\run-web.ps1")
}
# **ولمَ تحويلُ المجاري من خارج الابن؟** ثلاثُ محاولاتٍ لتسجيلِ المخرج من
# داخله أخفقت كلُّها صامتةً — أنبوبٌ، ثم تحويلٌ، ثم ملفٌّ يكتب أولَ سطرٍ فيه
# قبل كلِّ شيء. فإن كان الابنُ يموت قبل أن ينفّذ سطراً واحداً، فلا سبيلَ إلا
# أن يكتب النظامُ مجراه بدلاً عنه. و`Start-Process` يفعلها بلا وساطةِ صدفة.
Start-Process powershell -ArgumentList $webArgs `
  -RedirectStandardOutput (Join-Path $logs "web-out.log") `
  -RedirectStandardError  (Join-Path $logs "web-err.log")
if (Wait-Port 3000 "Next" 240) {
  Write-Host "`n  الرئيسية        http://127.0.0.1:3000/" -ForegroundColor Green
  Write-Host "  خريطةُ النتائج   http://127.0.0.1:3000/listings?view=map" -ForegroundColor Green
}

Write-Host "`nإن ظهرت صفحةٌ سليمةٌ ولم يعمل فيها شيءٌ تفاعليّ (الخريطة، مفتاحُ" -ForegroundColor Yellow
Write-Host "الوضع، طيُّ القائمة): افتح أدواتِ المطوّر وانظر هل يفشل" -ForegroundColor Yellow
Write-Host "ws://127.0.0.1:3000/_next/hmr — إن فشل فالعلّةُ في المقبس لا في" -ForegroundColor Yellow
Write-Host "الصفحة، وشغّل:  .\dev.ps1 -Stop ثم .\dev.ps1 -Prod" -ForegroundColor Yellow
