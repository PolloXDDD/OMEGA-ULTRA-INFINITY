// Copyright 2026 PolloXDDD. SPDX-License-Identifier: Apache-2.0
// Digital half of OMEGA ULTRA INFINITY. sense_n, bank_en and excite are
// buried at the physical interface to the custom SG13G2 front end.
`default_nettype none
module omega_core (
    input wire [7:0] ui_in, uio_in,
    output wire [7:0] uo_out, uio_out, uio_oe,
    input wire ena, clk, rst_n,
    input wire [999:0] sense_n,
    output reg [20:0] bank_en,
    output reg excite
);
    localparam [2:0] IDLE=0, ARM=1, WAIT_RX=2, CAPTURE=3, STORE=4, STREAM=5, RUN=6;
    localparam [2:0] DRIVE=0, SHIFT=1, SAMPLE=2, COPY=3, READ_BIT=4, BEGIN_CKT=5,
                     TOKEN=6, FINISH=7;
    localparam [1:0] UNKNOWN=0, SAT=1, UNSAT=2;
    localparam [11:0] ZERO=12'h800, ONE=12'h801, INV=12'h802, DUP=12'h803,
                      AND2=12'h804, OR2=12'h805, XOR2=12'h806, NAND2=12'h807;
    reg [2:0] state;
    reg [1:0] result;
    reg done, fault, read_data;
    wire [2:0] command=uio_in[6:4];
    wire [11:0] word_in={uio_in[3:0],ui_in};
    wire acquiring=state==ARM || state==WAIT_RX || state==CAPTURE;
    wire ready=state==IDLE || state==STORE || state==STREAM;
    wire accept=ready && uio_in[7];
    assign uo_out={acquiring,excite,read_data,fault,done,result,ready};
    assign uio_oe=8'b0;
    assign uio_out=8'b0;

    // Data RAMs are guarded by validity flags. No power-up value is assumed.
    reg [999:0] page0, page1;
    (* async_reg="true" *) reg [999:0] sense_ff;
    reg valid0, valid1;
    reg [6:0] byte_count;
    reg baseline, pulse, mix;
    reg [3:0] wait_code, wait_left;
    reg [4:0] bank;
    wire sample_start=accept && state==IDLE && command==SAMPLE &&
                      word_in[11:6]==0 && (!word_in[0] || valid0);
    // One cycle between the sampling flop and the page storage flop.
    // The physical NAND outputs go low when an enabled sensor reads high.
    always @(posedge clk) sense_ff <= sense_n;
    genvar g;
    generate for (g=0;g<21;g=g+1) begin: samples
        localparam integer LO=g*48;
        localparam integer LEN=(g==20)?40:48;
        wire [999:0] shifted={ui_in,page0[999:8]};
        always @(posedge clk) begin
            if (state==CAPTURE && bank==g)
                page0[LO+:LEN] <= (~sense_ff[LO+:LEN]) ^ ({LEN{mix}} & page0[LO+:LEN]);
            else if (accept && state==IDLE && command==SHIFT && word_in[11:8]==0)
                page0[LO+:LEN] <= shifted[LO+:LEN];
        end
    end endgenerate
    always @(posedge clk)
        if (accept && state==IDLE && command==COPY && valid0 && word_in==0)
            page1 <= page0;

    // A bounded replay buffer is used only for internally exhaustive searches.
    // One shared evaluation engine handles both stored and streaming programs.
    reg [11:0] tape[0:63];
    reg [6:0] length, pc;
    reg [10:0] nvars;
    reg [11:0] trial, last_trial;
    reg [31:0] stack, scratch, written;
    reg [5:0] depth;
    wire [11:0] op=state==RUN ? tape[pc[5:0]] : word_in;
    wire [10:0] index=op[10:0];
    wire [2047:0] candidates={48'b0,page1,page0[999:12],page0[11:0]^trial};
    wire value=candidates[index];
    wire push_var=op<12'd2000 && index<nvars;
    wire reg_save=op[11:5]==7'h48;  // 900..91f, pop
    wire reg_read=op[11:5]==7'h49;  // 920..93f, push
    wire [4:0] addr=op[4:0];
    wire binary_op=op>=AND2 && op<=NAND2;
    wire [1:0] operands=stack[1:0];
    wire binary_value=op==AND2 ? (&operands) :
                      op==OR2  ? (|operands) :
                      op==XOR2 ? (^operands) : ~(&operands);
    wire push_value=push_var ? value : op==DUP ? stack[0] :
                    reg_read ? scratch[addr] : (op==ONE);
    wire pushing=push_var || op==ZERO || op==ONE || op==DUP || reg_read;
    wire illegal=(pushing && depth==32) || (reg_read && !written[addr]) ||
                 ((op==INV || op==DUP || reg_save) && depth==0) ||
                 (binary_op && depth<2) || !(pushing || op==INV || binary_op || reg_save);
    wire eval_step=(state==RUN && pc<length) ||
                   (state==STREAM && accept && command==TOKEN);
    wire [12:0] trial_limit=(13'd1 << word_in[3:0])-13'd1;
    always @(posedge clk)
        if (state==STORE && accept && command==TOKEN && length<64)
            tape[length[5:0]] <= word_in;

    task automatic reject;
        begin
            state<=IDLE; done<=1; result<=UNKNOWN; fault<=1;
            trial<=0; bank_en<=0;
        end
    endtask
    always @(posedge clk) begin
        if (!rst_n || !ena) begin
            state<=IDLE; result<=UNKNOWN; done<=0; fault<=0; read_data<=0;
            baseline<=0; excite<=0; bank_en<=0; bank<=0; byte_count<=0;
            valid0<=0; valid1<=0; length<=0; pc<=0; depth<=0; written<=0;
            trial<=0; last_trial<=0; nvars<=0; mix<=0; pulse<=0; wait_code<=0; wait_left<=0;
        end else if (eval_step) begin
            if (illegal) reject();
            else begin
                if (state==RUN) pc<=pc+1'b1;
                if (pushing) begin
                    stack<={stack[30:0],push_value}; depth<=depth+1'b1;
                end else if (op==INV) stack[0]<=~stack[0];
                else if (reg_save) begin
                    scratch[addr]<=stack[0]; written[addr]<=1;
                    stack<={1'b0,stack[31:1]}; depth<=depth-1'b1;
                end else begin
                    stack<={1'b0,stack[31:2],binary_value}; depth<=depth-1'b1;
                end
            end
        end else case (state)
            IDLE: if (accept) begin
                if (command!=READ_BIT) begin
                    trial<=0; done<=0; fault<=0; result<=UNKNOWN; read_data<=0;
                end
                case (command)
                    DRIVE: if (word_in>1) reject();
                        else begin baseline<=ui_in[0]; excite<=ui_in[0]; byte_count<=0; end
                    SHIFT: if (word_in[11:8]!=0) reject();
                        else begin
                            valid0<=byte_count==124;
                            byte_count<=byte_count==124 ? 0 : byte_count+1'b1;
                        end
                    SAMPLE: if (!sample_start) reject();
                        else begin
                            state<=ARM; bank_en<=1; bank<=0; mix<=ui_in[0]; pulse<=ui_in[1];
                            wait_code<=ui_in[5:2]; byte_count<=0; valid0<=0;
                        end
                    COPY: if (!valid0 || word_in!=0) reject(); else valid1<=1;
                    READ_BIT: if (word_in>=2000 || (index<1000 ? !valid0 : !valid1)) begin
                            read_data<=0; reject();
                        end else read_data<=value;
                    BEGIN_CKT: if (word_in[10:0]>2000 || (word_in[11] && word_in[10:0]>12)
                                || (word_in[10:0]!=0 && !valid0) ||
                                   (word_in[10:0]>1000 && !valid1)) reject();
                        else begin
                            nvars<=word_in[10:0]; last_trial<=trial_limit[11:0];
                            length<=0; pc<=0; written<=0; depth<=0;
                            state<=word_in[11] ? STORE : STREAM;
                        end
                    default: reject();
                endcase
            end
            ARM: begin
                excite<=baseline^pulse; wait_left<=wait_code; state<=WAIT_RX;
            end
            WAIT_RX: if (wait_left==0) begin
                    state<=CAPTURE; excite<=baseline; bank_en<=0;
                end else wait_left<=wait_left-1'b1;
            CAPTURE: if (bank==20) begin state<=IDLE; valid0<=1; end
                else begin bank<=bank+1'b1; bank_en<=21'b10 << bank; state<=ARM; end
            STORE: if (accept) begin
                if (command==TOKEN && length<64) length<=length+1'b1;
                else if (command==FINISH && word_in==0 && length!=0) state<=RUN;
                else reject();
            end
            STREAM: if (accept) begin
                if (command==FINISH && word_in==0 && depth==1) begin
                    result<=stack[0] ? SAT : UNKNOWN; done<=1; state<=IDLE;
                end else reject();
            end
            RUN: begin   // Here pc == length, after the last token.
                if (depth!=1) reject();
                else if (stack[0]) begin state<=IDLE; result<=SAT; done<=1; end
                else if (trial==last_trial) begin state<=IDLE; result<=UNSAT; done<=1; end
                else begin trial<=trial+1'b1; pc<=0; depth<=0; written<=0; end
            end
            default: reject();
        endcase
    end
endmodule
`default_nettype wire
