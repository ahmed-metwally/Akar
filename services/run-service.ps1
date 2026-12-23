# ============================================================================
#  نظيرُ `run-service.sh` لوِندوز — يُشغّل خدمةً واحدةً في التطوير.
#
#      .\services\run-service.ps1 -Service catalog_listings -Port 8101
#
#  **ولمَ ملفٌّ ثانٍ ولدينا السكربت الصدفيّ؟** لأن `bash` على وِندوز بيئةٌ
#  أخرى: البيئةُ الافتراضيةُ تُفعَّل في PowerShell فتضع `venv\Scripts` في
#  مسارِ تلك الصدفة وحدَها، و`bash` لا يجدها — فيسقط بـ `python: not found`
#  قبل أن يبلغ Django بحرف. فالخطأُ يبدو في الخدمة وهو في المُفسِّر.
#  ويبقى `run-service.sh` لِلينكس والتكامل المستمرّ بلا مساس.
# ============================================================================
param(
  [Parameter(Mandatory = $true)][string]$Service,
  [int]$Port = 8001,
  # يُجري `manage.py check` ثم يخرج، بدل أن يُشغّل الخادم. يُستعمل للتحقّق
  # من أن البيئةَ سليمةٌ — وأهمُّها تحميلُ مكتبات GIS لخدمةٍ ذاتِ هندسة.
  [switch]$Check
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

# -- 1) البيئة --------------------------------------------------------------
#  **المضبوطُ سلفاً يغلب `.env`** - وهي دلالةُ dotenv المعتادة. والسببُ هنا
#  عمليّ: المُشغِّل يضبط عناوينَ الخدمات قبل أن يستدعيَنا، فلو غلب الملفُّ
#  لأعاد البوّابةَ إلى عنوانٍ آخر بلا أثرٍ يُرى.
$envFile = Join-Path $root ".env"
if (-not (Test-Path $envFile)) {
  Write-Host "لا ملفَّ .env في جذر المستودع" -ForegroundColor Red; exit 1
}
foreach ($line in Get-Content $envFile) {
  $t = $line.Trim()
  if ($t -eq "" -or $t.StartsWith("#")) { continue }
  $i = $t.IndexOf("=")
  if ($i -lt 1) { continue }
  $k = $t.Substring(0, $i).Trim()
  $v = $t.Substring($i + 1).Trim()
  $quoted = ($v.StartsWith('"') -and $v.EndsWith('"')) -or ($v.StartsWith("'") -and $v.EndsWith("'"))
  if ($v.Length -ge 2 -and $quoted) { $v = $v.Substring(1, $v.Length - 2) }
  if (-not (Test-Path "Env:$k")) { Set-Item -Path "Env:$k" -Value $v }
}

# -- 2) المُفسِّر -------------------------------------------------------------
#  بالترتيب: البيئةُ المفعَّلةُ الآن، ثم `venv` في الجذر، ثم المسار. ونفشل
#  بنصٍّ مفهومٍ لا بـ `python: not found` من صدفةٍ لا تعرف أين تبحث.
$python = $null
if ($env:VIRTUAL_ENV -and (Test-Path "$env:VIRTUAL_ENV\Scripts\python.exe")) {
  $python = "$env:VIRTUAL_ENV\Scripts\python.exe"
} elseif (Test-Path "$root\venv\Scripts\python.exe") {
  $python = "$root\venv\Scripts\python.exe"
} else {
  $cmd = Get-Command python -ErrorAction SilentlyContinue
  if ($cmd) { $python = $cmd.Source }
}
if (-not $python) {
  Write-Host "لم أجد مُفسِّرَ بايثون." -ForegroundColor Red
  Write-Host "أنشئ البيئةَ ثم ثبّت الاعتماديات:" -ForegroundColor Yellow
  Write-Host "  python -m venv venv" -ForegroundColor Yellow
  Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor Yellow
  Write-Host "  pip install -r services\requirements.txt" -ForegroundColor Yellow
  exit 1
}

# -- 2.5) مكتبات GIS على وِندوز ----------------------------------------------
#  Django يحتاج GDAL و GEOS أصليّتين لخدمةٍ ذاتِ هندسة، ولا تأتيان مع pip:
#  حزمةُ `gdal` على PyPI توزيعٌ مصدريٌّ بلا عجلاتٍ لوِندوز. فمصدرُهما OSGeo4W.
#  ونجدهما هنا بدل أن يضبط كلُّ مطوّرٍ متغيّراتِ نظامٍ بيده وينساها.
#
#  **ونُلحِق بالمسار ولا نتصدّره**: مجلدُ OSGeo4W يحمل نسخَه من libpq وsqlite
#  وغيرِها، وتصديرُه يجعلها تغلب نسخَنا في كل تحميلِ مكتبةٍ لا في GDAL وحدَه.
if (-not $env:GDAL_LIBRARY_PATH) {
  $osgeo = @($env:OSGEO4W_ROOT, "C:\OSGeo4W", "C:\OSGeo4W64") |
           Where-Object { $_ -and (Test-Path "$_\bin") } |
           Select-Object -First 1
  if ($osgeo) {
    $bin = "$osgeo\bin"
    if ($env:PATH -notlike "*$bin*") { $env:PATH = "$env:PATH;$bin" }
    $gdal = Get-ChildItem "$bin\gdal*.dll" -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match '^gdal[0-9]+\.dll$' } |
            Sort-Object { [int]($_.BaseName -replace '^gdal', '') } -Descending |
            Select-Object -First 1
    if ($gdal) { $env:GDAL_LIBRARY_PATH = $gdal.FullName }
    if (Test-Path "$bin\geos_c.dll")      { $env:GEOS_LIBRARY_PATH = "$bin\geos_c.dll" }
    if (Test-Path "$osgeo\share\gdal")    { $env:GDAL_DATA = "$osgeo\share\gdal" }
    if (Test-Path "$osgeo\share\proj")    { $env:PROJ_LIB  = "$osgeo\share\proj" }
    if ($gdal) { Write-Host "  GDAL:    $($gdal.FullName)" -ForegroundColor DarkGray }
  }
}

# -- 3) التشغيل -------------------------------------------------------------
$env:PYTHONPATH = "$root\services;$root\services\$Service"
Write-Host "  مُفسِّر: $python" -ForegroundColor DarkGray
if ($Check) {
  & $python "$root\services\$Service\manage.py" check
  exit $LASTEXITCODE
}
& $python "$root\services\$Service\manage.py" runserver "127.0.0.1:$Port"
