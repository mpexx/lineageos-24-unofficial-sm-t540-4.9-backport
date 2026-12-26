// SPDX-License-Identifier: Apache-2.0
// Standalone, single-threaded RAM diagnosis. Never publish this device to Binder.
#include <dlfcn.h>
#include <stdio.h>
extern void t540_probe_failed(void);

int main(void) {
    // Create a separate local dependency group before the HAL brings in
    // Android 17 libcrypto. Bionic otherwise resolves the wrong ASN.1 ABI.
    void *helper = dlopen("libkeymaster_helper.so", RTLD_NOW | RTLD_LOCAL);
    if (!helper) {
        fprintf(stderr, "CWJ1 helper: %s\n", dlerror());
        puts("linkfail");
        return 1;
    }
    void *lib = dlopen("libskeymaster4device.so", RTLD_NOW | RTLD_LOCAL);
    void *(*create)(int) = lib ? dlsym(lib,
        "_ZN10skeymaster22CreateSKeymasterDeviceEN7android8hardware9keymaster4V4_013SecurityLevelE") : NULL;
    if (!create) {
        fprintf(stderr, "CWJ1 factory: %s\n", dlerror());
        puts("linkfail");
        return 1;
    }
    // Same SecurityLevel::TRUSTED_ENVIRONMENT argument as the CWJ1 service.
    if (create(1)) {
        puts("unexpected");
        return 1;
    }
    t540_probe_failed();
    return 1;
}
