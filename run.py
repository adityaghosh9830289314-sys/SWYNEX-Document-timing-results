#!/usr/bin/env python3
"""Run all validation cases and build the report. Usage: python3 run.py [--name "Your Name"]"""
import argparse, csv, subprocess, re
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import *

ap = argparse.ArgumentParser(); ap.add_argument("--name", default=""); args = ap.parse_args()
ROOT = Path(__file__).parent; import os; os.chdir(ROOT)
FIELDS = ["case_id","reset","enable","input_a","input_b","expected_output"]
R = Path("results"); D = Path("data"); R.mkdir(exist_ok=True)

def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(FIELDS); w.writerows([[r[k] for k in FIELDS] for r in rows])

def load(path):
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != FIELDS: return [], [f"header mismatch: {rd.fieldnames}"]
        rows = list(rd)
    errs = [] if rows else ["file has no data rows"]
    for n, r in enumerate(rows, 2):
        for k in FIELDS:
            v = (r[k] or "").strip()
            if not v: errs.append(f"line {n}: {k} is missing")
            elif k != "case_id" and v not in ("0","1"): errs.append(f"line {n}: {k}={v!r} is not 0 or 1")
    return rows, errs

subprocess.run("iverilog -g2012 -Wall -o results/sim.vvp src/controller.v src/tb_controller.v", shell=True, check=True)

def run(name, path):
    rows, errs = load(path)
    log = R / f"{name}.log"
    if errs:
        log.write_text(f"INPUT {path}\n" + "".join(f"REJECTED: {e}\n" for e in errs) + "Simulation not run.\n")
        return {"rejected": True, "errs": errs}
    vec = R / f"{name}.vec"
    vec.write_text("".join("".join(r[k].strip() for k in FIELDS[1:]) + "\n" for r in rows))
    out = subprocess.run(["vvp","results/sim.vvp",f"+VEC={vec}",f"+N={len(rows)}",f"+VCD=results/{name}.vcd"],
                         capture_output=True, text=True, check=True).stdout
    log.write_text(f"INPUT {path}\n{out}")
    m = re.search(r"SUMMARY total=(\d+) fail=(\d+)", out)
    return {"rejected": False, "total": int(m[1]), "fail": int(m[2]), "rows": rows, "out": out}

# Clearly labeled synthetic negative inputs
base, _ = load(D/"practice-data.csv")
def mod(i, **kw): return dict(base[i], **kw)
write(D/"synthetic-missing.csv", [mod(7, input_b="")])
write(D/"synthetic-empty.csv", [])
write(D/"synthetic-nonbinary.csv", [mod(7, input_a="2")])
write(D/"synthetic-wrong-expected.csv", [mod(8, case_id="SYN1", expected_output="1")])

n = run("T01_normal", D/"practice-data.csv")
m = run("T02a_missing", D/"synthetic-missing.csv")
e = run("T02b_empty", D/"synthetic-empty.csv")
c = run("T03_nonbinary", D/"synthetic-nonbinary.csv")
w = run("T04_wrong_expected", D/"synthetic-wrong-expected.csv")

def rej(x): return "Rejected: " + "; ".join(x["errs"]) if x["rejected"] else f"Simulated, {x['fail']} failures"
cases = [
 ["T01","Normal input (16 supplied rows)","16 rows, 0 mismatches", f"{n['total']} rows, {n['fail']} mismatches", n["total"]==16 and n["fail"]==0, "results/T01_normal.log"],
 ["T02","Missing input_b","Rejected; value not filled in", rej(m), m["rejected"], "results/T02a_missing.log"],
 ["T02b","Empty file (header only)","Rejected", rej(e), e["rejected"], "results/T02b_empty.log"],
 ["T03","Constraint violation: input_a=2","Rejected as non-binary", rej(c), c["rejected"], "results/T03_nonbinary.log"],
 ["T04","Checker self-test: deliberately wrong expected value","1 mismatch reported", f"{w.get('fail')} mismatch reported", w.get("fail")==1, "results/T04_wrong_expected.log"],
]
with open(R/"validation-results.csv","w",newline="") as f:
    wr = csv.writer(f); wr.writerow("test_id,test_case,expected,observed,pass_fail,evidence".split(","))
    wr.writerows([[a,b,x,y,"PASS" if ok else "FAIL",ev] for a,b,x,y,ok,ev in cases])

# Waveform drawn from the simulator's VCD
def read_vcd(p):
    ids, ch, t, scale = {}, {}, 0, 1
    text = Path(p).read_text()
    unit = re.search(r"\$timescale\s+1(\w+)", text)[1]; scale = {"ns":1,"ps":0.001}[unit]
    for line in text.splitlines():
        s = line.split()
        if not s: continue
        if s[0]=="$var" and s[4] in ("reset","enable","input_a","input_b","y","exp_y"):
            ids.setdefault(s[3], s[4]); ch.setdefault(s[4], [])
        elif line[0]=="#": t = int(line[1:])*scale
        elif line[0] in "01" and line[1:] in ids:
            name = ids[line[1:]]; ch[name].append((t, int(line[0])))
    return ch
