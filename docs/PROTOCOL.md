# Digital protocol for OMEGA ULTRA INFINITY

## Clock and reset

Start with a 1 MHz clock and hold `ena=1`. With `valid=0`, assert `rst_n=0` for at least two rising edges, then release reset synchronously. A rising edge with `ena=0` also resets the logic. Reset invalidates the pages and data registers. Their contents at power-up are unspecified.

For each 16-bit packet, drive `uio_in` with the high byte and `ui_in` with the low byte. A packet transfers on a rising edge with both `ready` and `valid` high. While busy, either hold `valid=0` or keep the packet stable until accepted. Deassert `valid` before the next rising edge to avoid repeating a command, or present the next packet. All bidirectional pads operate as inputs. The macro has no analog user ports.

| Input bits | Meaning |
|---|---|
| 15 | `valid` |
| 14 through 12 | Command code |
| 11 through 0 | Payload. Set unused bits to zero. |

| `uo_out` bit | Meaning |
|---|---|
| 0 | `ready` permits a transfer, including during program reception. |
| 2 through 1 | 0 indeterminate, 1 SAT, 2 UNSAT, 3 reserved. Read with `done=1`. |
| 3 | `done` stays high during witness readout. |
| 4 | `fault` marks a rejected request. Discard the result and reset before retrying. |
| 5 | `read_data` holds the bit selected by READ. |
| 6 | Digital drive command. The actual grid voltage remains internal. |
| 7 | Grid acquisition in progress. |

## Commands

The first hexadecimal digit of each packet includes the valid bit. Row indices start at zero.

| Command | Packet | Operation |
|---|---|---|
| 0 DRIVE | `8000` or `8001` | Set the baseline drive level and restart the byte counter. |
| 1 SHIFT | `90bb` | Load page 0 with 125 consecutive bytes, least significant first. The page becomes valid on the 125th byte. |
| 2 SAMPLE | `A0ww` | Bit 0 selects XOR with a valid page. Bit 1 temporarily inverts the drive level. Bits 5 through 2 request 0 to 15 extra wait cycles. |
| 3 COPY | `B000` | Copy valid page 0 into page 1. |
| 4 READ | `Ciii` | Read decimal index 0 to 1999 encoded in hex from a valid page. Preserve the result and apply the exhaustive trial mask when reading the witness. |
| 5 BEGIN | `Dnnn` | Bit 11 selects exhaustive mode. The low 11 bits give the variable count. |
| 6 TOKEN | `Ettt` | Append or execute a postfix instruction. |
| 7 FINISH | `F000` | End the stream or start the internal search. |

Acquisition covers 20 banks of 48 rows and one bank of 40. SAMPLE selects a bank and ARM applies the requested drive. After `1+k` wait cycles the registers capture the active-low output. On the next edge CAPTURE inverts the sample and writes that segment of the page. The additional time until `ready` returns is `21 × (3+k)` cycles, or 63 to 378 µs at 1 MHz. In XOR mode a high grid reading toggles the previous digital bit. Row 0 maps to bit 0.

For 1,001 to 2,000 variables, first prepare bits 1000 through 1999 in page 0. Send COPY, then prepare bits 0 through 999 in page 0. Use SHIFT, SAMPLE or both. Only indices below the declared count are available to the program. Both pages reuse the same physical capture circuitry at different times.

## Programs and results

FINISH requires a single expression on the stack. The engine provides 32 stack slots and 32 one-bit temporary registers. Reading an uninitialized temporary, missing an operand, using an invalid index or finishing with the wrong stack depth gives `done=1, fault=1, result=0`. A truncated program without FINISH waits for more data. Use reset to abort it.

| Hex token | Action |
|---|---|
| 000–7CF | Push a variable whose index is below the declared count. |
| 800, 801 | Push 0 or 1. |
| 802, 803 | Invert or duplicate the top bit. |
| 804, 805, 806, 807 | Pop two bits and push their AND, OR, XOR or NAND. |
| 900–91F | Pop a bit and store it in the register selected by the low five bits. |
| 920–93F | Push the selected register. |

