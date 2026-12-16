// 状态机 testbench 模板：正常转移链 + 单拍脉冲 + **非法态注入回收**
// 与 tb_counter/tb_fifo 同一个套路：断言驱动，打印 PASS 才算过。
// 非法态用 force 注入（仿真专用），综合后这些编码会被综合器落到 default 分支——
// 不注入就等于没验过这段保护逻辑。
`timescale 1ns/1ps
module tb_fsm;
    localparam S_IDLE = 2'd0, S_RUN = 2'd1, S_DONE = 2'd2;

    reg clk = 0, rst_n = 0, start = 0;
    wire busy, done;
    wire [1:0] state;

    always #5 clk = ~clk;

    fsm #(.N(3)) dut (.clk(clk), .rst_n(rst_n), .start(start),
                      .busy(busy), .done(done), .state(state));

    integer errs = 0;
    integer guard = 0;

    task expect_state(input [1:0] want, input [127:0] tag);
        begin
            if (state !== want) begin
                $display("FAIL: %0s state=%0d expect=%0d", tag, state, want);
                errs = errs + 1;
            end
        end
    endtask

    initial begin
        // 1) 复位期：状态与输出必须干净
        @(negedge clk);
        expect_state(S_IDLE, "复位期");
        if (busy !== 1'b0 || done !== 1'b0) begin
            $display("FAIL: 复位期 busy/done 非零 busy=%b done=%b", busy, done);
            errs = errs + 1;
        end
        repeat (2) @(negedge clk);
        rst_n = 1;

        // 2) start 单拍 → 下一拍进 RUN 且 busy=1
        start = 1;
        @(negedge clk);
        start = 0;
        @(negedge clk);
        expect_state(S_RUN, "start 后");
        if (busy !== 1'b1) begin $display("FAIL: RUN 态 busy 应为 1"); errs = errs + 1; end

        // 3) 等 done，检查单拍脉冲 + 自动回 IDLE
        guard = 0;
        while (done !== 1'b1 && guard < 20) begin
            @(negedge clk);
            guard = guard + 1;
        end
        if (done !== 1'b1) begin
            $display("FAIL: N 拍内未见 done（状态机卡住）state=%0d", state);
            errs = errs + 1;
        end else begin
            expect_state(S_DONE, "done 拍");
            @(negedge clk);
            if (done !== 1'b0) begin
                $display("FAIL: done 不是单拍脉冲（已持续 2 拍以上）");
                errs = errs + 1;
            end
            expect_state(S_IDLE, "done 后回落");
            if (busy !== 1'b0) begin $display("FAIL: 回 IDLE 后 busy 未清"); errs = errs + 1; end
        end

        // 4) 非法态注入：3 个未用编码必须全部回收
        force dut.state = 2'b11;
        @(negedge clk);
        release dut.state;
        @(negedge clk);
        expect_state(S_IDLE, "非法态 2'b11 回收");
        if (busy !== 1'b0 || done !== 1'b0) begin
            $display("FAIL: 非法态回收后 busy/done 未清");
            errs = errs + 1;
        end

        // 5) 回收后仍能正常启动（不能一次非法就锁死）
        start = 1;
        @(negedge clk);
        start = 0;
        @(negedge clk);
        expect_state(S_RUN, "非法态回收后再启动");

        if (errs == 0)
            $display("PASS: fsm 转移链/单拍 done/非法态回收 全过");
        else
            $display("FAIL: 共 %0d 处不符", errs);
        $finish;
    end

    initial begin #100_000; $display("FAIL: timeout"); $finish; end
    initial begin $dumpfile("tb_fsm.vcd"); $dumpvars(0, tb_fsm); end
endmodule
