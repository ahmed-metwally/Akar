# ============================================================================
#  مِلْك — تشغيلُ عميل الويب في نافذةٍ مستقلّة، مع سجلٍّ يُقرأ.
#
#  **ولمَ البحثُ عن npm بدل ندائه؟** لأن `npm` المجرّد لا يُوثق به على
#  وِندوز: وُجد على هذا الجهاز ملفٌّ باسم `npm` في `C:\Windows\System32`
#  يحجب الحقيقيَّ، فكان `npm run build` ينادي شيئاً ليس npm فيخرج بلا رمزٍ
#  ولا رسالةٍ ولا بناء — ويبدو العطبُ في البناء وهو في اسمٍ حُجب.
#
#  و`npm.cmd` هو الغلافُ الفعليُّ الذي تثبّته Node، والملفُّ المجرّدُ بلا
#  امتدادٍ غلافُ لينكس لا يعمل هنا. فنطلب الامتدادَ صراحةً، ثم نقيس على
#  المواضع المعتادة إن لم يكن في المسار.
# ============================================================================
param([switch]$Prod)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$logs = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$log = Join-Path $logs "web.log"

function Note($text) { $text | Out-File -FilePath $log -Append -Encoding utf8 }

"=== $(Get-Date -Format s) ===" | Out-File -FilePath $log -Encoding utf8
Note "سياسةُ التنفيذ: $(Get-ExecutionPolicy)"

# ── العثورُ على npm الحقيقيّ ────────────────────────────────────────────────
$candidates = @()
$cmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
if ($cmd) { $candidates += $cmd.Source }
$candidates += @(
  (Join-Path $env:ProgramFiles      "nodejs\npm.cmd"),
  (Join-Path ${env:ProgramFiles(x86)} "nodejs\npm.cmd"),
  (Join-Path $env:APPDATA           "npm\npm.cmd"),
  (Join-Path $env:LOCALAPPDATA      "nvs\default\npm.cmd"),
  (Join-Path $env:APPDATA           "nvm\npm.cmd")
)
if ($env:NVM_SYMLINK) { $candidates += (Join-Path $env:NVM_SYMLINK "npm.cmd") }

$npm = $null
foreach ($c in $candidates) {
  if ($c -and (Test-Path $c)) { $npm = $c; break }
}

Note "npm المختار: $(if ($npm) { $npm } else { 'لم يُعثر عليه' })"
Note "npm المجرّد (للمقارنة): $((Get-Command npm -ErrorAction SilentlyContinue).Source)"

if (-not $npm) {
  Note "المرشّحون المفحوصون:"
  foreach ($c in $candidates) { Note "  - $c" }
  Note "PATH: $env:PATH"
  Write-Host "لم أجد npm.cmd. ثبّت Node.js أو أضفه إلى PATH." -ForegroundColor Red
  Write-Host "التفصيل في logs\web.log" -ForegroundColor Yellow
  return
}

# **ونُقدّم مجلدَ Node في المسار**: `npm.cmd` ينادي `node.exe` بجواره، فإن
# لم يكن المجلدُ في المسار سقط النداءُ الداخليُّ ولو وجدنا npm نفسَه.
$nodeDir = Split-Path -Parent $npm
if ($env:PATH -notlike "*$nodeDir*") { $env:PATH = "$nodeDir;$env:PATH" }
$nodeExe = Join-Path $nodeDir "node.exe"
Note "node: $(if (Test-Path $nodeExe) { & $nodeExe -v } else { 'لا node.exe بجوار npm' })"
Note "المجلد: $root\web"

# ── وجهةُ البوّابة ──────────────────────────────────────────────────────────
#
# **ولمَ هنا؟** لأن غيابَها لا يُسكِت الصفحةَ بل يرميها: `client.ts` يرفض
# العملَ بلا `GATEWAY_BASE_URL` قصداً (MELK-0029)، فتُفتح الصفحةُ وفيها
# «تعذّر»، وتسقط `/eg/<محافظة>` ٥٠٠. والمُشغِّلُ كان يضبط عناوينَ الخدماتِ
# لنوافذها ولا يضبط هذه لنافذةِ الويب — فالخدماتُ تعمل والبوّابةُ تُجيب
# والواجهةُ سليمةٌ، ولا شيءَ يصل. وهي **متغيّرُ خادمٍ لا متصفّح**: الصفحاتُ
# تُؤدَّى على الخادم ولا يُنادي المتصفّحُ البوّابةَ بنفسه.
if (-not $env:GATEWAY_BASE_URL) { $env:GATEWAY_BASE_URL = "http://127.0.0.1:8000" }
Note "GATEWAY_BASE_URL: $env:GATEWAY_BASE_URL"

Set-Location (Join-Path $root "web")

if (-not $Prod) {
  Write-Host "خادمُ تطوير. السجلُّ: logs\web.log" -ForegroundColor Cyan
  Note "--- npm run dev ---"
  & $npm run dev
  return
}

Write-Host "أبني... المخرجُ كلُّه في logs\web.log" -ForegroundColor Cyan
Note "--- npm run build ---"
& $npm run build *>> $log
$code = $LASTEXITCODE
Note "--- رمزُ خروج البناء: $code ---"

if ($code -ne 0) {
  Write-Host "فشل البناء (رمز $code). السببُ في logs\web.log" -ForegroundColor Red
  return
}

Write-Host "تمّ البناء. أُشغّل..." -ForegroundColor Green
Note "--- npm run start ---"
& $npm run start
