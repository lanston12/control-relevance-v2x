"""Paired native reporting outcomes and publication figures from stored run records."""
import argparse
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from add_pacing import ROOT, SEEDS, GROUPS, UNITS, interval, load_native, read_csv, write_csv

TEAL, BLUE, OCHRE = "#126e68", "#365777", "#b96532"
MARKS = ("o", "^", "s", "v")
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8.0,"pdf.fonttype":42,
                     "axes.spines.top":False,"axes.spines.right":False,"axes.axisbelow":True})


def export_plot(fig, path):
    fig.savefig(path.with_suffix(".pdf"),metadata={"CreationDate":None,"ModDate":None})
    plt.close(fig)


def comparisons(index):
    rows, stats = [], []
    for comp in ("paced", "periodic"):
        for group in GROUPS:
            arm=[index[group,"missing","hot",s] for s in SEEDS]
            base=[index[group,"missing",comp,s] for s in SEEDS]
            for metric,unit in UNITS.items():
                deltas=[]
                for s,a,b in zip(SEEDS,arm,base):
                    x,y=float(a[metric]),float(b[metric])
                    rows.append(dict(group=group,scene="missing",seed=s,arm="hot",comparator=comp,
                                     metric=metric,unit=unit,add_value=x,comparator_value=y,difference=x-y))
                    deltas.append(x-y)
                stats.append(dict(group=group,scene="missing",arm="hot",comparator=comp,metric=metric,
                                  unit=unit,add_ticks=sum(int(x["ticks"]) for x in arm),
                                  comparator_ticks=sum(int(x["ticks"]) for x in base),
                                  add_strict_total=sum(int(x["actual_rescue"]) for x in arm),
                                  comparator_strict_total=sum(int(x["actual_rescue"]) for x in base),
                                  **interval(deltas)))
    return rows,stats


def controls_plot(pairs,stats,out):
    fig,axes=plt.subplots(1,2,figsize=(7.25,2.50))
    rows=[("paced","credit1",0,"Periodic pacing, 1×"),("paced","credit3",1,"Periodic pacing, 3×"),
          ("periodic","credit1",2.45,"1.5-s heartbeat, 1×"),("periodic","credit3",3.45,"1.5-s heartbeat, 3×")]
    for i,(ax,metric,title,xlabel) in enumerate(zip(axes,("actual_rescue","bytes"),
            ("(a)  Strict recoveries","(b)  Attempted IP traffic"),("ADD minus comparator (ticks/run)","ADD minus comparator (B/s/link)"))):
        ax.axhspan(-.52,1.52,color="#edf5f3",linewidth=0)
        ax.axvline(0,color="#626d73",ls=(0,(3,2)),lw=.8)
        for comp,g,y,_ in rows:
            select=lambda r:(r["comparator"],r["group"],r["metric"])==(comp,g,metric)
            values=sorted((r for r in pairs if select(r)),key=lambda r:r["seed"])
            stat=next(r for r in stats if select(r))
            for entry,dy,m in zip(values,(-.24,-.08,.08,.24),MARKS):
                ax.plot(entry["difference"],y+dy,marker=m,ms=4.5,mec="#384552",mfc="white",mew=.8,ls="none",zorder=3)
            color=TEAL if comp=="paced" else BLUE
            ax.errorbar(stat["mean"],y,xerr=stat["halfwidth"],fmt="D",ms=4.3,capsize=2.8,
                        color=color,elinewidth=1.4,zorder=4)
        ax.set_yticks([r[2] for r in rows]);ax.set_yticklabels([r[3] for r in rows] if i==0 else [])
        ax.tick_params(axis="y",length=0,pad=4)
        ax.set_ylim(4,-.58);ax.set_title(title,loc="left",fontsize=9.8);ax.set_xlabel(xlabel)
        ax.grid(axis="x",alpha=.24);ax.spines["left"].set_visible(False)
    axes[0].set_xlim(-20,40);axes[0].set_xticks((-20,-10,0,10,20,30,40))
    axes[1].set_xlim(-11.4,3.2);axes[1].set_xticks((-10,-8,-6,-4,-2,0,2))
    handles=[Line2D([],[],ls="none",marker=m,mfc="white",mec="#384552",ms=4.3,label=str(s)) for m,s in zip(MARKS,SEEDS)]
    handles.append(Line2D([],[],color=TEAL,marker="D",ms=4,lw=1.2,label="Mean and 95% interval"))
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(.54,.005),ncol=5,handletextpad=.3,columnspacing=1.05,frameon=False,fontsize=7.8)
    fig.subplots_adjust(left=.194,right=.983,top=.89,bottom=.295,wspace=.18)
    export_plot(fig,out/"add_controls")