ch = read_vcd(R/"T01_normal.vcd")
names = ["reset","enable","input_a","input_b","y","exp_y"]
fig, axs = plt.subplots(len(names),1,figsize=(10,6),sharex=True)
for ax,s in zip(axs,names):
    pts = ch[s]; xs=[p[0] for p in pts]+[160]; ys=[p[1] for p in pts]+[pts[-1][1]]
    ax.step(xs,ys,where="post"); ax.set_ylim(-.2,1.2); ax.set_yticks([0,1])
    ax.set_ylabel(s,rotation=0,ha="right",va="center"); ax.set_xlim(0,160)
    for k in range(16): ax.axvline(k*10+5,color="gray",lw=.5,ls=":")
axs[0].set_title("T01 waveform (dotted lines: sample points)")
axs[-1].set_xticks(range(0,161,10)); axs[-1].set_xlabel("time (ns)")
plt.tight_layout(); plt.savefig(R/"waveform.png",dpi=160); plt.close()

S = getSampleStyleSheet(); cell = S["BodyText"].clone("c"); cell.fontSize=8; cell.leading=10
def P(t, s="BodyText"): return Paragraph(t, S[s])
def table(data, widths):
    t = Table([[Paragraph(str(x),cell) for x in r] for r in data], colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.5,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dce6f5")),("VALIGN",(0,0),(-1,-1),"TOP")]))
    return t
ver = subprocess.run(["iverilog","-V"],capture_output=True,text=True).stdout.splitlines()[0]
story = [P("Task 04: Simulation Report","Title"), P("Document timing and results. Simulated digital controller; all data is synthetic practice data.")]
if args.name: story.append(P(f"Submitted by: {args.name}"))
story += [P("1. Design and baseline","Heading2"),
 P("No preceding task output was available, so a small baseline was reconstructed from the 16 supplied rows: <b>y = (NOT reset) AND enable AND input_a AND input_b</b>. The data is consistent with this rule; it is not an independent specification."),
 P("2. Setup and workflow","Heading2"),
 P(f"Tools: {ver}; Python 3 with matplotlib and reportlab. Command: python3 run.py"),
 P("Flow: practice-data.csv, input checks, vector file, RTL simulation, log and VCD, waveform, validation table, this report. Missing or non-binary values are rejected and never replaced."),
 P("3. Timing assumptions","Heading2"),
 table([["Item","Assumption"],["Logic type","Combinational; no clock, flip-flops or stored state"],["Reset","Active high; takes effect with no clock edge"],["Time unit / precision","1 ns / 1 ps"],["Vector period","10 ns (testbench choice, not a frequency rating)"],["Input changes","All inputs of a row change together at t = 0, 10, ... 150 ns"],["Sample point","5 ns after inputs are applied (t = 5, 15, ... 155 ns)"],["Gate delay","Zero (RTL simulation); output updates in the same time step"]],[130,390]),
 P("4. Waveforms","Heading2"), Image(str(R/"waveform.png"),width=520,height=312),
 P("y is high only from 70 to 80 ns (row T08: reset=0, enable=1, a=1, b=1). With the same a, b and enable at 150 to 160 ns (T16), reset=1 holds y low. y matches exp_y at all 16 sample points." if n["fail"]==0 else "Mismatches were observed; see the log."),
 PageBreak(), P("5. Row results","Heading2")]
rows = [["Row","Time (ns)","reset","enable","a","b","Expected","Observed","Result"]]
for i,line in enumerate([l for l in n["out"].splitlines() if l.startswith("ROW")]):
    v = dict(re.findall(r"(\w+)=(\S+)", line))
    rows.append([base[i]["case_id"], 5+10*i, v["reset"],v["enable"],v["a"],v["b"],v["expected"],v["observed"],line.split()[-1]])
story += [table(rows,[40,60,45,50,35,35,60,60,50]), P("6. Validation cases","Heading2"),
 table([["ID","Case","Expected","Observed","Result","Evidence"]]+[[a,b,x,y,"PASS" if ok else "FAIL",ev] for a,b,x,y,ok,ev in cases],[30,100,85,135,40,130]),
 P("For T04, the simulator prints FAIL on purpose; the test passes because the checker caught the wrong value."),
 P("7. Limitations","Heading2"),
 P("This is functional RTL simulation only. No synthesis, static timing analysis, gate-level or SDF simulation, or physical signoff was done. No propagation delay, setup/hold time, maximum frequency, glitch behavior, area or power is claimed. Unknown (X/Z) inputs were not simulated. The 16 rows cover every binary input combination, but the expected values come from the supplied practice file.")]
SimpleDocTemplate(str(R/"simulation-report.pdf"),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=36,bottomMargin=36).build(story)
for a,b,x,y,ok,ev in cases: print(a, "PASS" if ok else "FAIL", y)
