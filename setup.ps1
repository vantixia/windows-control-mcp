# Rebuilds the venv and registers windows-control with Claude Code on a new machine.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File .\setup.ps1
param([switch]$NoRegister)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$venvPy = Join-Path $root '.venv\Scripts\python.exe'

# Prefer the py launcher at 3.14 (the version this was built on), else fall back to python.
$pyCmd = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    py -3.14 --version 2>$null
    if ($LASTEXITCODE -eq 0) { $pyCmd = @('py', '-3.14') }
}
if (-not $pyCmd) {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python not found. Install Python 3.14 first.' }
    Write-Warning 'Python 3.14 not found; using default python. If pip fails on pinned wheels, edit requirements.txt.'
    $pyCmd = @('python')
}

# A copied venv hard-codes the old machine's paths, so always rebuild.
if (Test-Path (Join-Path $root '.venv')) { Remove-Item -Recurse -Force (Join-Path $root '.venv') }
& $pyCmd[0] $pyCmd[1..($pyCmd.Length)] -m venv (Join-Path $root '.venv')

& $venvPy -m pip install --upgrade pip
& $venvPy -m pip install -r (Join-Path $root 'requirements.txt')

Write-Host 'Running tests...'
& $venvPy -m pytest -q $root

$serverPy = Join-Path $root 'server.py'
if ($NoRegister) {
    Write-Host 'Skipping Claude Code registration. Use these in your agent MCP config (stdio):'
    Write-Host "  command: $venvPy"
    Write-Host "  args:    $serverPy"
    exit 0
}

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Warning 'claude CLI not found. Register manually:'
    Write-Host "claude mcp add windows-control --scope user -- `"$venvPy`" `"$(Join-Path $root 'server.py')`""
    exit 0
}

claude mcp remove windows-control --scope user 2>$null
claude mcp add windows-control --scope user -- $venvPy (Join-Path $root 'server.py')
Write-Host 'Done. Restart Claude Code, run /mcp, then test the kill switch (Ctrl+Alt+K).'
