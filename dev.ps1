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
#      .\dev.ps1            # يبدأ الكلّ (خادمُ تطوير)
#      .\dev.ps1 -Prod      # بناءٌ إنتاجيٌّ ثم تشغيل — بلا HMR
#      .\dev.ps1 -Stop      # يُوقف الكلّ
#
#  **ومتى `-Prod`؟** خادمُ التطوير يفتح مِقبسَ HMR (`ws://.../_next/hmr`).
#  وحيث يُحجَب ذلك المقبس — جدارُ حماية، أو مضادُّ فيروسات، أو لوحُ متصفّحٍ
#  مُقيَّد — **لا يكتمل ترطيبُ React**، فلا يعمل أيُّ مكوّنِ عميل: الخريطةُ
#  ولا مفتاحُ الوضع ولا غيرُهما. والصفحةُ تظهر سليمةً لأن تصييرَ الخادم يعمل،
#  **فيبدو العطبُ في المكوّن وهو في المقبس**. والبناءُ الإنتاجيُّ بلا مقبس.
# ============================================================================
param([switch]$Stop, [switch]$Prod)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Stop) {
  Write-Host "إيقاف..." -ForegroundColor Yellow
  Get-Process python, node -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and $_.Path.StartsWith($root) } |
    Stop-Process -Force -ErrorAction SilentlyContinue
  docker compose -f "$root\docker-compose.yml" stop
  Write-Host "تمّ." -ForegroundColor Green
  exit 0
}

function Wait-Port($port, $name, $seconds = 60) {
  Write-Host "  أنتظر $name على $port ..." -NoNewline
  for ($i = 0; $i -lt $seconds; $i++) {
    if ((Test-NetConnection -ComputerName 127.0.0.1 -Port $port -WarningAction SilentlyContinue).TcpTestSucceeded) {
      Write-Host " جاهز" -ForegroundColor Green; return $true
    }
    Start-Sleep -Seconds 1; Write-Host "." -NoNewline
  }
  Write-Host " لم يستجب" -ForegroundColor Red; return $false
}

# ── 1) قاعدةُ البيانات ──────────────────────────────────────────────────────
Write-Host "`n[1/4] قاعدةُ البيانات (docker)" -ForegroundColor Cyan
docker compose -f "$root\docker-compose.yml" up -d db
if (-not (Wait-Port 5433 "Postgres")) { exit 1 }

# ── 2) catalog_listings ─────────────────────────────────────────────────────
#  **البوّابةُ تحتاجه**: بغيره تُجيب `{"detail":"unreachable"}` على كلِّ مسار.
Write-Host "`n[2/4] catalog_listings :8101" -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
  "-NoExit","-Command",
  "cd '$root'; `$env:CATALOG_LISTINGS_BASE_URL='http://127.0.0.1:8101'; " +
  "bash services/run-service.sh catalog_listings 8101"
)
if (-not (Wait-Port 8101 "catalog_listings")) { exit 1 }

# ── 3) gateway ──────────────────────────────────────────────────────────────
#  المنفذُ 8000 لأن `web/.env.local` يشير إليه.
Write-Host "`n[3/4] gateway :8000" -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
  "-NoExit","-Command",
  "cd '$root'; `$env:CATALOG_LISTINGS_BASE_URL='http://127.0.0.1:8101'; " +
  "`$env:VERIFICATION_BASE_URL='http://127.0.0.1:8102'; " +
  "`$env:IDENTITY_BASE_URL='http://127.0.0.1:8103'; " +
  "bash services/run-service.sh gateway 8000"
)
if (-not (Wait-Port 8000 "gateway")) { exit 1 }

# ── 4) عميلُ الويب ──────────────────────────────────────────────────────────
if ($Prod) {
  Write-Host "`n[4/4] الويب :3000 — بناءٌ إنتاجيٌّ (بلا HMR)" -ForegroundColor Cyan
  Start-Process powershell -ArgumentList @(
    "-NoExit","-Command","cd '$root\web'; npm run build; npm run start"
  )
} else {
  Write-Host "`n[4/4] الويب :3000 — خادمُ تطوير" -ForegroundColor Cyan
  Start-Process powershell -ArgumentList @(
    "-NoExit","-Command","cd '$root\web'; npm run dev"
  )
}
if (Wait-Port 3000 "Next" 240) {
  Write-Host "`n  الرئيسية        http://127.0.0.1:3000/" -ForegroundColor Green
  Write-Host "  خريطةُ النتائج   http://127.0.0.1:3000/listings?view=map" -ForegroundColor Green
}

Write-Host "`nإن ظهرت صفحةٌ سليمةٌ ولم يعمل فيها شيءٌ تفاعليّ (الخريطة، مفتاحُ" -ForegroundColor Yellow
Write-Host "الوضع): افتح أدواتِ المطوّر وانظر هل يفشل ws://127.0.0.1:3000/_next/hmr." -ForegroundColor Yellow
Write-Host "إن فشل فالعلّةُ في المقبس لا في الصفحة — شغّل: .\dev.ps1 -Prod" -ForegroundColor Yellow
