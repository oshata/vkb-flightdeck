#!/bin/bash
# Decompile the protocol-layer functions from the already-analyzed Ghidra project.
cd /home/lrose/Dev/VKB
export JAVA_HOME=/home/lrose/opt/jdk-25.0.5.1+2
export PATH="$JAVA_HOME/bin:$PATH"
FUNCS="HidCtlDeviceData FUN_009de7e0 0x9de640 0x9de724 0x4e4de8 0x4e4e30 0x4e958c 0x4e9468 0x4e9a58 0x41015c 0x411e40 0x412814 0x412a20 0x428274 0x425890 0x4282f8 0x42a464 0x42a684 0x428060 0x427a48 0x42bbec 0x42a968 0x4e94a8 0x9de83c 0x9de910 0x9df034 0x9df10c 0x9df454 0x9df50c 0x9df4a8"
timeout 3000 /home/lrose/opt/ghidra_12.2_PUBLIC/support/analyzeHeadless ghidra_proj VKB -process VKBDevCfg-C.exe -noanalysis \
  -scriptPath tools/ghidra -postScript VkbAnnotate.java $FUNCS
echo "GHIDRA2_EXIT=$?"
