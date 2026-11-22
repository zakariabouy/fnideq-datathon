import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

GF="/usr/share/fonts/truetype/google-fonts/"
for f in ["Poppins-Regular.ttf","Poppins-Bold.ttf","Poppins-Medium.ttf","Poppins-Italic.ttf"]:
    fm.fontManager.addfont(GF+f)
plt.rcParams["font.family"]="Poppins"
NAVY="#0F2A44"; AMBER="#F2A93B"; TEAL="#2A7F8E"; GREY="#8A94A3"; LIGHT="#EEF2F6"; RED="#C8553D"

def box(ax,x,y,w,h,text,fc,tc="white",fs=9,bold=True):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.08",fc=fc,ec="none"))
    ax.text(x+w/2,y+h/2,text,ha="center",va="center",color=tc,fontsize=fs,fontweight="bold" if bold else "normal",wrap=True)

def arrow(ax,x1,y1,x2,y2,c=GREY):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=14,color=c,lw=1.6))

# 1. Datathon flow
fig,ax=plt.subplots(figsize=(10,2.3)); ax.set_xlim(0,10); ax.set_ylim(0,2.3); ax.axis("off")
steps=[("Candidature","30 oct."),("Sélection","30 oct."),("Lancement","2 nov."),("Ateliers\n& mentorat","nov."),("Mi-parcours","23 nov."),("Dépôt","4 déc."),("Finale\n(pitch 10 min)","14 déc.")]
w=1.2; gap=(10-7*w)/6
for i,(t,d) in enumerate(steps):
    x=i*(w+gap)
    c=AMBER if i in (0,6) else (NAVY if i!=5 else TEAL)
    box(ax,x,0.75,w,0.95,t,c,tc=NAVY if c==AMBER else "white",fs=8.5)
    ax.text(x+w/2,0.42,d,ha="center",color=NAVY,fontsize=8.5)
    if i<6: arrow(ax,x+w+0.02,1.22,x+w+gap-0.02,1.22)
ax.text(0,2.05,"Parcours du datathon 2026",fontsize=11,fontweight="bold",color=NAVY)
plt.savefig("fig/flow.png",dpi=220,bbox_inches="tight"); plt.close()

# 2. Timeline of the shock
fig,ax=plt.subplots(figsize=(10,2.9)); ax.set_xlim(2013.3,2027); ax.set_ylim(-1.6,1.9); ax.axis("off")
ax.plot([2013.6,2026.8],[0,0],color=NAVY,lw=2.5)
ax.axvspan(2019.75,2022.37,ymin=0.32,ymax=0.6,color=RED,alpha=0.12)
ax.text(2021.35,-0.22,"Frontière fermée",ha="center",fontsize=7.5,color=RED)
ev=[(2014,"RGPH 2014","Point de départ\n(avant le choc)",1,TEAL),
    (2019.8,"2019","Fermeture du couloir\ndes porteurs à Bab Sebta",1,RED),
    (2020.2,"2020","Covid + fermeture\nde la frontière",-1,RED),
    (2022.3,"Avr. 2022","Création de la zone\nd'activités de Fnideq",1,AMBER),
    (2022.5,"Mai 2022","Réouverture aux\npersonnes (sans contrebande)",-1,AMBER),
    (2024.7,"RGPH 2024","Mesure officielle\naprès le choc",1,TEAL),
    (2026.6,"2026","Notre étude :\nmesure en temps quasi réel",-1,NAVY)]
for x,lab,desc,s,c in ev:
    ax.plot([x,x],[0,0.45*s],color=c,lw=1.4); ax.scatter([x],[0],s=55,color=c,zorder=3)
    y=0.55*s
    ax.text(x,y+(0.12 if s>0 else -0.12),lab,ha="center",va="bottom" if s>0 else "top",fontsize=8.5,fontweight="bold",color=c)
    ax.text(x,y+(0.5 if s>0 else -0.5),desc,ha="center",va="bottom" if s>0 else "top",fontsize=7.4,color=NAVY)
plt.savefig("fig/timeline.png",dpi=220,bbox_inches="tight"); plt.close()

# 3. Pipeline
fig,ax=plt.subplots(figsize=(10,4.2)); ax.set_xlim(-0.05,10.15); ax.set_ylim(0,4.2); ax.axis("off")
box(ax,0,2.45,2.1,1.25,"Données officielles\nHCP\n(RGPH, pauvreté,\nétablissements)",NAVY,fs=8)
box(ax,0,0.55,2.1,1.25,"Données non\nconventionnelles\n(VIIRS, Sentinel,\nscraping, Ookla)",TEAL,fs=8)
box(ax,2.7,1.5,1.6,1.25,"1. Collecte\n& nettoyage",LIGHT,tc=NAVY,fs=8.5)
box(ax,4.85,1.5,1.6,1.25,"2. Indicateur\nd'activité\npar commune",LIGHT,tc=NAVY,fs=8.5)
box(ax,7.0,1.5,1.6,1.25,"3. Modèle causal\ncontrôle synth.\n+ DiD",LIGHT,tc=NAVY,fs=8.5)
box(ax,8.95,0.2,1.05,3.8,"Livrables\n\nIndicateur\nmensuel\n\nCarte des\nécarts\n\nTableau\nde bord\n\nRapport\n+ pitch",AMBER,tc=NAVY,fs=7.6)
arrow(ax,2.1,3.05,2.7,2.3); arrow(ax,2.1,1.2,2.7,1.95)
arrow(ax,4.3,2.12,4.85,2.12); arrow(ax,6.45,2.12,7.0,2.12); arrow(ax,8.6,2.12,8.95,2.12)
ax.text(5.65,1.1,"validation croisée\navec RGPH 2014/2024",ha="center",fontsize=7.3,color=GREY,style="italic")
ax.text(7.8,1.1,"tests placebo\n& robustesse",ha="center",fontsize=7.3,color=GREY,style="italic")
plt.savefig("fig/pipeline.png",dpi=220,bbox_inches="tight"); plt.close()

