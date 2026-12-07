"""Reconstruct reported results from archived observations. No simulator is called."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"analysis"))
from add_pacing import interval,read_csv


def tables():
    folder=ROOT/"comparison"
    grid=read_csv(folder/"opportunity_grid.csv")
    seven=read_csv(folder/"seven_design_points.csv")
    assert len(grid)==6480 and len(seven)==840
    assert all(float(r["g_perfect_pred_m"])<=float(r["g_joint_m"])+1e-9 and
               float(r["g_joint_m"])<=float(r["g_radar_m"])+1e-9 for r in grid)
    opportunities={k:sum(int(r[k]) for r in seven) for k in ("rescue_possible","oracle_rescue_possible")}
    assert opportunities==dict(rescue_possible=48,oracle_rescue_possible=192)
    windows={}
    for temp in ("340","360"):
        vals=[r for r in grid if (r["radar_scale"],r["radar_age_s"],r["radio_age_s"],r["order"],r["follower_speed"],r["predecessor_speed"],r["temperature_C"])==("1","0.5","0.1","2","22","22",temp)]
        assert len(vals)==1
        windows[temp]=[float(vals[0][k]) for k in ("g_joint_m","g_radar_m")]
    fleet=read_csv(folder/"fleet_adjacent.csv");fleet_summary={}
    for size in (20,40):
        tail=[float(r["tail_lead"]) for r in fleet if int(r["n"])==size and r["correction"]=="1" and int(r["follower"])==size-1]
        assert len(tail)==4
        fleet_summary[size]=[min(tail),max(tail)]
    route=read_csv(folder/"route24.csv")
    seeds=sorted({int(r["seed"]) for r in route})
    lookup={(r["method"],int(r["seed"])):r for r in route}
    assert len(seeds)==6 and len(lookup)==len(route)==24
    leo={}
    for comparator in ("regional","periodic","outage"):
        for metric in ("coop","wait"):
            values=[float(lookup["relevant",s][metric])-float(lookup[comparator,s][metric]) for s in seeds]
            leo[f"relevance_minus_{comparator}_{metric}"]=interval(values)
    sensitivity=read_csv(folder/"mismatch_grid.csv")
    failed=sum(r["false_safe"]=="True" for r in sensitivity)
    assert len(sensitivity)==3024 and failed==717
    earlier=[r for r in read_csv(folder/"native_runs.csv") if r["group"] in ("test","stress","focused","fleet")]
    h32=read_csv(folder/"native_75s_source.csv")
    n80=read_csv(ROOT/"evidence/native80.csv")
    coverage={}
    for key,rr in [("held_out",earlier),("heartbeat_75s",h32),("five_services_75s",n80)]:
        coverage[key]=dict(runs=len(rr),follower_ticks=sum(int(r["ticks"]) for r in rr),
            screened_branches=sum(int(r["branches"]) for r in rr),min_actual_clearance_m=min(float(r["floor_min"]) for r in rr),
            min_branch_clearance_m=min(float(r["branch_min"]) for r in rr))
    assert [(v["runs"],v["follower_ticks"],v["screened_branches"]) for v in coverage.values()]==[(224,837600,831191),(32,168000,166285),(80,420000,415608)]
    return dict(grid_points=len(grid),design_conditions=len(seven),design_opportunities=opportunities,
                nominal_spacing_endpoints_m=windows,fixed_heartbeat_incremental_speed_RMS_ratio=fleet_summary,
                historical_cross_tile_paired=leo,physical_grid_starts=len(sensitivity),buffer_crossings=failed,
                conditional_grid_starts=sum(r["in_design"]=="True" for r in sensitivity),native_cohorts=coverage)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=ROOT/"results")
    args=p.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    with (ROOT/"SHA256SUMS.csv").open(encoding="utf8",newline="") as f:
        for r in csv.DictReader(f):
            assert hashlib.sha256((ROOT/r["file"]).read_bytes()).hexdigest()==r["sha256"],r["file"]
    for script in ("add_pacing.py","report_controls.py","plot_results.py"):
        subprocess.run([sys.executable,str(ROOT/"analysis"/script),"--out",str(out)],check=True)
    (out/"study_summary.json").write_text(json.dumps(tables(),indent=2)+"\n",encoding="utf8")
    print("Tables, paired comparisons and figures written to",out)


if __name__=="__main__":
    main()
