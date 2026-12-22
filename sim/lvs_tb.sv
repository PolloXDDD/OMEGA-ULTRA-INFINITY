// GDS-extracted gate-level simulation. No external sensor stimulus.
`timescale 1ns/1ps
module extracted_test;
    reg clk=0, rst_n=0, ena=0;
    reg [7:0] ui_in=0,uio_in=0;
    wire [7:0] uo_out,uio_out,uio_oe;
    omega_from_gds dut(.*);
    integer f=32'h80000000;
    integer n;
    reg [15:0] word_in;
    initial forever begin
        n=$fscanf(f,"%d %d %h",rst_n,ena,word_in);
        if (n!=3) $finish;
        {uio_in,ui_in}=word_in;
        #500; clk=1; #500; clk=0;
        if (uio_oe!==0 || uio_out!==0 || (^uo_out===1'bx) || (^dut.en_probe===1'bx) ||
            (^dut.rx_probe===1'bx) || (dut.step_probe!==uo_out[6]))
            $fatal(1,"unknown signals, unexpected drive or enabled external output");
        $display("%02x %06x %0250x",uo_out,dut.en_probe,dut.rx_probe);
        $fflush();
    end
endmodule
