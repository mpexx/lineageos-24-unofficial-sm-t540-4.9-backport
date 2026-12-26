// SPDX-License-Identifier: Apache-2.0
// Genuine CWJ1 Keymaster 4 provider for the Android platform's km_compat path.
#include <android/hardware/keymaster/4.0/IKeymasterDevice.h>
#include <android/hidl/manager/1.0/IServiceManager.h>
#include <dlfcn.h>
#include <hidl/HidlTransportSupport.h>
#include <hidl/ServiceManagement.h>
#include <unistd.h>
#include <log/log.h>
#include <utils/StrongPointer.h>

namespace km = android::hardware::keymaster::V4_0;
namespace manager = android::hidl::manager::V1_0;

int main() {
    // Fail before invoking firmware if this build cannot publish the real HAL.
    auto sm = android::hardware::defaultServiceManager();
    if (!sm) { ALOGE("No hardware service manager"); return 2; }
    auto transport = sm->getTransport(km::IKeymasterDevice::descriptor, "default");
    if (!transport.isOk() || transport != manager::IServiceManager::Transport::HWBINDER) {
        ALOGE("Keymaster 4.0/default is not declared as hwbinder");
        return 7;
    }
    void* helper = dlopen("libkeymaster_helper.so", RTLD_NOW | RTLD_LOCAL);
    if (!helper) { ALOGE("Samsung helper: %s", dlerror()); return 3; }
    void* factoryLib = dlopen("libskeymaster4device.so", RTLD_NOW | RTLD_LOCAL);
    if (!factoryLib) { ALOGE("Samsung device: %s", dlerror()); return 3; }
    using Factory = km::IKeymasterDevice* (*)(km::SecurityLevel);
    auto factory = reinterpret_cast<Factory>(dlsym(factoryLib,
        "_ZN10skeymaster22CreateSKeymasterDeviceEN7android8hardware9keymaster4V4_013SecurityLevelE"));
    if (!factory) return 3;
    // Never call the Samsung factory without both the client and loader nodes.
    if (access("/dev/tee0", R_OK | W_OK) || access("/dev/teepriv0", R_OK | W_OK)) {
        ALOGE("Samsung TEE endpoints unavailable");
        return 8;
    }
    android::hardware::configureRpcThreadpool(1, true);
    android::sp<km::IKeymasterDevice> device = factory(km::SecurityLevel::TRUSTED_ENVIRONMENT);
    if (!device) { ALOGE("Samsung Keymaster initialization failed"); return 4; }
    bool tee = false;
    auto info = device->getHardwareInfo([&](km::SecurityLevel level, const auto&, const auto&) {
        tee = level == km::SecurityLevel::TRUSTED_ENVIRONMENT;
    });
    if (!info.isOk() || !tee) return 5;
    if (device->registerAsService("default") != android::OK) return 6;
    android::hardware::joinRpcThreadpool();
    return 9;
}
