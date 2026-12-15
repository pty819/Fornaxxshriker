#!/bin/sh
# Exercise both production link implementations and the shared audio task without hardware.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "${TMPDIR:-/tmp}/fornaxx-link.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/driver" "$tmp/freertos"
for h in driver/gpio driver/i2c_master freertos/FreeRTOS freertos/task esp_log esp_timer; do
    printf '#include "amp_idf_mock.h"\n' > "$tmp/$h.h"
done
cat > "$tmp/profiles.h" <<'PROFILE'
static const acm8816_reg_t setup[] = {{0, 0}, {4, 0}};
static const acm8816_profile_t profiles[] = {
    {0x40, setup, 2, setup, 2}, {0x41, setup, 2, setup, 2},
};
PROFILE
for rev in 42 43; do
    "${CC:-cc}" -std=c11 -Wall -Wextra -Werror -Wno-unused-parameter \
        -D"ACM8816_R$rev"=1 -I"$tmp" -Itests/host -Imain -Icomponents/acm8816/include \
        main/amp_r42.c "main/amp_link_r$rev.c" components/acm8816/acm8816.c tests/host/amp_link.c \
        -o "$tmp/check"
    "$tmp/check" normal
    "$tmp/check" timeout
    "$tmp/check" nack
    "$tmp/check" fault
    if [ "$rev" = 43 ]; then
        "$tmp/check" bounce
        "$tmp/check" missing-esp
        "$tmp/check" unstable
        "$tmp/check" drop
        "$tmp/check" already-ready
    fi
done
