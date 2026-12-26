// SPDX-License-Identifier: Apache-2.0
// Android 17 RAM-only lab client. No session or key material is returned over USB.
#include <android/hardware/keymaster/4.0/IKeymasterDevice.h>
#include <dlfcn.h>
#include <sys/random.h>
#include <sys/system_properties.h>
#include <cstdio>
#include <unistd.h>
#include <cstring>
namespace km = android::hardware::keymaster::V4_0;
int main() {
    char value[PROP_VALUE_MAX];
    for (auto name : {"ro.build.version.security_patch", "ro.vendor.build.security_patch",
                      "ro.build.type", "ro.build.version.release"}) {
        if (__system_property_get(name, value) <= 0) { puts("missingprop"); return 1; }
    }
    if (strcmp(value, "17")) { puts("badversion"); return 1; }
    void* helper = dlopen("libkeymaster_helper.so", RTLD_NOW | RTLD_LOCAL);
    if (!helper) { puts("linkfail"); return 1; }
    void* lib = dlopen("libskeymaster4device.so", RTLD_NOW | RTLD_LOCAL);
    if (!lib) { puts("linkfail"); return 1; }
    using Factory = km::IKeymasterDevice* (*)(km::SecurityLevel);
    auto factory = reinterpret_cast<Factory>(dlsym(lib,
        "_ZN10skeymaster22CreateSKeymasterDeviceEN7android8hardware9keymaster4V4_013SecurityLevelE"));
    if (!factory) { puts("linkfail"); return 1; }
    android::sp<km::IKeymasterDevice> dev = factory(km::SecurityLevel::TRUSTED_ENVIRONMENT);
    if (!dev) { puts("initfailed"); return 1; }
    bool tee = false;
    auto info = dev->getHardwareInfo([&](km::SecurityLevel level, const auto&, const auto&) {
        tee = level == km::SecurityLevel::TRUSTED_ENVIRONMENT;
    });
    if (!info.isOk() || !tee) { puts("badlevel"); return 1; }
    android::hardware::hidl_vec<uint8_t> entropy;
    entropy.resize(32);
    if (getrandom(entropy.data(), 32, 0) != 32) { puts("rngsource"); return 1; }
    auto rc = dev->addRngEntropy(entropy);
    if (!rc.isOk()) { puts("halerror"); return 1; }
    auto code = static_cast<km::ErrorCode>(rc);
    if (code != km::ErrorCode::OK) { printf("halresult%d\n", static_cast<int>(code)); return 1; }
    if (access("/system/lib64/libt540_km_check.so", F_OK) == 0) {
        void* check = dlopen("libt540_km_check.so", RTLD_NOW | RTLD_LOCAL);
        if (!check) { fprintf(stderr, "%s\n", dlerror()); puts("linkfail"); return 1; }
        using Test = const char* (*)(km::IKeymasterDevice*);
        auto test = reinterpret_cast<Test>(dlsym(check, "t540_keymint_check"));
        if (!test) { puts("linkfail"); return 1; }
        const char* result = test(dev.get());
        puts(result);
        return strcmp(result, "kmverified") != 0;
    }
    puts("halentropy");
    return 0;
}
