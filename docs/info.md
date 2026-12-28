## How it works

OMEGA ULTRA INFINITY couples a passive metal network to a digital Circuit-SAT experiment. The reinforced 6 by 4 (24 tile) macro uses IHP SG13G2 and the custom GDS flow. All user ports are digital. The internal driver excites sixteen columns. There are 1000 Metal4 rows, 1000 Metal5 columns and a Via4 at each intersection. The grid is one connected conductor with distributed resistance and capacitance. Settled samples can be highly correlated.

Each row drives a protected CMOS NAND input. The controller selects 21 banks of up to 48 rows and records the active-high readings in a 1000-bit page. A second page stores an earlier assignment. The host can also shift an arbitrary 1000-bit mask and mix the readings into it with XOR. The grid supplies experimental data. The digital verifier determines the result.

The chip evaluates one-output combinational circuits in postfix order. Streaming mode checks one assignment for up to 2000 variables. A false output is inconclusive. Exact mode replays up to 64 tokens and visits at most 4096 assignments over up to 12 variables. Only a completed exhaustive run can report UNSAT. Both modes share a 32-entry stack and 32 one-bit registers. Timing, noise and computational usefulness require silicon measurements.

## How to test

Use a 1 MHz clock, enable the project and hold reset low across at least two rising edges with valid low. Release reset synchronously. On each rising edge with ready and valid both high the circuit accepts one 16-bit packet. Set uio[7] for valid, uio[6:4] for command and concatenate uio[3:0] above ui[7:0] to form the 12-bit word. All bidirectional pads operate as inputs. Clear valid when idle.

Output bits from 0 to 7 are ready, the two result bits (low bit first), done, fault, read data, the digital drive control and sampling. Read the result only when done is high. Codes 0, 1 and 2 mean indeterminate, SAT and UNSAT. A fault indicates a malformed request. Reset after a fault.

| Command | Operation | Word |
| --- | --- | --- |
| 0 | DRIVE | Baseline level, 0 or 1 |
| 1 | SHIFT | Send 125 bytes, least significant byte first |
| 2 | SAMPLE | Bit 0 mixes with a valid page, bit 1 requests inverted pulses, bits 5 to 2 set extra wait clocks |
| 3 | COPY | Zero copies the first page to the second |
| 4 | READ | Index 0 to 1999, returned on bit 5 |
| 5 | BEGIN | Bit 11 enables exact mode, remaining bits give the variable count |
| 6 | TOKEN | One postfix word |
| 7 | FINISH | Zero ends the program |

Send only zero in unused fields. Token values 0 to 1999 push a variable below the declared count. Hexadecimal 800 to 807 mean zero, one, NOT, duplicate, AND, OR, XOR and NAND respectively. Values 900 to 91F pop into a register and 920 to 93F push its saved value. Finish with exactly one value. Initialize page 0 for a nonzero variable count and also page 1 when using more than 1000 variables.

For a first test send hexadecimal packets 8001 and A000, wait for ready, then read row zero with C000. Expect a high bit. Repeat with 8000 and A000 for a low bit. Start with stable precharge at 1 MHz and only test other modes after characterization in the approved board operating envelope. The reinforced layout's 21-bank slow-corner simulations returned 2,000 correct captures, with 1.540 ns maximum D-pin transition versus 2.5074 ns reference. These are ideal-rail simulations, not silicon results or full reliability qualification. Retain raw words across any authorized test conditions.

For a contradiction send D801 E000 E803 E802 E804 F000 and wait for done. The result should be 2 with fault low. Replace E804 with E805 for a tautology, with expected result 1. Read the witness with C000 before sending another command.

## External hardware

A synchronous digital controller with access to the Tiny Tapeout user pins is sufficient. Use a shared clock and respect the board voltage levels. No analogue pin, probe or external bias is required.

## Physical submission status

The active 6 × 4 SG13G2 masks and synthetic fill study are separate. No compatible live SG13G2 Tiny Tapeout shuttle has been announced; final die placement, fill, DRC, LVS, electrical reliability and silicon measurements remain required.
