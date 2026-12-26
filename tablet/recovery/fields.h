// SPDX-License-Identifier: GPL-2.0-only
// Presence only. Never return the value or use this as a validation result.
static unsigned field_status(const char *cmd, int len)
{
    static const char keys[][32] = {
        "androidboot.vbmeta.size=", "androidboot.vbmeta.hash_alg=",
        "androidboot.vbmeta.digest="
    };
    if (!cmd || len <= 1) return 1;
    if (len > 16384 || cmd[len-1] || memchr(cmd, 0, len-1)) return 2;
    unsigned seen = 0;
    for (int i = 0; i < len-1;) {
        if (cmd[i] == ' ' || cmd[i] == '\t') { i++; continue; }
        int start = i;
        while (i < len-1 && cmd[i] != ' ' && cmd[i] != '\t') i++;
        for (unsigned j = 0; j < 3; j++) {
            size_t n = strlen(keys[j]);
            if ((size_t)(i-start) < n || memcmp(cmd+start, keys[j], n)) continue;
            if (seen & (1u << j)) return 3;
            seen |= 1u << j;
        }
    }
    return 4 + seen;
}
