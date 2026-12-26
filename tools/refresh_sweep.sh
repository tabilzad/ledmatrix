#!/usr/bin/env bash
# Measure refresh rate vs. free CPU for candidate timing flags, using the static testpattern.
# Zero 2 W + Triple Bonnet: hardware pulses on GPIO18 and the refresh thread pinned to core 3
# (isolcpus=3), so the question is the lowest GPIO slowdown / shortest LSB pulse that still gives a
# clean image. Idle CPU is over all 4 cores: ~75 % means the other three are untouched.
# (For comparison, a single-core Pi Zero W with software pulses: 11-bit/130 ns left ~9 % idle.)
#
# Run ON THE PI, detached so a starved ssh session can't lose results:
#   nohup ~/ledmatrix/tools/refresh_sweep.sh > ~/refresh_sweep.txt 2>&1 &
#
# Each line: extra flags | refresh min/median Hz | idle CPU % (= headroom for the dashboard)
set -u
cd "$(dirname "$0")/testpattern" || exit 1
BASE=$(../../scripts/matrix_flags.py)
SECS=${SECS:-40}

# "LABEL|flags" -- the label is drawn on the panel so a viewer can match what they see.
CANDIDATES=(
  "A|--led-slowdown-gpio=1 --led-pwm-bits=11 --led-pwm-lsb-nanoseconds=130"
  "B|--led-slowdown-gpio=2 --led-pwm-bits=11 --led-pwm-lsb-nanoseconds=130"
  "C|--led-slowdown-gpio=3 --led-pwm-bits=11 --led-pwm-lsb-nanoseconds=130"
  "D|--led-slowdown-gpio=1 --led-pwm-bits=11 --led-pwm-lsb-nanoseconds=100"
  "E|--led-slowdown-gpio=2 --led-pwm-bits=11 --led-pwm-lsb-nanoseconds=100"
)

cpu_idle() { awk '/^cpu /{print $5+$6, $2+$3+$4+$5+$6+$7+$8+$9}' /proc/stat; }

for cand in "${CANDIDATES[@]}"; do
  label=${cand%%|*}; extra=${cand#*|}
  log=$(mktemp)
  # Later flags override earlier ones, so $extra wins over matrix.yaml.
  sudo timeout "$SECS" ./testpattern $BASE $extra --label="$label" --led-show-refresh >"$log" 2>&1 &
  sleep 5
  read -r i0 t0 < <(cpu_idle)
  sleep $((SECS - 7))
  read -r i1 t1 < <(cpu_idle)
  wait
  hz=$(tr '\r' '\n' < "$log" | grep -oE '[0-9.]+Hz' | tail -20 | tr -d Hz | sort -n)
  idle=$(awk -v a="$i0" -v b="$i1" -v c="$t0" -v d="$t1" 'BEGIN{ if (d>c) printf "%.0f", 100*(b-a)/(d-c); else print "?" }')
  printf '%s  %-80s | min %5sHz median %5sHz | idle %3s%%\n' "$label" "$extra" \
    "$(echo "$hz" | head -1)" "$(echo "$hz" | sed -n 10p)" "$idle"
  rm -f "$log"
  sleep 2
done
echo DONE
