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
#      .\dev.ps1            # يبدأ الكلّ
#      .\dev.ps1 -Stop      # يُوقف الكلّ
# ============================================================================
param([switch]$Stop)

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
Write-Host "`n[4/4] الويب :3000" -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
  "-NoExit","-Command","cd '$root\web'; npm run dev"
)
if (Wait-Port 3000 "Next") {
  Write-Host "`n  الرئيسية        http://127.0.0.1:3000/" -ForegroundColor Green
  Write-Host "  خريطةُ النتائج   http://127.0.0.1:3000/listings?view=map" -ForegroundColor Green
}

Write-Host "`nملاحظة: خريطةُ مصر على الرئيسية لا تظهر قبل تحميل المضلّعات:" -ForegroundColor Yellow
Write-Host "  bash db/reference/load_boundaries.py <gdb>   (انظر ADR melk-0040)" -ForegroundColor Yellow
