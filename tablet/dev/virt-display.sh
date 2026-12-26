#!/bin/bash
# Called from the disposable QEMU disk test. Use exactly the tablet's scanout.
set -euo pipefail
dt=$1
"$2" -machine virt,dumpdtb="$dt" -cpu cortex-a72 -smp 8 -m 3072 -nodefaults -nic none -display none -serial null
fdtput -c "$dt" /reserved-memory
fdtput -t i "$dt" /reserved-memory '#address-cells' 2
fdtput -t i "$dt" /reserved-memory '#size-cells' 2
fdtput "$dt" /reserved-memory ranges
fdtput -c "$dt" /reserved-memory/splash@9c000000
fdtput "$dt" /reserved-memory/splash@9c000000 no-map
fdtput -c "$dt" /display@9c000000
for node in /reserved-memory/splash@9c000000 /display@9c000000; do
    fdtput -t x "$dt" "$node" reg 0 9c000000 0 8ca000
done
fdtput -t s "$dt" /display@9c000000 compatible samsung,t540-boot-display
