// SPDX-License-Identifier: Apache-2.0
// Resolve the real HAL entry points without creating a device or registering a service.
#include <dlfcn.h>
#include <stdio.h>
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    void *handle = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!handle || !dlsym(handle, argv[2])) {
        fprintf(stderr, "Unable to load %s: %s\n", argv[1], dlerror());
        return 1;
    }
    printf("Loaded %s\n", argv[1]);
    return 0;
}
