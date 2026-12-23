# ============================================================================
#  مِلْك — تثبيتُ مكتبات GIS (GDAL و GEOS) على وِندوز
#
#      .\install-gdal.ps1
#
#  **ولمَ سكربتٌ ولا يكفي pip؟** حزمةُ `gdal` على PyPI توزيعٌ مصدريٌّ بلا
#  عجلاتٍ لوِندوز، وبناؤها هناك عسير. فمصدرُ المكتبتين OSGeo4W.
#
#  **ولمَ تلزمان أصلاً؟** وحدةُ `catalog_listings` وحدَها تُحمّل
#  `django.contrib.gis` من أجل حقل `approx_center`. وبغيابهما تسقط وحدَها عند
#  الإقلاع بـ `Could not find the GDAL library`، فيبدو العطبُ في الخدمة وهو
#  في النظام. التفصيل في `docs/adr/0006-local-development.md`.
#
#  ويُثبَّت في `C:\OSGeo4W` افتراضاً، وحزمةُ `gdal` وحدَها — لا QGIS ولا
#  GRASS — وتجرّ GEOS و PROJ تبعاً.
# ============================================================================
param(
  [string]$Root = "C:\OSGeo4W",
  # داخليّ: النسخةُ المرفوعةُ الصلاحيةِ تُثبّت ثم تخرج، والأصليةُ تتحقّق.
  [switch]$InstallOnly
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$setupUrl = "https://download.osgeo.org/osgeo4w/v2/osgeo4w-setup.exe"
$site     = "https://download.osgeo.org/osgeo4w/v2/x86_64/"

function Find-Gdal($root) {
  if (-not (Test-Path "$root\bin")) { return $null }
  Get-ChildItem "$root\bin\gdal*.dll" -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '^gdal[0-9]+\.dll$' } |
    Sort-Object { [int]($_.BaseName -replace '^gdal', '') } -Descending |
    Select-Object -First 1
}

# ── مثبَّتٌ سلفاً؟ ───────────────────────────────────────────────────────────
$found = Find-Gdal $Root
if ($found -and -not $InstallOnly) {
  Write-Host "`nGDAL موجودٌ سلفاً: $($found.FullName)" -ForegroundColor Green
} else {
  # ── رفعُ الصلاحية ────────────────────────────────────────────────────────
  #  التثبيتُ في جذر القرص يحتاج مديراً. ونرفع مرةً واحدةً بدل أن يفشل
  #  المُثبِّتُ صامتاً في وضعه الهادئ.
  $admin = ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()
  ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

  if (-not $admin) {
    Write-Host "`nالتثبيتُ يحتاج صلاحيةَ مدير. سيظهر لك طلبُ UAC — وافق عليه." -ForegroundColor Yellow
    $p = Start-Process powershell -Verb RunAs -Wait -PassThru -ArgumentList @(
      "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
      "`"$($MyInvocation.MyCommand.Path)`"", "-Root", "`"$Root`"", "-InstallOnly"
    )
    if ($p.ExitCode -ne 0) {
      Write-Host "فشل التثبيتُ المرفوعُ الصلاحية (رمز $($p.ExitCode))." -ForegroundColor Red
      exit 1
    }
  } else {
    # ── التنزيل ────────────────────────────────────────────────────────────
    $exe = Join-Path $env:TEMP "osgeo4w-setup.exe"
    Write-Host "`n[1/2] أُنزّل المُثبِّت ..." -ForegroundColor Cyan
    $ProgressPreference = "SilentlyContinue"   # شريطُ التقدّم يُبطئ التنزيل كثيراً
    Invoke-WebRequest -Uri $setupUrl -OutFile $exe
    Write-Host "      $exe" -ForegroundColor DarkGray

    # ── التثبيت الهادئ ─────────────────────────────────────────────────────
    #  -q هادئ · -k يُبقي الحزمَ المنزَّلة · -P الحزمةُ المطلوبة · -R الجذر
    Write-Host "`n[2/2] أُثبّت حزمةَ gdal في $Root ..." -ForegroundColor Cyan
    $proc = Start-Process $exe -Wait -PassThru -ArgumentList @(
      "-q", "-k", "-P", "gdal", "-s", $site, "-R", "`"$Root`""
    )
    if ($proc.ExitCode -ne 0) {
      Write-Host "المُثبِّتُ خرج برمز $($proc.ExitCode)." -ForegroundColor Red
      exit 1
    }
  }

  if ($InstallOnly) { exit 0 }

  $found = Find-Gdal $Root
  if (-not $found) {
    Write-Host "`nثُبِّت ولم أجد gdal***.dll في $Root\bin." -ForegroundColor Red
    Write-Host "أعد تشغيل المُثبِّت يدوياً واختر حزمة gdal:" -ForegroundColor Yellow
    Write-Host "  $setupUrl" -ForegroundColor Yellow
    exit 1
  }
  Write-Host "`nGDAL: $($found.FullName)" -ForegroundColor Green
}

if (Test-Path "$Root\bin\geos_c.dll") {
  Write-Host "GEOS: $Root\bin\geos_c.dll" -ForegroundColor Green
} else {
  Write-Host "تحذير: لم أجد geos_c.dll — أعد المُثبِّتَ واختر gdal كاملةً." -ForegroundColor Yellow
}

# ── التحقّقُ الفعليّ ─────────────────────────────────────────────────────────
#  لا يكفي وجودُ الملف: المهمُّ أن يُحمّله Django. و`run-service.ps1` هو نفسُه
#  مَن يضبط المسارات في التشغيل، فنتحقّق عبره لا بطريقٍ ثانٍ قد يختلف.
Write-Host "`nأتحقّق بتحميل Django فعلاً ..." -ForegroundColor Cyan
& "$here\services\run-service.ps1" -Service catalog_listings -Check
if ($LASTEXITCODE -eq 0) {
  Write-Host "`nتمّ. شغّل الآن:  .\dev.ps1" -ForegroundColor Green
} else {
  Write-Host "`nما زال الفحصُ يفشل — ألصِق الخطأَ أعلاه." -ForegroundColor Red
  exit 1
}
