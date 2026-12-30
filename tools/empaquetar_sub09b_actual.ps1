$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$source = Join-Path $root 'src/micropython/SUB09B_DESARROLLO'
$manifest = Join-Path $root 'tools/sub09b_actual_119.sha256'
$destination = Join-Path $root '06_Salidas/PC4/SUB/REV_09B_ACTUAL_119'
$zipPath = Join-Path $destination 'SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip'
$hashPath = $zipPath + '.sha256'
if ((Test-Path -LiteralPath $zipPath) -or (Test-Path -LiteralPath $hashPath)) {
    throw 'El entregable actual ya existe; no se reemplaza.'
}
$rows = @(Get-Content -LiteralPath $manifest -Encoding ascii | ForEach-Object {
    $parts = $_ -split '\s+', 2
    [pscustomobject]@{ Hash = $parts[0]; Name = $parts[1].Trim() }
})
$names = @(Get-ChildItem -LiteralPath $source -File -Filter '*.py' | ForEach-Object Name)
if ($rows.Count -ne 119 -or $names.Count -ne 119 -or
    @(Compare-Object $names $rows.Name).Count -ne 0) { throw 'Se esperaban exactamente 119 fuentes.' }
foreach ($row in $rows) {
    if ($row.Name -notmatch '^[A-Za-z0-9_]{1,8}\.py$') { throw "Nombre no apto para calculadora: $($row.Name)" }
    $path = Join-Path $source $row.Name
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.Hash) {
        throw "Fuente distinta del inventario: $($row.Name)"
    }
    if (@([IO.File]::ReadAllBytes($path) | Where-Object { $_ -gt 127 }).Count -gt 0) {
        throw "Caracter no ASCII: $($row.Name)"
    }
}
New-Item -ItemType Directory -Path $destination -Force | Out-Null
$stream = [IO.File]::Open($zipPath, [IO.FileMode]::CreateNew)
try {
    $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($row in $rows) {
            $entry = $archive.CreateEntry($row.Name, [IO.Compression.CompressionLevel]::NoCompression)
            $entry.LastWriteTime = [DateTimeOffset]::new(2026,12,29,0,0,0,[TimeSpan]::Zero)
            $entry.ExternalAttributes = ([Convert]::ToInt32('100644',8) -shl 16)
            $inputFile = [IO.File]::OpenRead((Join-Path $source $row.Name))
            try {
                $target = $entry.Open()
                try { $inputFile.CopyTo($target) } finally { $target.Dispose() }
            } finally { $inputFile.Dispose() }
        }
    } finally { $archive.Dispose() }
} finally { $stream.Dispose() }
$check = [IO.Compression.ZipFile]::OpenRead($zipPath)
try {
    if ($check.Entries.Count -ne 119) { throw 'Cantidad de entradas ZIP incorrecta.' }
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($row in $rows) {
            $entry = $check.GetEntry($row.Name)
            if ($null -eq $entry) { throw "Falta entrada: $($row.Name)" }
            $data = $entry.Open()
            try { $hash = [BitConverter]::ToString($hasher.ComputeHash($data)).Replace('-','').ToLowerInvariant() }
            finally { $data.Dispose() }
            if ($hash -ne $row.Hash) { throw "Contenido ZIP distinto: $($row.Name)" }
        }
    } finally { $hasher.Dispose() }
} finally { $check.Dispose() }
$zipHash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
"$zipHash  $(Split-Path $zipPath -Leaf)" | Set-Content -LiteralPath $hashPath -Encoding ascii
"Archivos instalables: 119"
"ZIP: $zipPath"
"SHA-256: $zipHash"
