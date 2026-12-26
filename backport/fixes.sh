# The vendor audio driver overestimates the size of its local buffer.
f=techpack/audio/asoc/codecs/wcd_cpe_core.c
git show HEAD:"$f" | sed '1981,1982c\	 snprintf(proc_name, sizeof(proc_name), "%s%d%s", cpe_name, id, state_name);' >"$f"
for f in techpack/audio/asoc/codecs/Kbuild drivers/staging/qcacld-3.0/Kbuild; do
 grep -q '^ccflags-y += -Wno-error=implicit-enum-enum-cast' "$f" || printf '\nccflags-y += -Wno-error=implicit-enum-enum-cast\n' >>"$f"
done
