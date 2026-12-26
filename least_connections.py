"""Weighted least-connections routing with simulated completion and health transitions."""

def analyze(data):
    weights=data["weights"]
    health={name:True for name in weights}
    active={name:0 for name in weights}
    assignments={name:0 for name in weights}
    dropped=0; trace=[]
    for event in data["events"]:
        if event["type"]=="health":
            health[event["service"]]=event["healthy"]
            continue
        for _ in range(event["count"]):
            candidates=[name for name in health if health[name] and weights[name]>0]
            if not candidates: dropped+=1; continue
            name=min(candidates,key=lambda k:(active[k]/weights[k],k))
            active[name]+=1; assignments[name]+=1
            trace.append(name)
        for name in active: active[name]=max(0,active[name]-1)
    return {"assignments":assignments,"active":active,"dropped":dropped,"trace":trace}
