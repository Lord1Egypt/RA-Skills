// uart_tx 独立 testbench：只验发送端，不依赖 uart_rx
//
// 为什么需要它：tb_uart.v 是回环测试（tx→rx），失败时分不清是发送端错还是接收端错。
// 本 tb 直接对 tx 引脚逐位采样，把「起始位/位序/位宽/停止位/busy」分开断言。
//
// 采样基准：以 start 被 DUT 采样（posedge）那一刻为 t0，之后在每个位的**中点**采样。
// 不用 @(negedge tx) 做基准——start 置位后 tx 在同一个 posedge 就拉低了，
// 再去等下降沿会错过这一帧，一直等到下一帧（或超时）。
`timescale 1ns/1ps
module tb_uart_tx;

    localparam CLK_HZ = 1_000_000;
    localparam BAUD   = 100_000;
    localparam CLK_NS = 1_000_000_000 / CLK_HZ;   // 10 ns
    localparam BIT_NS = 1_000_000_000 / BAUD;     // 100 ns

    reg        clk   = 0;
    reg        rst_n = 0;
    reg        start = 0;
    reg  [7:0] data  = 0;
    wire       tx;
    wire       busy;

    integer errors = 0;
    integer i;
    reg [7:0] got;
    real      t0;

    uart_tx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) dut (
        .clk(clk), .rst_n(rst_n), .start(start), .data(data),
        .tx(tx), .busy(busy)
    );

    always #(CLK_NS/2) clk = ~clk;

    // 超时看门狗：一帧 10 bit = 1000ns，7 帧留 20 倍余量
    initial begin
        #(BIT_NS * 200);
        $display("FAIL: simulation timeout (no complete frame on tx)");
        $finish;
    end

    // 注意：iverilog 的 %0s 传中文会乱码，消息一律用 ASCII
    task chk(input cond, input [511:0] msg);
        begin
            if (!cond) begin
                errors = errors + 1;
                $display("FAIL: %0s", msg);
            end
        end
    endtask

    task send_and_check(input [7:0] d);
        begin
            chk(busy == 1'b0, "busy must be 0 before start");
            chk(tx   == 1'b1, "tx must idle high");

            @(negedge clk);
            start <= 1'b1; data <= d;
            @(posedge clk);            // DUT samples start here; start bit begins at this edge
            t0 = $realtime;            // $realtime 以 timescale 单位(ns)计的实数
            start <= 1'b0;             // 非阻塞：本沿 DUT 仍采到 1，下一沿采到 0

            #(BIT_NS/2);               // middle of start bit（延时以 timescale 单位 ns 计）
            chk(tx == 1'b0, "start bit must be low");
            chk(busy == 1'b1, "busy must be 1 while sending");

            for (i = 0; i < 8; i = i + 1) begin
                #(BIT_NS);
                got[i] = tx;           // i-th data bit, LSB first
            end

            #(BIT_NS);                 // middle of stop bit
            chk(tx == 1'b1, "stop bit must be high");
            chk(got == d, "data bits mismatch (bit order or bit width)");
            // 帧长 = 9.5 bit；用容差比实数，避免浮点相等陷阱
            if (($realtime - t0) > (BIT_NS * 19 / 2) + 0.001 ||
                ($realtime - t0) < (BIT_NS * 19 / 2) - 0.001) begin
                chk(0, "frame length is not 9.5 bit");
                $display("  frame=%0.1f ns expect=%0d ns", $realtime - t0, BIT_NS * 19 / 2);
            end

            @(negedge clk);
            chk(busy == 1'b0, "busy must return to 0");
            chk(tx   == 1'b1, "tx must return to idle high");

            if (got != d) $display("  sent=%02h got=%02h", d, got);
        end
    endtask

    initial begin
        $dumpfile("tb_uart_tx.vcd");
        $dumpvars(0, tb_uart_tx);

        repeat (4) @(posedge clk);
        rst_n = 1;
        repeat (2) @(posedge clk);

        $display("=== uart_tx single-ended bit check ===");

        send_and_check(8'hA5);   // 1010_0101: alternating, exposes bit-order errors
        send_and_check(8'h00);   // all zero: start bit merges with data bits
        send_and_check(8'hFF);   // all one: only the start bit is low
        send_and_check(8'h01);   // LSB only: proves LSB goes out first
        send_and_check(8'h80);   // MSB only: proves MSB does not go out first

        // back-to-back: busy release allows an immediate next frame
        send_and_check(8'h3C);
        send_and_check(8'hC3);

        if (errors == 0) $display("PASS: all uart_tx assertions passed");
        else             $display("FAIL: %0d assertion(s) failed", errors);
        $finish;
    end

endmodule
