param([string]$ArchivePath = "")

$ErrorActionPreference = "Stop"
$projectBin = Join-Path $PSScriptRoot "bin"
$manifestName = "spine_godot_extension.gdextension"
$manifest = Join-Path $projectBin $manifestName
if (Test-Path -LiteralPath $manifest -PathType Leaf) {
    Write-Output "Spine extension already present in this project."
    exit 0
}
$download = "https://spine-godot.s3.eu-central-1.amazonaws.com/4.2/4.6.1-stable/spine-godot-extension-4.2-4.6.1-stable.zip"
$stage = Join-Path ([IO.Path]::GetTempPath()) ("forest-scout-spine-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    if (-not $ArchivePath) {
        $ArchivePath = Join-Path $stage "spine-godot.zip"
        Invoke-WebRequest -Uri $download -OutFile $ArchivePath -UseBasicParsing
    }
    $unpacked = Join-Path $stage "unpacked"
    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $unpacked
    $matches = @(Get-ChildItem -LiteralPath $unpacked -Filter $manifestName -File -Recurse)
    if ($matches.Count -ne 1 -or $matches[0].Directory.Name -ne "bin") {
        throw "Could not locate the official Spine extension's bin directory in the archive."
    }
    if (Test-Path -LiteralPath $projectBin) {
        throw "This project already has a different bin directory. Extract the demo ZIP into a fresh folder."
    }
    Copy-Item -LiteralPath $matches[0].Directory.FullName -Destination $projectBin -Recurse
    Write-Output "Spine 4.2 is installed for this project. Open project.godot in Godot 4.6.2 and press F5."
}
finally {
    $expectedParent = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\','/')
    $actual = (Resolve-Path -LiteralPath $stage).ProviderPath
    if ((Split-Path -Parent $actual) -eq $expectedParent -and
            [IO.Path]::GetFileName($actual) -match '^forest-scout-spine-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $actual -Recurse -Force
    }
}
