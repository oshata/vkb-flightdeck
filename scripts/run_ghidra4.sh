#!/bin/bash
# Batch 4: HID read/write wrappers, memcpy/CRC helpers, PAR (de)serializers,
# and the callers that set the report-size / command globals.
cd /home/lrose/Dev/VKB || exit 1
export JAVA_HOME=/home/lrose/opt/jdk-25.0.5.1+2
export PATH="$JAVA_HOME/bin:$PATH"
FUNCS="0x9de7ac 0x9de7e0 0xbde264 0x4e955c 0x724868 0x725e7c 0x71f758 0x4e4d98 0x7331a8 0x4111bc 0x415600 0x40b04c 0x41996e"
timeout 3000 /home/lrose/opt/ghidra_12.2_PUBLIC/support/analyzeHeadless ghidra_proj VKB -process VKBDevCfg-C.exe -noanalysis \
  -scriptPath tools/ghidra -postScript VkbAnnotate.java $FUNCS > /tmp/ghidra4.log 2>&1
echo "GHIDRA4_EXIT=$?" >> /tmp/ghidra4.log
