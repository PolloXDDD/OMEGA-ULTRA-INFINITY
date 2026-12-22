#!/usr/bin/env python3
"""Digital characterization of OMEGA via the externally observable pins.

The caller resets the device and provides tick(word) -> uo_out after one rising
edge. No internal signals are required. A disagreeing sample is recorded, never
coerced to its expected DC value. A framing fault aborts the acquisition.
"""
from collections import Counter
from omega import packet, DRIVE, SAMPLE, READ


def sweep(tick, repetitions=1, *, save=None):
    if not isinstance(repetitions, int) or repetitions < 1:
        raise ValueError("positive number of repetitions required")
    records = []
    clocks = 0
    disagree = [0] * 1000

    def step(word, drive, busy=False):
        nonlocal clocks
        value = tick(word)
        clocks += 1
        expected = (drive << 6) | (128 if busy else 1)
        if not 0 <= value <= 255 or value & 0xdf != expected:
            raise RuntimeError(f"clock {clocks}, packet {word:04x}, got {value:02x}, expected {expected:02x} under mask df")
        return (value >> 5) & 1

    for run in range(repetitions):
        for delay in range(1, 17):
            # Measure both pulse polarities and both constant reference levels.
            for base, pulse in ((0, 0), (0, 1), (1, 0), (1, 1)):
                level = base ^ pulse
                start = clocks
                step(packet(DRIVE, base), base)
                step(packet(SAMPLE, ((delay - 1) << 2) | (pulse << 1)), base, True)
                for bank in range(21):
                    for _ in range(delay):
                        step(0, level, True)
                    step(0, base, True)
                    step(0, base, bank < 20)
                wait = clocks - start - 2
                samples = [step(packet(READ, index), base) for index in range(1000)]
                word = sum(bit << idx for idx, bit in enumerate(samples))
                count = sum(samples)
                for idx, bit in enumerate(samples):
                    disagree[idx] += bit != level
                rec = dict(repetition=run, baseline=base, invert=pulse,
                           wait_clocks=delay, busy_clocks=wait,
                           target_level=level, high_rows=count,
                           mismatches=count if level == 0 else 1000 - count,
                           bank_high_rows=[sum(samples[i:i+48]) for i in range(0, 1000, 48)],
                           bitmap_x999_to_x0_hex=f"{word:0250x}")
                records.append(rec)
                if save is not None:
                    save(rec)
    step(packet(DRIVE, 0), 0)
    return dict(clocks=clocks, acquisition_count=len(records), bits_read=1000*len(records),
                mismatches=sum(disagree), mismatches_by_row={str(i): n for i, n in enumerate(disagree) if n},
                distinct_observed_words=len(Counter(rec['bitmap_x999_to_x0_hex'] for rec in records)),
                records=records)
