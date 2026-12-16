#!/bin/bash
# Decompile the protocol-layer functions from the already-analyzed Ghidra project.
cd /home/lrose/Dev/VKB
export JAVA_HOME=/home/lrose/opt/jdk-25.0.5.1+2
export PATH="$JAVA_HOME/bin:$PATH"
FUNCS="ShortCMD ShortCMD_X ResetBootloader LoadParamExecute btnReadParamClick btnWriteParamClick btnSaveParamClick HidCtlDeviceDataError Get_MixedPVButtons_Map btnUSART_TESTClick cbAutoConnectClick 0x9de0ec 0x9defc0 0x9de5c8 0x9ddcac 0x9de0b8 0x4e5514 0x40fa18 0x40fae8"
timeout 3000 /home/lrose/opt/ghidra_12.2_PUBLIC/support/analyzeHeadless ghidra_proj VKB -process VKBDevCfg-C.exe -noanalysis \
  -scriptPath tools/ghidra -postScript VkbAnnotate.java $FUNCS
echo "GHIDRA2_EXIT=$?"
