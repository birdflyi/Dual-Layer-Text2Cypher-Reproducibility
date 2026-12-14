"""Draw the four result figures directly from the independently replayed numbers."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

BLUE = "#1F6FB2"
RED = "#B84732"
PINK = "#E8B6AA"
GRAY = "#46525A"
NAMES = {"ours_adaptive":"N+C+Adaptive", "adaptive":"Adaptive"}


def tidy(ax, axis="x"):
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis=axis, color="#DDE2E6", linewidth=.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=3)


def paired(data):
    fig, axes = plt.subplots(1,2,figsize=(8.4,3.2),sharey=True,layout="constrained")
    pairs = ("no_notes_pure -> no_notes", "no_notes -> ours", "no_notes -> no_notes_fb")
    for ax, group in zip(axes,("Ext-4","OSDB-STKG")):
        ax.set_title(group)
        for i, key in enumerate(pairs):
            r=data[key][group]
            ax.barh(i,-r["loss"],color=RED,height=.42)
            ax.barh(i,r["gain"],color=BLUE,height=.42)
            ax.text(r["gain"]+10,i,f"+{r['gain']}",va="center",ha="left",fontsize=8)
            if r["loss"]:
                ax.text(-r["loss"]-10,i,f"−{r['loss']}",va="center",ha="right",fontsize=8)
        ax.set(yticks=range(3),yticklabels=["Checks","Intent note","Error revision"],xlim=(-600,600),xlabel="Questions")
        ax.axvline(0,color=GRAY,linewidth=.8)
        tidy(ax)
    axes[0].invert_yaxis()
    return fig


def cost(data):
    fig,ax=plt.subplots(figsize=(8.6,4.7),layout="constrained")
    labels={"filter":"Schema filtering","dynamic":"Dynamic ICL","direct":"Direct","enhanced_direct":"Enhanced Direct",
            "no_notes":"SG+C","no_notes_fb":"SG+C+ER","direct_fb":"Direct+ER","ours_five":"N+C+5-shot",
            "ours":"N+C","ours_fb":"N+C+ER","adaptive":"Adaptive","ours_adaptive":"N+C+Adaptive"}
    offsets={"direct":(-5,-12),"enhanced_direct":(6,4),"no_notes":(-7,-12),"no_notes_fb":(5,6),
             "ours":(-6,-13),"ours_fb":(-6,8),"adaptive":(5,-4),"ours_adaptive":(-7,-11)}
    eligible=sorted((r["observed_tokens"]/1e6,100*r["correct"]/r["n"]) for r in data.values() if not r["missing"])
    frontier=[]
    for pt in eligible:
        if not frontier or pt[1]>frontier[-1][1]:
            frontier.append(pt)
    ax.plot(*zip(*frontier),color=BLUE,alpha=.65,lw=1.15,zorder=1)
    for k,r in data.items():
        x,y=r["observed_tokens"]/1e6,100*r["correct"]/r["n"]
        dx,dy=offsets.get(k,(5,5))
        emphasis=k in ("no_notes","no_notes_fb")
        color=BLUE if emphasis else GRAY
        ax.scatter(x,y,s=35,marker="D" if emphasis else "o",edgecolor=color,facecolor="white" if r["missing"] else color,zorder=3)
        ax.annotate(labels[k],(x,y),xytext=(dx,dy),textcoords="offset points",ha="right" if dx<0 else "left",fontsize=8)
    ax.set(xlabel="Recorded tokens (millions)",ylabel="Execution accuracy (%)",xlim=(85,239),ylim=(44,61))
    ax.legend(handles=[Line2D([],[],color=BLUE,label="Frontier among complete records"),
                      Line2D([],[],ls="none",marker="o",color=GRAY,markerfacecolor="white",label="Incomplete usage (lower bound)")],loc="lower right",frameon=False)
    tidy(ax,"y")
    return fig


def policies(data,refs):
    fig,ax=plt.subplots(figsize=(9.0,6.1),layout="constrained")
    labels=[]; y=0
    for g in ("Text2GQL","MindTheQuery","healthcare","wwc","bloom50"):
        group=refs[g]
        for a,r in data[g].items():
            ax.barh(y,r["gain"],color=BLUE,height=.58)
            ax.barh(y,-r["rewrite_loss"],color=RED,height=.58)
            ax.barh(y,-r["cutoff_loss"],left=-r["rewrite_loss"],color=PINK,height=.58)
            labels.append(f"{g} · {NAMES[a]}   K={r['K']}, ρ={100*r['rho']:.1f}%")
            ax.text(44,y,f"{r['net']:+d} / {r['fallback_net']:+d}",va="center",fontsize=8)
            y+=1
    ax.set(yticks=range(y),yticklabels=labels,xlim=(-95,69),xticks=[-80,-60,-40,-20,0,20,40],xlabel="Questions lost (left) or gained (right)")
    ax.text(44,-.72,"Net / fallback",fontsize=8)
    ax.axvline(0,color=GRAY,lw=.85)
    ax.invert_yaxis()
    ax.legend(handles=[Line2D([],[],color=c,lw=5,label=l) for c,l in ((PINK,"Cutoff loss"),(RED,"Rewrite loss"),(BLUE,"Recovered"))],
              loc="lower left",bbox_to_anchor=(0,-.22),ncol=3,frameon=False)
    tidy(ax)
    return fig


def panels(data):
    fig,axes=plt.subplots(1,3,figsize=(9.4,3.6),sharey=True,gridspec_kw={"width_ratios":[4,4,7]},layout="constrained")
    for ax, source,title in zip(axes, ("qwen","qwen38_27b","glm_flash"), ("Qwen4-35B-A3B","Qwen3.8-27B","GLM-5.3-Flash")):
        arms=["direct","enhanced_direct","no_notes","ours"]
        labs=["Dir.","Enh.","SG+C","N+C"]
        if source=="glm_flash":
            arms+=["A1_ours","A2_ours","B1_ours"];labs+=["A1","A2","B"]
        scores=data[source]
        ax.axhline(scores["no_notes"],color=BLUE,alpha=.45,ls="--",lw=.9)
        for i,k in enumerate(arms):
            y=scores[k];c=(RED if k=="ours" and source=="glm_flash" else BLUE) if i>=2 else GRAY
            ax.scatter(i,y,color=c,marker="D" if i>=2 else "o")
            ax.text(i,y+2,str(y),ha="center",fontsize=8)
        ax.set(xticks=range(len(labs)),xticklabels=labs,ylim=(208,289),title=title)
        ax.tick_params(axis="x",rotation=35)
        tidy(ax,"y")
    axes[0].set_ylabel("Correct answers out of 500")
    return fig


def render(data,dest):
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=True)
    with plt.rc_context({"font.family":"DejaVu Sans","font.size":9,"pdf.fonttype":42}):
        figures={"fig3_paired":paired(data["isolated_interventions"]), "fig4_cost":cost(data["cost_points"]),
                 "fig5_zero_rows":policies(data["zero_row_policies"],data["reference_counts"]), "fig6_models":panels(data["secondary_panels"])}
        for name,fig in figures.items():
            fig.savefig(dest/(name+".pdf"),metadata={"Title":name,"CreationDate":None})
            plt.close(fig)
