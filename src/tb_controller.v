`timescale 1ns/1ps
// Applies one vector per 10 ns and samples the output 5 ns after it is applied.
module tb_controller;
  reg reset, enable, input_a, input_b, exp_y;
  wire y;
  reg [4:0] vec [0:255];           // {reset, enable, a, b, expected}
  integer i, n, fails;
  reg [1023:0] vfile, vcd;
  controller dut(.reset(reset), .enable(enable), .input_a(input_a), .input_b(input_b), .y(y));
  initial begin
    if (!$value$plusargs("VEC=%s", vfile) || !$value$plusargs("N=%d", n) ||
        !$value$plusargs("VCD=%s", vcd)) begin $display("missing arguments"); $finish; end
    $readmemb(vfile, vec, 0, n-1);
    $dumpfile(vcd); $dumpvars(0, tb_controller);
    fails = 0;
    for (i = 0; i < n; i = i + 1) begin
      {reset, enable, input_a, input_b, exp_y} = vec[i];
      #5;
      if (y !== exp_y) fails = fails + 1;
      $display("ROW %0d t=%0t reset=%b enable=%b a=%b b=%b expected=%b observed=%b %s",
        i+1, $time, reset, enable, input_a, input_b, exp_y, y, (y === exp_y) ? "PASS" : "FAIL");
      #5;
    end
    $display("SUMMARY total=%0d fail=%0d", n, fails);
    $finish;
  end
endmodule
