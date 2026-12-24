import json
S=json.load(open("../results/stats.json")); r=lambda v,d=3:[round(x,d) for x in v]
for m,d in S["A"].items():
    for k,v in d.items(): print(m,k,v["n"],v["fail"],"ap %.3f lift %.2f %s auc %.3f %s sd %.2f/%.3f infold %.3f"%(v["ap"],v["lift"],r(v["lift_ci"],2),v["auc"],r(v["auc_ci"]),v["sd_lift"],v["sd_auc"],v.get("auc_infold",0)))
for m,d in S["B"].items():
    for k,v in d.items(): print("GAP",m,k,"dAP %.3f %s dAUC %.3f %s"%(v["ap"],r(v["ap_ci"]),v["auc"],r(v["auc_ci"])))
for k,d in S["Btime"].items():
    for m,v in d.items(): print("vs time",k,m,"dAP %.3f %s dAUC %.3f %s"%(v["ap"],r(v["ap_ci"]),v["auc"],r(v["auc_ci"])))
rd=lambda o: {k:rd(v) for k,v in o.items()} if isinstance(o,dict) else [rd(v) for v in o] if isinstance(o,list) else round(o,3) if isinstance(o,float) else o
for k in ("perm","D","E","F","H","J","power","time"): print(k,rd(S[k]))
for q in S["I"]: print(rd(q))
for m,d in S["G"].items(): print("tuned",m,{k:(round(v.get("lift",v["ap"]),3),round(v["auc"],3),r(v["auc_ci"])) for k,v in d.items()})
for m,d in S["K"].items(): print("SPC",m,{k:(round(v["lift"],2),r(v["lift_ci"],2),round(v["auc"],3),r(v["auc_ci"])) for k,v in d.items()})
