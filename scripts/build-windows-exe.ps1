<#
  build-windows-exe.ps1 — 使用 Python 3.12 + PyInstaller 一键编译单文件 UTF-8 EXE（hidemyemail-toolkit.exe）

  用法（在仓库根目录执行）：
    powershell -ExecutionPolicy Bypass -File .\scripts\build-windows-exe.ps1
#>
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$entry = Join-Path $repoRoot "src\hidemyemail_generator\__main__.py"
$icon = Join-Path $repoRoot "docs\icon.ico"
$distDir = Join-Path $repoRoot "dist"
$workDir = Join-Path $repoRoot "build\pyinstaller"

$pyiArgs = @(
  "--noconfirm",
  "--clean",
  "--onefile",
  "--name", "hidemyemail-toolkit",
  "--distpath", $distDir,
  "--workpath", $workDir,
  "--specpath", $workDir,
  "--paths", (Join-Path $repoRoot "src"),
  "--collect-data", "certifi",
  "--hidden-import", "hidemyemail_generator.toolkit",
  "--hidden-import", "hidemyemail_generator.main",
  "--hidden-import", "hidemyemail_generator.inbox",
  "--hidden-import", "hidemyemail_generator.hidemyemail",
  "--python-option", "X utf8",
  "--icon", $icon,
  $entry
)

Write-Host "== 开始编译 hidemyemail-toolkit.exe (UTF-8 Mode) =="
$localPyi = Join-Path $repoRoot ".venv\Scripts\pyinstaller.exe"
if (Test-Path $localPyi) {
  & $localPyi @pyiArgs
}
else {
  Push-Location $repoRoot
  try {
    & uv run --frozen --python 3.12 --with pyinstaller pyinstaller @pyiArgs
  }
  finally {
    Pop-Location
  }
}

if ($LASTEXITCODE -ne 0) {
  throw "PyInstaller 编译失败（exit=$LASTEXITCODE）"
}

$exe = Join-Path $distDir "hidemyemail-toolkit.exe"
$hash = (Get-FileHash $exe -Algorithm SHA256).Hash
$sizeMB = [Math]::Round((Get-Item $exe).Length / 1MB, 2)
Write-Host ""
Write-Host "[OK] 编译完成: $exe"
Write-Host "     体积  : $sizeMB MB"
Write-Host "     SHA256: $hash"
