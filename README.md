# Task 04: Document timing and results (synthetic practice data)

## Run
Needs Icarus Verilog 12 and Python 3 (`pip install matplotlib reportlab`).

    python3 run.py                      # add --name "Your Name" to put your name on the report

## Files
- `data/practice-data.csv`, `data/data-dictionary.csv`: original inputs, unchanged
- `data/synthetic-*.csv`: synthetic negative test inputs (generated)
- `src/controller.v`, `src/tb_controller.v`: design and testbench
- `results/simulation-report.pdf`: main deliverable
- `results/validation-results.csv`: filled validation template
- `results/*.log`, `*.vcd`, `waveform.png`: evidence

## Workflow
CSV, input checks, vector file, Verilog simulation, logs and VCD, waveform and report.

## Changes from the supplied material
No values in the supplied data were changed. No preceding task output was available, so the
logic was reconstructed from the data. Added extra cases T02b (empty file) and T04 (checker self-test).

## Assumptions and limitations
Combinational logic, active-high reset, 10 ns per vector, sampling at 5 ns. Functional RTL
simulation only: no synthesis, timing analysis or physical signoff. See report sections 3 and 7.
