// SPDX-License-Identifier: Apache-2.0
// Tiny Tapeout custom-GDS integration stub. Internal terminals are not IOs.
`default_nettype none
(* blackbox *)
module tt_um_polloxddd_omega (
`ifdef USE_POWER_PINS
    input wire VGND, VDPWR,
`endif
    input wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input wire [7:0] uio_in,
    output wire [7:0] uio_out, uio_oe,
    input wire ena, clk, rst_n
);
endmodule
`default_nettype wire
