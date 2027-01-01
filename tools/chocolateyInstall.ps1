$packageName = 'tim'
$installerType = 'EXE' 
$url = 'https://qqdl.gtimg.cn/qqfile/qq/TIM/TIM3.5.1/TIM3.5.1.22172.exe'
$url64 = $url 
$silentArgs = '-s' 
$validExitCodes = @(0) 
$checksumType = 'sha256';
$checksum = 'EC92E21B4B7BDB78979409D21DF9AAFE4CEBF976B27961CC456B6DFD31908567';

# The installer waits without a message while TIM is running
$programFiles = (${env:ProgramFiles(x86)}, ${env:ProgramFiles} -ne $null)[0]
if (Get-Process TIM -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$programFiles\Tencent\TIM\*" }) {
	throw 'TIM is running. Close it, then install again.'
}

Install-ChocolateyPackage $packageName $installerType $silentArgs $url $url64  -validExitCodes $validExitCodes -Checksum64 $checksum -ChecksumType64 $checksumType -ChecksumType "$checksumType" -Checksum $checksum