# 4. Synthetic control illustration (fictive)
rng=np.random.default_rng(3)
t=np.arange(2014,2026.01,0.25)
base=100+2.2*(t-2014)+rng.normal(0,0.8,len(t))
synth=base+rng.normal(0,0.6,len(t))
real=base.copy()
post=t>=2019.75
real[post]=real[post]-np.minimum(14,(t[post]-2019.75)*9)+np.clip((t[post]-2022.3)*1.6,0,None)
covid=(t>=2020.2)&(t<2021.5)
real[covid]-=4; synth[covid]-=4
fig,ax=plt.subplots(figsize=(9,3.8))
ax.plot(t,real,color=RED,lw=2.2,label="Fnideq observée (indicateur satellite)")
ax.plot(t,synth,color=NAVY,lw=2,ls="--",label="« Fnideq synthétique » (sans le choc)")
ax.fill_between(t,real,synth,where=post,color=AMBER,alpha=0.3,label="Écart = effet estimé du choc")
for x,l in [(2019.75,"Fin contrebande"),(2022.3,"Zone d'activités")]:
    ax.axvline(x,color=GREY,lw=1,ls=":"); ax.text(x+0.08,ax.get_ylim()[1]-1.5,l,fontsize=8,color=GREY,va="top")
ax.set_ylabel("Activité (base 100)",fontsize=9,color=NAVY)
ax.spines[["top","right"]].set_visible(False)
ax.tick_params(labelsize=8,colors=NAVY)
ax.legend(fontsize=8,frameon=False,loc="upper left")
ax.set_title("Illustration du contrôle synthétique (données fictives, pour comprendre la logique)",fontsize=9.5,color=NAVY,loc="left")
plt.savefig("fig/synth.png",dpi=220,bbox_inches="tight"); plt.close()

# 5. Gantt
import datetime as dt
d0=dt.date(2026,11,2)
tasks=[("Cadrage, accès données, repo Git","Tous",0,5,GREY),
("Collecte HCP + scraping","Mouad",2,12,NAVY),
("Extraction VIIRS / Sentinel (GEE)","Adam",2,14,TEAL),
("Indicateur d'activité + validation","Adam & Zakariae",10,19,TEAL),
("Mi-parcours (23 nov.)","Tous",21,22,RED),
("Contrôle synthétique + DiD + placebos","Zakariae",17,27,AMBER),
("Tableau de bord (Streamlit) + cartes","Mouad",19,29,NAVY),
("Rapport 5–10 p. + nettoyage code","Tous",26,32,GREY),
("Dépôt des livrables (4 déc.)","Tous",32,33,RED),
("Pitch : slides + répétitions","Tous",33,42,AMBER)]
fig,ax=plt.subplots(figsize=(10,4.3))
for i,(n,o,s,e,c) in enumerate(tasks):
    y=len(tasks)-1-i
    ax.barh(y,e-s,left=s,color=c,height=0.6)
    ax.text(-0.5,y,f"{n}",ha="right",va="center",fontsize=8,color=NAVY)
    ax.text(e+0.4,y,o,va="center",fontsize=7.3,color=GREY)
ticks=[0,7,14,21,28,35,42]
ax.set_xticks(ticks); ax.set_xticklabels([(d0+dt.timedelta(days=k)).strftime("%d/%m") for k in ticks],fontsize=8,color=NAVY)
ax.set_yticks([]); ax.set_xlim(0,46)
ax.axvline(42,color=RED,lw=1.2,ls="--"); ax.text(42.3,len(tasks)-0.6,"Finale\n14/12",fontsize=7.5,color=RED)
for k in ticks: ax.axvline(k,color=LIGHT,lw=0.8,zorder=0)
ax.spines[["top","right","left"]].set_visible(False)
plt.savefig("fig/gantt.png",dpi=220,bbox_inches="tight"); plt.close()

# 6. Team schema
fig,ax=plt.subplots(figsize=(10,3)); ax.set_xlim(0,10); ax.set_ylim(0,3); ax.axis("off")
mem=[("Zakariae","Coordination &\nmodélisation causale",AMBER,NAVY),("Adam","Satellite &\ngéomatique",TEAL,"white"),("Mouad","Données, scraping\n& tableau de bord",NAVY,"white")]
for i,(n,r,c,tc) in enumerate(mem):
    x=0.3+i*3.3
    box(ax,x,1.1,2.8,1.5,f"{n}\n\n{r}",c,tc=tc,fs=9.5)
box(ax,0.3,0.1,9.4,0.7,"Tous : rapport, pitch, revue croisée du code (chaque script relu par un autre membre)",LIGHT,tc=NAVY,fs=8.8)
plt.savefig("fig/team.png",dpi=220,bbox_inches="tight"); plt.close()
print("ok")
