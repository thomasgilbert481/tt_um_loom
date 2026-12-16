#!/usr/bin/env bash
# Send one 10BASE-T frame into the Ethernet receiver and see what comes out:
#
#     bash scripts/try_eth_rx.sh                 (golden model, a few seconds)
#     bash scripts/try_eth_rx.sh --bad-crc       (the error path)
#     bash scripts/try_eth_rx.sh --echo          (eth_echo.loom: the frame comes back)
#     bash scripts/try_eth_rx.sh --rtl           (the same on the Verilog of src/)
#     bash scripts/try_eth_rx.sh --trace DIR     (also a pin trace of the frame start)
#
# A frame from the IEEE 802.3 reference transmitter
# (tools/protomodels/ethernet_tx_ref.py), with link pulses, noise and 13.5 ns
# of jitter, goes through the board of docs/SEMANTICS.md 6.13.1 onto the pads
# and into firmware/eth_rx.loom. It prints the bytes the program received,
# LEN and STATUS with every bit named (CRC ok, bad CRC, overflow, odd bits,
# too long) and the FCS against zlib.crc32. All options: --help
# (tools/try_eth_rx.py).
#
# Python 3.10 or later with PyYAML: run scripts/quickstart.sh once (it makes
# .venv, which this script uses), or source scripts/dev_env.sh. --rtl also
# needs iverilog, cocotb-config and make on PATH, as scripts/try_rtl.sh does;
# on a laptop one frame took 13 to 19 s on the RTL and --echo 25 s, the
# Verilog build included. The RTL log is test/sim_build/try_eth_rx/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [ -n "${LOOM_PY:-}" ]; then
  PY="$LOOM_PY"
elif [ -x "$ROOT/.venv/bin/python" ]; then
  PY="$ROOT/.venv/bin/python"
  export PATH="$ROOT/.venv/bin:$PATH"
else
  PY="${PYTHON:-python3}"
fi
if ! "$PY" -c 'import yaml' 2>/dev/null; then
  echo "try_eth_rx: $PY has no PyYAML. Run scripts/quickstart.sh once (it makes" >&2
  echo "  .venv), or source scripts/dev_env.sh, then run this again." >&2
  exit 1
fi
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

for arg in "$@"; do
  if [ "$arg" = "--rtl" ]; then
    for tool in iverilog cocotb-config make; do
      if ! command -v "$tool" >/dev/null 2>&1; then
        echo "try_eth_rx: $tool not found. Install Icarus Verilog (apt install iverilog," >&2
        echo "  brew install icarus-verilog) and run scripts/quickstart.sh again, or" >&2
        echo "  source scripts/dev_env.sh; or leave out --rtl for the golden model." >&2
        exit 3
      fi
    done
  fi
done

start=$(date +%s)
"$PY" -m tools.try_eth_rx "$@"
case " $* " in
  *" -h "*|*" --help "*) ;;
  *) echo "try_eth_rx: $(( $(date +%s) - start )) s" ;;
esac