**Streaming mode** checks one candidate for up to 2,000 variables. It consumes each token on acceptance without storing the full program. A true output gives SAT. A false output gives an indeterminate result. To try a different assignment, the host can resend the program. The [capacity test](../reports/logic/bounds.json) exercised 76,492 tokens with 2,000 variables, all 32 temporary registers and stack depth 32. One candidate satisfied the program. Flipping one bit gave an indeterminate result. Bandwidth, storage, stack depth and execution time still bound practical capacity.

**Exhaustive mode** accepts 0 to 12 variables and 1 to 64 tokens. Each trial XORs the seed with the counter. Counter values from 0 to `2^n−1` visit every assignment exactly once. The engine clears the stack and invalidates the temporaries between trials. The worst-case time after FINISH is `(length+1) × 2^n` cycles. At 12 variables and 64 tokens, simulation confirmed 266,240 cycles, or 266.24 ms at 1 MHz, for both a contradiction and a sole witness in the last trial. UNSAT requires exhausting the entire range. This clock target and RTL simulation give no guarantee of silicon timing.

A valid READ preserves `done` and the result. Read the witness before sending any other command. Verify it against the original circuit. An indeterminate streaming result with `fault=0` means the candidate failed to satisfy that circuit.

## Minimal test

1. After reset, send `8000 A002`, wait for `ready` and read the first bit with `C000`. Repeat with `A000` and then `C000`, waiting for `ready`. The model predicts a one followed by a zero.
2. To evaluate `x0 AND NOT x0`, send `D801 E000 E803 E802 E804 F000`. Wait for `done`. Expect UNSAT with the low five output bits equal to `0x0D`.
3. Replace `E804` with `E805` to evaluate the tautology. Expect SAT and `0x0B`. Read the witness with `C000`.
4. With page 0 cleared, `D001 E000 F000` checks the zero candidate for `x0` in streaming mode. Expect indeterminate and `0x09`.

## AIGER host software

[omega.py](../tools/omega.py) accepts the ASCII AAG combinational subset with one output, ordered inputs and ordered AND gates. It rejects latches, extra properties, cycles, forward references and programs exceeding the available resources. It compiles only the logic feeding the output and reuses temporaries after their last use.

```bash
mkdir -p build
python3 tools/omega.py examples/contradiction.aag --mode exact --source raw --pulse
python3 tools/omega.py examples/shared.aag --mode stream --assignment 3 --readback
python3 tools/omega.py examples/and2000.aag --mode stream --source raw --pulse --readback -o build/and2000.hex
```

Each output line is a packet subject to the handshake above. For a hardware controller, import `AIG` and `transact` and supply a `tick(packet)` function that returns the output byte after a rising edge. The host verifies each SAT answer by reading the witness and evaluating the original AAG. See [host_test.py](../sim/host_test.py) for a working connection.

## Drive timing

Start with `8001 A000` and read the page after `ready` returns. Use `8000 A000` for a low reference. These sequences establish the drive before selecting the first bank. Compare the high result with `8000 A002`, which inverts the drive during acquisition. In the [receiver simulation](VALIDATION.md#effect-of-drive-timing), precharging reduced transition times at D. Several NAND input transitions still fell outside the Liberty characterization range. Record the two modes separately.

## Sweep through the digital pins

[acquire.py](../tools/acquire.py) tests 16 wait settings and all four combinations of baseline and inversion. One sweep comprises 64 acquisitions and 64,000 individual reads. The controller accepts a synchronous interface and observes only the eight output bits. It records per-row differences from the expected DC level. Protocol errors stop the measurement. A completed sweep leaves the driver low.

```python
# Reset the board synchronously before calling sweep.
# Add the tools directory to the Python search path.
from acquire import sweep
records = sweep(tick, repetitions=1)
```

Each record includes the complete word in hex, with row 0 in the least significant bit, counts of high bits per bank and overall, and deviations from the commanded level. The optional `save` callback receives each completed record so earlier measurements survive an interruption. The digital tests use the LVS-extracted netlist with zero-delay cells. Substitute a board-specific `tick` function to repeat this procedure on hardware.
