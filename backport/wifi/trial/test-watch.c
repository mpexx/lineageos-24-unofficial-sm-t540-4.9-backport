// Host only. Run the test binary in an empty temporary working directory.
#include <assert.h>
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int signals, reject;
static const char *change;

static void put(const char *name, const char *value) {
    FILE *f = fopen(name, "w");
    assert(f && fputs(value, f) >= 0);
    assert(fclose(f) == 0);
}

static int signal_ready(const char *key, const char *value) {
    assert(strcmp(key, "vendor.t540.radio.guarded") == 0);
    assert(strcmp(value, "1") == 0);
    assert(++signals == 1);
    if (reject) return -1;
    if (change) put("subsys4/crash_count", change);
    else assert(unlink("subsys4/name") == 0);
    return 0;
}

#define MODEM_NODE "./"
#define __system_property_set signal_ready
#define main watch_main
#include "watch.c"
#undef main

int main(void) {
    alarm(5);
    assert(watch_main() == 1);
    assert(!mkdir("subsys4", 0700));
    assert(access("subsys4/name", F_OK) != 0 && access("subsys4/crash_count", F_OK) != 0);
    assert(watch_main() == 1);
    put("subsys4/name", "modem\n");
    assert(watch_main() == 1);
    put("subsys4/crash_count", "0\n");
    put("subsys4/name", "adsp\n");
    assert(watch_main() == 1);
    put("subsys4/name", "modem\n");
    const char *bad[] = {"", "0", "00\n", "0\n1", "1\n", "8\n", "-1\n", "bad\n"};
    for (size_t i = 0; i < sizeof(bad) / sizeof(*bad); ++i) {
        put("subsys4/crash_count", bad[i]);
        assert(watch_main() == 1);
    }
    assert(signals == 0);
    put("subsys4/crash_count", "0\n");
    assert(!rename("subsys4", "subsys5"));
    assert(!mkdir("subsys4", 0700));
    put("subsys4/name", "modem\n");
    assert(watch_main() == 1 && signals == 0);
    assert(!unlink("subsys4/name") && !rmdir("subsys4"));
    reject = 1;
    assert(watch_main() == 2 && signals == 1);
    assert(!rename("subsys5", "subsys4"));
    reject = signals = 0;
    change = "1\n";
    assert(watch_main() == 3 && signals == 1);
    signals = 0;
    change = NULL;
    put("subsys4/crash_count", "0\n");
    assert(watch_main() == 3 && signals == 1);
    assert(unlink("subsys4/crash_count") == 0);
    assert(!rmdir("subsys4"));
    puts("PASS: modem identity, counter, property failures, runtime crash and node loss");
    return 0;
}
