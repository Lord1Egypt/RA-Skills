// 参考实现（最小可综合）：三段式状态机 IDLE→RUN→DONE→IDLE
// 行为约定（换自己的 DUT 时对照）：
//   1) 低有效同步复位，复位当拍 state=IDLE、busy=0、done=0
//   2) start 单拍脉冲触发，下一拍进 RUN 且 busy=1
//   3) RUN 计满 N 拍进 DONE，DONE 只停留 1 拍：该拍 state=DONE 且 done=1，下一拍回 IDLE
//      done 由 state 组合译出（Moore 输出）→ 天然与 DONE 同拍、天然单拍
//   4) 非法态（本例 2'b11）一律回 IDLE 并清 busy/cnt —— 综合后未用编码会落到 default，
//      仿真若不注入非法态，这段逻辑等于没验过
`timescale 1ns/1ps
module fsm #(parameter N = 3) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       start,
    output reg        busy,
    output wire       done,
    output reg  [1:0] state
);
    localparam S_IDLE = 2'd0,
               S_RUN  = 2'd1,
               S_DONE = 2'd2;

    reg [3:0] cnt;

    assign done = (state == S_DONE);

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_IDLE;
            cnt   <= 4'd0;
            busy  <= 1'b0;
        end else begin
            case (state)
                S_IDLE: begin
                    busy <= 1'b0;
                    if (start) begin
                        state <= S_RUN;
                        cnt   <= 4'd0;
                        busy  <= 1'b1;
                    end
                end
                S_RUN: begin
                    if (cnt >= N - 1) begin
                        state <= S_DONE;
                        cnt   <= 4'd0;
                    end else begin
                        cnt <= cnt + 4'd1;
                    end
                end
                S_DONE: begin
                    busy  <= 1'b0;
                    state <= S_IDLE;
                end
                default: begin               // 非法态回收：综合后未用编码落这里
                    state <= S_IDLE;
                    busy  <= 1'b0;
                    cnt   <= 4'd0;
                end
            endcase
        end
    end
endmodule
