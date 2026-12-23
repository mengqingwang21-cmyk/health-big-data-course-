param(
    [string]$Python = "$PSScriptRoot/.venv/Scripts/python.exe",
    [switch]$UseSavedResults
)

$ErrorActionPreference = 'Stop'

$AssignmentSteps = @('make_figures.py', 'build_report.py')
if (-not $UseSavedResults) {
    $AssignmentSteps = @('run_experiments.py') + $AssignmentSteps
}
foreach ($AssignmentStep in $AssignmentSteps) {
    & $Python -X utf8 (Join-Path "$PSScriptRoot/scripts" $AssignmentStep)
    if ($LASTEXITCODE -ne 0) {
        throw "Failed step: $AssignmentStep (exit code $LASTEXITCODE)"
    }
}
