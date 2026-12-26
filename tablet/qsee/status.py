"""Read the probe descriptor without opening USB endpoints or a serial console."""
from pathlib import Path
import re
import sys

def decode(product):
    m = re.fullmatch(r"T540-ACK618-QSEE-(0x[0-9a-f]{1,8}|unreported)-"
                     r"(skipped|unknown|registered|chardev)"
                     r"(?:-(qtee-objref|no-qtee|unbound|module-error|timeout)-"
                     r"(na|[0-9]+\.[0-9]+\.[0-9]+)"
                     r"(?:-km-(resident|notfound|inconclusive|skipped|error|assembled|cycle|"
                     r"preexisting|lookup|allocation|range|busy|rejected|startfail|mismatch|"
                     r"stopfail|postcheck|missing|metadata|size|bounds|segments|digest|sessions|"
                     r"(?:kmverified|kmattrs|kmgenerate|kmsignbegin|kmsign|kmverifybegin|kmverify|kmdelete)(?:nodelete|deletefailed)?(?:-shared-?[0-9]{1,5}-clock-?[0-9]{1,5})?|"
                     r"haloffline|halentropy|badlevel|halerror|halresult-?[0-9]{1,10}|configfailed|initfailed|"
                     r"missingprop|badversion|properties[0-9]+|rngoffline|rngsource|rngok|rngtransport[0-9]{1,5}|rngresult-?[0-9]{1,10}|"
                     r"factoryoffline|factoryblocked|segfault|aborted|timeout|layout|nosend|badabi|nostart|unexpected|linkfail|unclosed|"
                     r"endpoints|precheck|offline|loadfail|client|release|retain|closing|residual)(?:-listener([0-9]{1,10}))?)?)?", product)
    if not m:
        raise ValueError("Unexpected USB status")
    version, state, tee, firmware, lookup, listener = m.groups()
    print("QSEECom", version, state)
    if listener:
        print("Unserved QSEECom listener", int(listener), hex(int(listener)))
        return 4
    if lookup and lookup.startswith("kmverifiednodelete-shared"):
        if version != "0x1400000" or state != "skipped":
            raise ValueError("Unexpected platform for KeyMint test")
        shared, clock = re.fullmatch(r"kmverifiednodelete-shared(-?[0-9]+)-clock(-?[0-9]+)", lookup).groups()
        print("TEE HMAC verified through Android km_compat; opaque blob cleared. deleteKey unimplemented.")
        print("SharedSecret parameters status", shared, "SecureClock status", clock)
        return 0 if shared == clock == "0" else 4
    if lookup == "kmverifiednodelete":
        if version != "0x1400000" or state != "skipped":
            raise ValueError("Unexpected platform for KeyMint test")
        print("Android km_compat verified a TEE HMAC. Samsung deleteKey is unimplemented.")
        print("Opaque test blob was cleared in RAM. No blob was persisted or exported.")
        return 0
    if lookup == "kmverified":
        if version != "0x1400000" or state != "skipped":
            raise ValueError("Unexpected platform for KeyMint test")
        print("Android km_compat verified a TEE HMAC and accepted the test key deletion.")
        return 0
    if lookup and lookup.startswith("hal"):
        if lookup == "halentropy" and version == "0x1400000" and state == "skipped":
            print("Samsung Keymaster factory initialized and accepted HAL addRngEntropy.")
            return 0
        print("Keymaster HAL status", lookup)
        return 4
    if lookup and lookup.startswith("rng"):
        if lookup == "rngok":
            if version != "0x1400000" or state != "skipped":
                raise ValueError("Unexpected platform for entropy test")
            print("Samsung addRngEntropy returned success after TEE invocation and unload.")
            return 0
        print("Samsung addRngEntropy result", lookup)
        return 4
    if lookup and lookup not in ("resident", "notfound", "inconclusive", "skipped", "error"):
        print("skeymast lifecycle:", lookup)
        if lookup in ("cycle", "sessions"):
            if version != "0x1400000" or state != "skipped":
                raise ValueError("Unexpected platform for lifecycle test")
            if lookup == "cycle":
                print("Start, matching ID, shutdown and second lookup observed. No key operation.")
            else:
                print("Android client opened two sessions, released both and checked for unload.")
                print("No KeyMint command or cryptographic operation was attempted.")
            return 0
        if lookup in ("factoryblocked", "layout", "nosend"):
            if version != "0x1400000" or state != "skipped":
                raise ValueError("Unexpected platform for Samsung test")
            print("Samsung factory opened and closed skeymast. No commands were forwarded.")
            if lookup == "factoryblocked":
                print("Observed the expected CWJ1 buffers. Configuration blocked. No KeyMint service.")
                return 0
        if lookup == "factoryoffline":
            print("Samsung factory reached the loader without SCM in the VM.")
        if lookup == "assembled":
            print("QEMU verified the split firmware. No secure-world call.")
        if lookup == "offline":
            print("No SCM endpoint. No secure-world call.")
        return 4
    if lookup:
        print("skeymast directory result:", lookup)
        if lookup == "resident":
            print("Registration only. No Keymaster operation performed.")
        if lookup in ("error", "inconclusive", "skipped"):
            return 3
    if not tee:
        print("No QTEE probe in this image")
        return 2
    print("QTEE", tee, firmware)
    if tee != "qtee-objref" or firmware in ("na", "0.0.0"):
        print("Firmware response not confirmed")
        return 1
    print("QTEE driver and firmware response observed. Keymaster remains untested.")
    return 0

if __name__ == "__main__":
    found = []
    for path in Path("/sys/bus/usb/devices").glob("*/product"):
        try:
            if ((path.parent / "idVendor").read_text().strip() == "1d6b" and
                (path.parent / "idProduct").read_text().strip() == "0104" and
                path.read_text().startswith("T540-ACK618-QSEE-")):
                found.append(path.read_text().strip())
        except FileNotFoundError:
            continue
    if len(found) != 1:
        sys.exit("Expected one T540 ACK diagnostic device")
    sys.exit(decode(found[0]))
