// SPDX-License-Identifier: Apache-2.0
// Digital-only receiver stimulus to exercise channel order and protocol.
// This harness is excluded from synthesis and from both physical streams.
`timescale 1ns/1ps
module tb;
    reg clk=0, rst_n=0, ena=0, pattern=0;
    reg [7:0] ui_in=0, uio_in=0;
    wire [7:0] uo_out,uio_out,uio_oe;
    wire [20:0] bank_en;
    wire [999:0] sense_n;
    wire excite;
    genvar i;
    for (i=0;i<1000;i=i+1) begin: fixture
        assign sense_n[i]=~(bank_en[i/48] && (excite ^ (pattern && ((i*13+i/7)%29<12))));
    end
    omega_core dut(.*);
    reg [8*192-1:0] name;
    reg [15:0] cmd;
    reg [7:0] mask, expect_out;
    integer f,count=0,num,delay_cycles,latency,ticks=0;
    task tick;
        begin
            #500; clk=1;
            #500; clk=0;
            ticks=ticks+1;
            if ((uio_oe!==0)||(uio_out!==0)) $fatal(1,"Output enables");
            if ((bank_en & (bank_en - 1))!==0) $fatal(1,"Simultaneous enables");
            if ((uo_out[2:1]===3)||(^uo_out===1'bx)) $fatal(1,"X or reserved result %b, packet %0d",uo_out,count);
        end
    endtask
    initial begin
        if (!$value$plusargs("vectors=%s",name)) $fatal(1,"+vectors required");
        f=$fopen(name,"r");
        if (f==0) $fatal(1,"missing vectors");
        while (!$feof(f)) begin
            num=$fscanf(f,"%h %h %h %h %h %h %d\n",rst_n,ena,pattern,cmd,mask,expect_out,delay_cycles);
            if (num!=7) $fatal(1,"Bad test file");
            count=count+1; {uio_in,ui_in}=cmd; tick();
            latency=0;
            // A hostile input while not ready must have no effect.
            {uio_in,ui_in}=16'hffff;
            while (!uo_out[0] && latency<=delay_cycles) begin tick(); latency=latency+1; end
            if ((uo_out & mask)!==expect_out || latency!=delay_cycles) begin
                $display("packet %0d cmd %04h actual %02h mask %02h expected %02h cycles %0d expected %0d",
                         count,cmd,uo_out,mask,expect_out,latency,delay_cycles);
                $fatal(1,"Result, protocol or latency");
            end
        end
        $display("PASS packets=%0d cycles=%0d",count,ticks);
        $finish;
    end
endmodule
