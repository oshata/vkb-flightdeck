import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Parameter;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.ByteDataType;
import ghidra.program.model.symbol.SourceType;

import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

/**
 * Injects the RTTI-derived symbol map (method_map.json, recovered from the
 * binary's published-method table) as Ghidra function names, then decompiles
 * the functions named on the command line into <outDir>/<name>.c.
 */
public class VkbAnnotate extends GhidraScript {

    static final String MAP = "/home/lrose/Dev/VKB/method_map.json";
    static final String OUT = "/home/lrose/Dev/VKB/decompiled";

    @Override
    public void run() throws Exception {
        Files.createDirectories(Paths.get(OUT));

        Map<String, Long> map = new LinkedHashMap<>();
        Pattern p = Pattern.compile("\"([^\"]+)\"\\s*:\\s*\"(0x[0-9a-fA-F]+)\"");
        for (String line : Files.readAllLines(Paths.get(MAP))) {
            Matcher m = p.matcher(line);
            if (m.find()) {
                map.put(m.group(1), Long.parseLong(m.group(2).substring(2), 16));
            }
        }
        println("method_map entries: " + map.size());

        int created = 0, renamed = 0, failed = 0;
        for (Map.Entry<String, Long> e : map.entrySet()) {
            Address a = toAddr(e.getValue());
            Function f = getFunctionAt(a);
            try {
                if (f == null) {
                    f = createFunction(a, e.getKey());
                    if (f != null) created++;
                } else {
                    f.setName(e.getKey(), SourceType.USER_DEFINED);
                    renamed++;
                }
            } catch (Exception ex) {
                failed++;
            }
        }
        println("functions created=" + created + " renamed=" + renamed + " failed=" + failed);

        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        for (String name : getScriptArgs()) {
            Long va;
            if (name.startsWith("0x")) {
                // raw address request: decompile whatever function lives there
                va = Long.parseLong(name.substring(2), 16);
                name = "sub_" + name.substring(2);
            } else {
                va = map.get(name);
            }
            if (va == null) {
                println("SKIP (not in map): " + name);
                continue;
            }
            Function f = getFunctionAt(toAddr(va));
            if (f == null) {
                f = getFunctionContaining(toAddr(va));
                if (f != null) {
                    va = f.getEntryPoint().getOffset();
                }
            }
            if (f == null) {
                println("SKIP (no function at " + Long.toHexString(va) + "): " + name);
                continue;
            }
            DecompileResults r = dec.decompileFunction(f, 240, monitor);
            String body;
            if (r.decompileCompleted() && r.getDecompiledFunction() != null) {
                body = r.getDecompiledFunction().getC();
            } else {
                body = "/* DECOMPILE FAILED: " + r.getErrorMessage() + " */\n";
            }
            Files.writeString(Paths.get(OUT, name + ".c"),
                    "/* " + name + " @ 0x" + Long.toHexString(va) + " */\n" + body);
            println("decompiled " + name + " (" + f.getBody().getNumAddresses() + " bytes)");
        }
        dec.dispose();
    }
}
