$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$source = Join-Path $root 'src/micropython/SUB09B'
$manifest = Join-Path $root 'tools/sub09b_instalador.sha256'
$output = Join-Path $root 'dist/SUB_REV_09B_INSTALAR_CASIO_PS.zip'
if (Test-Path -LiteralPath $output) { throw 'El ZIP de comprobación ya existe; no se reemplaza.' }
$rows = @(Get-Content -LiteralPath $manifest -Encoding ascii | ForEach-Object {
    $parts = $_ -split '\s+', 2
    [pscustomobject]@{ Hash = $parts[0]; Name = $parts[1].Trim() }
})
if ($rows.Count -ne 114 -or -not ($rows.Name -contains 'FININI.py')) { throw 'Manifiesto incompleto.' }
$names = @(Get-ChildItem -LiteralPath $source -File -Filter '*.py' | ForEach-Object Name)
if ($names.Count -ne 114 -or @(Compare-Object $names $rows.Name).Count -ne 0) { throw 'Fuentes distintas del manifiesto.' }
foreach ($row in $rows) {
    if ($row.Name -notmatch '^[A-Za-z0-9_]{1,8}\.py$') { throw "Nombre incompatible: $($row.Name)" }
    $path = Join-Path $source $row.Name
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.Hash) {
        throw "Fuente distinta: $($row.Name)"
    }
}
$stream = [IO.File]::Open($output, [IO.FileMode]::CreateNew)
try {
    $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($row in $rows) {
            $entry = $archive.CreateEntry($row.Name, [IO.Compression.CompressionLevel]::NoCompression)
            $entry.LastWriteTime = [DateTimeOffset]::new(2026,12,20,0,0,0,[TimeSpan]::Zero)
            $entry.ExternalAttributes = ([Convert]::ToInt32('100644',8) -shl 16)
            $inputFile = [IO.File]::OpenRead((Join-Path $source $row.Name))
            try {
                $target = $entry.Open()
                try { $inputFile.CopyTo($target) } finally { $target.Dispose() }
            } finally { $inputFile.Dispose() }
        }
    } finally { $archive.Dispose() }
} finally { $stream.Dispose() }
$check = [IO.Compression.ZipFile]::OpenRead($output)
try {
    if ($check.Entries.Count -ne 114) { throw 'Cantidad de entradas ZIP incorrecta.' }
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($row in $rows) {
            $entry = $check.GetEntry($row.Name)
            if ($null -eq $entry) { throw "Falta entrada: $($row.Name)" }
            $data = $entry.Open()
            try { $hash = [BitConverter]::ToString($hasher.ComputeHash($data)).Replace('-','').ToLowerInvariant() }
            finally { $data.Dispose() }
            if ($hash -ne $row.Hash) { throw "ZIP distinto: $($row.Name)" }
        }
    } finally { $hasher.Dispose() }
} finally { $check.Dispose() }
$hashZip = (Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLowerInvariant()
$historical = Join-Path $root '06_Salidas/PC4/SUB/REV_09B/SUB_REV_09B_INSTALAR_CASIO.zip'
"Entradas verificadas: 114"
"ZIP generado: $output"
"SHA-256: $hashZip"
if (Test-Path -LiteralPath $historical) {
    "Igualdad binaria con ZIP histórico: $($hashZip -eq (Get-FileHash -LiteralPath $historical -Algorithm SHA256).Hash.ToLowerInvariant())"
}
