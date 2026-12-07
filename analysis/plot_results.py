"""Draw Supplement Fig. S5 directly from the archived native runs."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

from add_pacing import ROOT, SEEDS, interval, load_native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, default=ROOT/"evidence/native80.csv")
    parser.add_argument("--out", type=Path, default=ROOT/"evidence")
    args = parser.parse_args()
    index, _ = load_native(args.native)
    args.out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":8.5, "pdf.fonttype":42,
                         "ps.fonttype":42, "axes.spines.top":False, "axes.spines.right":False})
    rows = [("credit1","hot","paced",0,"1×  ADD − pacing"),
            ("credit3","hot","paced",1,"3×  ADD − pacing")]
    names = {"periodic":"heartbeat","hot":"ADD","paced":"pacing"}
    for load, start, prefix in [("credit1",2.8,"1×"), ("credit3",6.2,"3×")]:
        for i,(comp,label) in enumerate(names.items()):
            rows.append((load,"sub",comp,start+i, prefix+"  retiming − "+label))
    fig, axes = plt.subplots(1,2,figsize=(7.35,3.94))
    markers = ("o","^","s","v")
    offsets = (-.24,-.08,.08,.24)
    for panel,(ax,metric,title,xlabel) in enumerate(zip(axes,("actual_rescue","bytes"),
            ("(a)  Strict tracking recoveries","(b)  Attempted service traffic"),
            ("Paired difference (ticks/run)","Paired difference (IP B/s/link)"))):
        ax.axhspan(-.57,1.56,color="#eaf3f1",lw=0,zorder=0)
        ax.axvline(0, color="#67717b", linestyle=(0,(3,2)), linewidth=.8)
        ax.axhline(5.49, color="#d7dcde", linewidth=.65)
        for group,arm,comp,y,label in rows:
            values=[float(index[group,"missing",arm,s][metric])-
                    float(index[group,"missing",comp,s][metric]) for s in SEEDS]
            stat=interval(values)
            for v,off,m in zip(values,offsets,markers):
                ax.plot(v,y+off,marker=m,ms=4.0,mfc="white",mec="#495361",mew=.75,
                        linestyle="none",zorder=3)
            color="#006a62" if arm=="hot" else "#465e7c"
            ax.errorbar(stat["mean"],y,xerr=stat["halfwidth"],fmt="D",ms=4.4,mec=color,
                        mfc=color,ecolor=color,capsize=2.8,elinewidth=1.4,zorder=4)
        ax.set_yticks([r[3] for r in rows])
        ax.set_yticklabels([r[4] for r in rows] if panel==0 else [])
        ax.tick_params(axis="y",length=0,pad=4)
        ax.set_ylim(8.85,-.61)
        ax.set_title(title,loc="left",fontsize=10,fontweight="medium",pad=6)
        ax.set_xlabel(xlabel,fontsize=8.4,labelpad=4)
        ax.grid(axis="x",color="#d4d9db",linewidth=.55,alpha=.7)
        ax.set_axisbelow(True)
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(10 if panel==0 else 3))
    keys=[Line2D([],[],ls="none",marker=m,ms=4.5,mfc="white",mec="#495361",mew=.8,label=str(s))
          for s,m in zip(SEEDS,markers)]
    keys.append(Line2D([],[],ls="-",color="#006a62",marker="D",ms=4.1,lw=1.3,
                       label="Mean and 95% interval"))
    fig.legend(handles=keys,loc="lower center",ncol=5,frameon=False,fontsize=8,
               columnspacing=1.25,handletextpad=.35,bbox_to_anchor=(.52,.006))
    fig.subplots_adjust(left=.215,right=.983,top=.916,bottom=.20,wspace=.16)
    fig.savefig(args.out/"retiming_pairs.pdf",metadata={"CreationDate":None,"ModDate":None})
    fig.savefig(args.out/"retiming_pairs.png",dpi=300)
    plt.close(fig)


if __name__=="__main__":
    main()
