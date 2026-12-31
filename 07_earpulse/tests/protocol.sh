#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cc -std=c11 -O1 -Wall -Wextra -Werror -fsanitize=undefined,address -fno-sanitize-recover=undefined -DFACTORY_FTM -Ifirmware tests/transport.c firmware/transport.c firmware/snn.c -lm -o "$d/check"
"$d/check" "$d/frames"
javac --release 11 -d "$d" reader/android/src/org/earpulse/bench/Report.java tests/ProtocolTest.java
java -cp "$d" org.earpulse.bench.ProtocolTest "$d/frames"
python - "$d/frames" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]).read_bytes()
for tag,b in [('advertising PDU before radio CRC',p[:39]),('mailbox',p[39:52]),('invalid optical input',p[52:])]:print(tag,b.hex(' '))
PY
