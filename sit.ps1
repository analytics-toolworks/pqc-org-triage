#Requires -Version 7.0

<#
============================================================
sit.ps1 (ALL-PY-SRC-REPOS)
============================================================
Updated: 2026-09-25

This is a PowerShell script for managing
the development environment of the project.

PowerShell (pwsh) is available for all major operating systems
and is a popular terminal for developers.

To get situated, run this script in your PowerShell terminal:

.\sit.ps1

#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Invoke-Step {
    param([scriptblock]$Cmd)
    & $Cmd
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED (exit $LASTEXITCODE): $Cmd" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

Invoke-Step { uv python install }
Invoke-Step { uv lock --upgrade }
Invoke-Step { uv sync }
Invoke-Step { uv audit }

# set up git hooks
Invoke-Step {uvx prek install --force}
Invoke-Step {uvx prek update}

# run git hooks
Invoke-Step {git add -A}
Invoke-Step {uvx prek run --all-files}

# repeat if changes were made
Invoke-Step {git add -A}
Invoke-Step {uvx prek run --all-files}

# run common chores
Invoke-Step { uv run ruff format . }
Invoke-Step { uv run ruff check . --fix }
Invoke-Step { uv run ty check }
Invoke-Step { uv run python -m pytest }
Invoke-Step { uv run python -m zensical build }

Write-Host "All commands executed successfully." -ForegroundColor Green
Write-Host "If you are happy with the changes, push them." -ForegroundColor Green