def earlier_runs(path):
    records=read_csv(path); output=[]
    for scene in ("ordinary","delayed","missing","independent","coincident"):
        group="test" if scene=="ordinary" else "stress"
        selected=[x for x in records if (x["group"],x["scene"],x["period"],x["correction"])==(group,scene,"15","1")]
        by={(r["method"],int(r["seed"])):r for r in selected if r["method"] in ("hot","periodic")}
        seeds=sorted(s for m,s in by if m=="hot")
        assert len(seeds)==(8 if scene=="ordinary" else 4)
        assert len(by)==len([r for r in selected if r["method"] in ("hot","periodic")])==2*len(seeds)
        for seed in seeds:
            h,b=[int(by[m,seed]["actual_rescue"]) for m in ("hot","periodic")]
            output.append(dict(group=group,scene=scene,seed=seed,add_strict=h,heartbeat_strict=b,difference=h-b))
    return output


def earlier_plot(records,out):
    fig,(a,b)=plt.subplots(1,2,figsize=(7.20,2.54))
    scenes=("ordinary","delayed","missing","independent","coincident")
    labs=("Ordinary","Delayed radar","Missing radar","Separate losses","Coincident losses")
    for y,scene in enumerate(scenes):
        rows=[r for r in records if r["scene"]==scene]
        for j,(k,color,label) in enumerate([("heartbeat_strict",BLUE,"1.5-s heartbeat"),("add_strict",TEAL,"ADD")]):
            a.barh(y+(.16 if j else -.16),mean(r[k] for r in rows),height=.27,color=color,label=label if y==0 else None)
        values=[r["difference"] for r in rows]; stat=interval(values)
        for j,v in enumerate(values):
            b.plot(v,y-.23+.46*j/(len(values)-1),"o",mfc="white",mec="#53616e",ms=3.3)
        b.errorbar(stat["mean"],y,xerr=stat["halfwidth"],fmt="D",color=OCHRE,ms=4,capsize=2.5)
    for ax,title in zip((a,b),("(a)  Full-guard recoveries","(b)  Paired recovery differences")):
        ax.set_yticks(list(range(5)));ax.set_yticklabels(labs);ax.set_ylim(4.55,-.55)
        ax.set_title(title,fontsize=9.5,loc="left");ax.tick_params(axis="y",length=0);ax.grid(axis="x",alpha=.22)
    a.set_xlabel("Strict recoveries per run");b.set_xlabel("ADD minus heartbeat (ticks/run)")
    a.legend(loc="upper right",frameon=False,fontsize=7.2);b.axvline(0,ls="--",lw=.8,color="#6a737b")
    fig.subplots_adjust(left=.151,right=.98,top=.89,bottom=.21,wspace=.64)
    export_plot(fig,out/"opportunity_rescue")


