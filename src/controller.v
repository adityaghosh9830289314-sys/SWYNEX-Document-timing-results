`timescale 1ns/1ps
// Combinational controller. reset: active high, overrides enable. No clock.
module controller(input wire reset, input wire enable,
                  input wire input_a, input wire input_b, output wire y);
  assign y = ~reset & enable & input_a & input_b;
endmodule
