# Trim a video segment with Windows.Media.Transcoding (PowerShell 5.1 + WinRT).
# ASCII only: Chinese paths are passed as parameters.
param(
    [Parameter(Mandatory = $true)][string]$InPath,
    [Parameter(Mandatory = $true)][string]$OutPath,
    [double]$StartSec = 30,
    [double]$EndSec = 90
)

$ErrorActionPreference = "Stop"

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
} catch {
    Write-Output ("ERROR: cannot load System.Runtime.WindowsRuntime: " + $_.Exception.Message)
    exit 4
}

function Await($WinRtTask, $ResultType) {
    $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
            $_.Name -eq 'AsTask' -and
            $_.GetParameters().Count -eq 1 -and
            $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
        })[0]
    $netTask = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
    try {
        $netTask.Wait(-1) | Out-Null
    } catch {
        $e = $_.Exception
        while ($e) {
            Write-Output ("ASYNC-FAIL: " + $e.GetType().FullName + " :: " + $e.Message)
            $e = $e.InnerException
        }
        throw
    }
    $netTask.Result
}

try {
    $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
    $null = [Windows.Storage.StorageFolder, Windows.Storage, ContentType = WindowsRuntime]
    $null = [Windows.Media.Transcoding.MediaTranscoder, Windows.Media.Transcoding, ContentType = WindowsRuntime]
    $null = [Windows.Media.MediaProperties.MediaEncodingProfile, Windows.Media.MediaProperties, ContentType = WindowsRuntime]

    $inFull = (Resolve-Path -LiteralPath $InPath).Path
    $outFull = [System.IO.Path]::GetFullPath($OutPath)
    $outDir = [System.IO.Path]::GetDirectoryName($outFull)
    if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Path $outDir | Out-Null }
    if (Test-Path -LiteralPath $outFull) { Remove-Item -LiteralPath $outFull -Force }

    $srcFile = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($inFull)) ([Windows.Storage.StorageFile])
    $dstFolder = Await ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($outDir)) ([Windows.Storage.StorageFolder])
    $dstName = [System.IO.Path]::GetFileName($outFull)
    $dstFile = Await ($dstFolder.CreateFileAsync($dstName,
            [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])

    $profile = Await ([Windows.Media.MediaProperties.MediaEncodingProfile]::CreateFromFileAsync($srcFile)) ([Windows.Media.MediaProperties.MediaEncodingProfile])

    $transcoder = New-Object Windows.Media.Transcoding.MediaTranscoder
    $transcoder.TrimStart = [TimeSpan]::FromSeconds($StartSec)
    $transcoder.TrimEnd = [TimeSpan]::FromSeconds($EndSec)

    $prep = Await ($transcoder.PrepareFileTranscodeAsync($srcFile, $dstFile, $profile)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
    if (-not $prep.CanTranscode) {
        Write-Output ("cannot transcode: " + ($prep.FailureReason | Out-String))
        exit 2
    }
    $res = Await ($transcoder.TranscodeAsync($prep)) ([Windows.Media.Transcoding.TranscodeResult])
    Write-Output ("status: " + $res.Status)
    if ($res.Status -ne "Succeeded") { exit 3 }
    $len = (Get-Item -LiteralPath $outFull).Length
    Write-Output ("OK -> {0} ({1:N1} MB)" -f $outFull, ($len / 1MB))
}
catch {
    Write-Output ("ERROR: " + $_.Exception.Message)
    if ($_.Exception.InnerException) { Write-Output ("INNER: " + $_.Exception.InnerException.Message) }
    exit 1
}