def ordinary_plot(source,out):
    rec=read_csv(source)
    def arm(m,p):
        rows=[r for r in rec if (r["method"],r["period"],r["correction"])==(m,str(p),"1")]
        d={int(r["seed"]):r for r in rows}; assert len(rows)==len(d)==8
        return d
    fig,(a,b)=plt.subplots(1,2,figsize=(7.16,2.95),gridspec_kw={"width_ratios":[1,1.2]})
    hot=arm("hot",15)
    arms=[arm("periodic",15),hot,arm("age",15)]
    for i,rows in enumerate(arms):
        data=list(rows.values())
        n=30*7
        public=88*140/n
        extra=mean(88*(int(r["state_sends"])-140)/n for r in data)
        reverse=mean(54*int(r["advice"])/n for r in data)
        parts=[(public,BLUE,"Public states"),(extra,"#48978c","Extra states"),(reverse,"#ca935c","Reverse advice")]
        height=0
        for val,col,lab in parts:
            a.bar(i,val,bottom=height,color=col,width=.72,label=lab if i==0 else None);height+=val
        assert abs(height-mean(float(r["bytes"]) for r in data))<1e-8
        a.text(i,height+1,f"{height:.2f}",ha="center",fontsize=8)
    a.axhline(70,ls="--",lw=.9,color=".35",label="Budget cap")
    a.set_xticks([0,1,2]);a.set_xticklabels(["Heartbeat","ADD","Age trigger"])
    a.set_ylim(0,83);a.set_ylabel("Attempted IP B/s/link");a.legend(loc="lower left",fontsize=7)
    a.set_title("(a)  Attempted service traffic",loc="left",fontsize=9.4)
    selection=[("periodic",20,"Periodic 2.0 s"),("periodic",15,"Heartbeat"),("cold",15,"Cold forecast"),
               ("veto",15,"Veto"),("age",15,"Age trigger"),("innovation",15,"Innovation"),
               ("periodic",10,"Periodic 1.0 s"),("voi",15,"VoI proxy"),("periodic",6,"Periodic 0.6 s"),("feedback",15,"Reservation")]
    for j,(m,p,_) in enumerate(selection):
        base=arm(m,p);assert hot.keys()==base.keys()
        z=interval([float(hot[s]["bytes"])-float(base[s]["bytes"]) for s in sorted(hot)])
        b.errorbar(z["mean"],j,xerr=z["halfwidth"],fmt="o",color=TEAL,ms=3.6,capsize=2,elinewidth=1.0)
    b.set_yticks(list(range(len(selection))));b.set_yticklabels([r[2] for r in selection]);b.invert_yaxis()
    b.set_xlim(-112,24);b.axvline(0,color=".35",ls="--",lw=.8)
    b.set_title("(b)  Paired traffic differences",loc="left",fontsize=9.4)
    b.set_xlabel("ADD minus comparator (IP B/s/link)");a.grid(axis="y",alpha=.2);b.grid(axis="x",alpha=.2)
    fig.subplots_adjust(left=.092,right=.985,top=.905,bottom=.20,wspace=.63)
    export_plot(fig,out/"ordinary_traffic")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native",type=Path,default=ROOT/"evidence/native80.csv")
    parser.add_argument("--earlier",type=Path,default=ROOT/"comparison/native_runs.csv")
    parser.add_argument("--ordinary",type=Path,default=ROOT/"comparison/native_ordinary_source.csv")
    parser.add_argument("--out",type=Path,default=ROOT/"evidence")
    args=parser.parse_args()
    idx,_=load_native(args.native)
    pairs,stats=comparisons(idx)
    args.out.mkdir(parents=True,exist_ok=True)
    write_csv(args.out/"add_control_pairs.csv",pairs);write_csv(args.out/"add_control_intervals.csv",stats)
    previous=earlier_runs(args.earlier);write_csv(args.out/"earlier_heartbeat_pairs.csv",previous)
    controls_plot(pairs,stats,args.out);earlier_plot(previous,args.out);ordinary_plot(args.ordinary,args.out)
    for r in stats:
        if r["comparator"]=="periodic" and r["metric"] in ("actual_rescue","bytes"):
            print(r["group"],r["metric"],r["mean"],r["halfwidth"],r["lower"],r["upper"])


if __name__=="__main__":
    main()
