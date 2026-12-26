// Load and relocate the vendor library without opening an audio device.
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <hardware/hardware.h>
#include <hardware/audio.h>
_Static_assert(sizeof(void *) == 4, "ARM32 only");

int main(void) {
    void *lib = dlopen("audio.primary.qcom.so", RTLD_NOW | RTLD_LOCAL);
    if (!lib) {
        fprintf(stderr, "%s\n", dlerror());
        return 1;
    }
    const hw_module_t *module = dlsym(lib, HAL_MODULE_INFO_SYM_AS_STR);
    if (!module || module->tag != HARDWARE_MODULE_TAG || !module->id ||
        strcmp(module->id, AUDIO_HARDWARE_MODULE_ID) ||
        !module->methods || !module->methods->open)
        return 2;
    puts("PASS ARM32 audio HAL relocated, module validated, device unopened");
    return 0;
}
