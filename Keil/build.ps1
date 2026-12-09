$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$tool = 'D:\Keil5\ARM\ARMCC\bin'
$flags = @('--cpu','Cortex-M4.fp','--c99','--apcs=interwork','--library_type=microlib','-g','-O0','--split_sections','-DSTM32F407xx','-ICore','-IDrivers/Include')
foreach ($source in @('Core/main.c','Core/link.c','Drivers/Source/system_stm32f4xx.c')) {
    $object = 'Objects/' + [IO.Path]::GetFileNameWithoutExtension($source) + '.o'
    & "$tool/armcc.exe" @flags -c $source -o $object
    if ($LASTEXITCODE -ne 0) { throw "Compile failed: $source" }
}
& "$tool/armasm.exe" --cpu Cortex-M4.fp --pd '__MICROLIB SETA 1' -g Drivers/Source/startup_stm32f407xx.s -o Objects/startup_stm32f407xx.o
if ($LASTEXITCODE -ne 0) { throw 'Assembly failed' }
& "$tool/armlink.exe" --cpu Cortex-M4.fp --library_type=microlib --scatter link.sct --entry Reset_Handler --map --list Listings/STM32F407_Link.map -o Objects/STM32F407_Link.axf Objects/main.o Objects/link.o Objects/system_stm32f4xx.o Objects/startup_stm32f407xx.o
if ($LASTEXITCODE -ne 0) { throw 'Link failed' }
& "$tool/fromelf.exe" --i32combined --output Objects/STM32F407_Link.hex Objects/STM32F407_Link.axf
if ($LASTEXITCODE -ne 0) { throw 'HEX export failed' }

