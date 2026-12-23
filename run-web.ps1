# ============================================================================
#  مِلْك — تشغيلُ عميل الويب في نافذةٍ مستقلّة، مع سجلٍّ يُقرأ.
#
#  **ولمَ ملفٌّ بدل سطرٍ في المُشغِّل؟** لأن سلسلةَ `-Command` الطويلةَ كانت
#  تسقط صامتةً: لا بناء، ولا سجلّ، ولا رسالة — فيرى المُشغِّلُ منفذاً لم
#  يُفتح ويقول «لم يستجب». والملفُّ يُستدعى بـ `-File`، ويكتب تشخيصَه أولاً
#  (السياسة، موضعُ npm، إصدارُ node) فلا يبقى سقوطٌ بلا أثر.
# ============================================================================
param([switch]$Prod)

# لا نوقف عند أول خطأ: الغايةُ أن نُسجّل ما حدث لا أن نُخفيه بالخروج.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$logs = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$log = Join-Path $logs "web.log"

function Note($text) { $text | Out-File -FilePath $log -Append -Encoding utf8 }

"=== $(Get-Date -Format s) ===" | Out-File -FilePath $log -Encoding utf8
Note "سياسةُ التنفيذ: $(Get-ExecutionPolicy)"
$npm = Get-Command npm -ErrorAction SilentlyContinue
Note "npm: $(if ($npm) { $npm.Source } else { 'غيرُ موجود في المسار' })"
try { Note "node: $(& node -v 2>&1)" } catch { Note "node: غيرُ موجود" }
Note "المجلد: $root\web"

Set-Location (Join-Path $root "web")

if (-not $Prod) {
  Write-Host "خادمُ تطوير. السجلُّ: logs\web.log" -ForegroundColor Cyan
  Note "--- npm run dev ---"
  & npm run dev
  return
}

Write-Host "أبني... المخرجُ كلُّه في logs\web.log" -ForegroundColor Cyan
Note "--- npm run build ---"
& npm run build *>> $log
$code = $LASTEXITCODE
Note "--- رمزُ خروج البناء: $code ---"

if ($code -ne 0) {
  Write-Host "فشل البناء (رمز $code). السببُ في logs\web.log" -ForegroundColor Red
  return
}

Write-Host "تمّ البناء. أُشغّل..." -ForegroundColor Green
Note "--- npm run start ---"
& npm run start
