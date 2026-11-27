param(
    [string]$Repository = "https://github.com/Orla-see/knowledge-vllm-ascend.git",
    [string]$Ref = "main"
)

$ErrorActionPreference = "Stop"
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("llm-inference-knowledge-" + [guid]::NewGuid().ToString("N"))
$skillHome = if ($env:CODEX_HOME) { Join-Path $env:CODEX_HOME "skills" } else { Join-Path $env:USERPROFILE ".codex\skills" }
$target = Join-Path $skillHome "llm-inference-knowledge"

try {
    git clone --depth 1 --branch $Ref $Repository $tempRoot
    $source = Join-Path $tempRoot "skills\llm-inference-knowledge"
    if (-not (Test-Path (Join-Path $source "SKILL.md"))) {
        throw "Skill package was not found at $source"
    }
    New-Item -ItemType Directory -Force -Path $skillHome | Out-Null
    if (Test-Path $target) {
        Remove-Item -Recurse -Force $target
    }
    Copy-Item -Recurse -Force $source $target
    Write-Output "Installed llm-inference-knowledge to $target"
}
finally {
    if (Test-Path $tempRoot) {
        Remove-Item -Recurse -Force $tempRoot
    }
}

