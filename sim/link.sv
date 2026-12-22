// SPDX-License-Identifier: Apache-2.0
// File protocol for end-to-end host tests. sense_n is driven by external
// test stimuli (sampled NGspice plateau voltages), only in this harness.
`timescale 1ns/1ps
module link_test;
    reg clk=0, rst_n=0, ena=0;
    reg [7:0] ui_in=0,uio_in=0;
    reg [999:0] sense_n;
    wire [7:0] uo_out,uio_out,uio_oe;
    wire [20:0] bank_en;
    wire excite;
    omega_core dut(.*);
    integer f=32'h80000000;
    integer n;
    reg [15:0] word_in;
    initial forever begin
        n=$fscanf(f,"%d %d %h %h",rst_n,ena,word_in,sense_n);
        if (n!=4) $finish;
        {uio_in,ui_in}=word_in;
        #500; clk=1; #500; clk=0;
        if (uio_oe!==0 || uio_out!==0 || (^uo_out===1'bx) || (^bank_en===1'bx))
            $fatal(1,"unknown or enabled I/O");
        $display("%02x %06x %01x",uo_out,bank_en,excite);
        $fflush();
    end
endmodule
