// SPDX-License-Identifier: Apache-2.0
// Standalone RAM test. Initialize Bionic using the actual Android build files.
#include <android-base/file.h>
#include <android-base/strings.h>
#include <property_info_serializer/property_info_serializer.h>
#include <sys/stat.h>
#include <sys/system_properties.h>
#include <string>
#include <vector>

extern "C" int __system_property_area_init();
extern "C" int __system_property_add(const char*, unsigned, const char*, unsigned);

int main() {
    using namespace android::properties;
    using namespace android::base;
    std::vector<PropertyInfoEntry> entries;
    std::string text, tree, error;
    for (auto file : {"/system/etc/selinux/plat_property_contexts",
                      "/system/system_ext/etc/selinux/system_ext_property_contexts",
                      "/vendor/etc/selinux/vendor_property_contexts",
                      "/product/etc/selinux/product_property_contexts"}) {
        std::vector<std::string> errors;
        if (!ReadFileToString(file, &text)) return 1;
        ParsePropertyInfoFile(text, true, &entries, &errors);
        if (!errors.empty()) return 2;
    }
    if (!BuildTrie(entries, "u:object_r:default_prop:s0", "string", &tree, &error)) return 3;
    if (mkdir("/dev/__properties__", 0755) ||
        !WriteStringToFile(tree, "/dev/__properties__/property_info", 0444, 0, 0)) return 4;
    if (__system_property_area_init()) return 5;
    for (auto file : {"/system/build.prop", "/vendor/build.prop"}) {
        if (!ReadFileToString(file, &text)) return 6;
        for (const auto& line : Split(text, "\n")) {
            auto pos = line.find('=');
            if (pos == std::string::npos) continue;
            std::string name = line.substr(0, pos), value = line.substr(pos + 1);
            if (name != "ro.build.type" && name != "ro.build.version.release" &&
                name != "ro.build.version.security_patch" && name != "ro.vendor.build.security_patch")
                continue;
            if (value.empty() || __system_property_add(name.c_str(), name.size(), value.c_str(), value.size()))
                return 7;
        }
    }
    return 0;
}
