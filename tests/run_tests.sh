#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# NEXT-8's tests on this computer: the sequencer alone, then the whole firmware in fm1-base's simulator by the FM-1's own keys.
#   tests/run_tests.sh        (the app against the firmware: cd android; gradle :app:testDebugUnitTest)
set -e
cd "$(dirname "$0")/.."; O=app/build/tests; mkdir -p "$O"
${CC:-cc} -Wall -Wno-attributes -Wno-unused -Wno-misleading-indentation -g -O1 -fsanitize=address,undefined -DPLAT_HOST -Iapp -o "$O/seq_test" tests/seq_test.c -lm && "$O/seq_test"
sh build.sh --host >/dev/null 2>&1; app/build/host/next-8_host tests/behave.txt "$O" > "$O/behave.log" 2>&1 && echo "behave: ok" || { grep FAIL "$O/behave.log"; exit 1; }
