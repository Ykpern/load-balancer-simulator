"""Discrete-event routing with actual overlap, connection capacities and health changes."""
from fractions import Fraction
import heapq
from collections import Counter


def positive_integer(value, field, maximum=1000000):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f'Invalid {field}')
    return value


def simulate(weights, capacities, events, policy):
    if policy not in ('smooth_weighted','least_connections') or not weights or set(weights)!=set(capacities):
        raise ValueError('Invalid routing configuration')
    for name in weights:
        positive_integer(weights[name],'weight'); positive_integer(capacities[name],'capacity')
    if len(events)>10000:
        raise ValueError('Timed event limit exceeded')
    healthy=dict.fromkeys(weights,True)
    active=dict.fromkeys(weights,0); peak=dict(active); assigned=dict(active)
    completed=dict(active); busy_time=dict(active); credit=dict(active)
    queue=[]; trace=[]; drops=Counter(); ids=set(); now=0; serial=0

    def complete_through(stamp):
        nonlocal now
        while queue and queue[0][0]<=stamp:
            end,_,name,request_id=heapq.heappop(queue)
            active[name]-=1; completed[name]+=1
            trace.append({'time':end,'type':'completed','id':request_id,'service':name})
        now=stamp

    for event in events:
        stamp=event['time']; kind=event['type']
        if type(stamp) is not int or stamp<now or stamp>1000000000:
            raise ValueError('Event times must be ordered nonnegative integers')
        complete_through(stamp)
        if kind=='health':
            name=event['service']
            if name not in weights or type(event['healthy']) is not bool:
                raise ValueError('Invalid health event')
            healthy[name]=event['healthy']; credit[name]=0
            trace.append({'time':now,'type':'health','service':name,'healthy':healthy[name]})
            continue
        if kind!='request': raise ValueError('Unknown timed event')
        request_id=event['id']
        if not isinstance(request_id,str) or not request_id or request_id in ids:
            raise ValueError('Unique request ID required')
        ids.add(request_id)
        duration=positive_integer(event['duration'],'duration')
        available=[n for n in sorted(weights) if healthy[n]]
        eligible=[n for n in available if active[n]<capacities[n]]
        if not eligible:
            reason='saturated' if available else 'unavailable'
            drops[reason]+=1; trace.append({'time':now,'type':'dropped','id':request_id,'reason':reason})
            continue
        if policy=='least_connections':
            name=min(eligible,key=lambda n:(Fraction(active[n],weights[n]),n))
        else:
            for n in eligible: credit[n]+=weights[n]
            name=min(eligible,key=lambda n:(-credit[n],n))
            credit[name]-=sum(weights[n] for n in eligible)
        assigned[name]+=1; active[name]+=1; peak[name]=max(peak[name],active[name]); busy_time[name]+=duration
        finish=now+duration; serial+=1
        heapq.heappush(queue,(finish,serial,name,request_id))
        trace.append({'time':now,'type':'assigned','id':request_id,'service':name,'completion_time':finish})
    if queue: complete_through(max(entry[0] for entry in queue))
    services={n:{'assigned':assigned[n],'completed':completed[n],'peak_active':peak[n],
                 'busy_connection_ticks':busy_time[n],'capacity':capacities[n],
                 'utilization':round(busy_time[n]/(capacities[n]*now),6) if now else 0}
              for n in sorted(weights)}
    return {'policy':policy,'requests':len(ids),'assigned':sum(assigned.values()),
            'completed':sum(completed.values()),'dropped':sum(drops.values()),
            'drop_reasons':dict(drops),'makespan':now,'services':services,'trace':trace,
            'conservation':sum(assigned.values())+sum(drops.values())==len(ids) and assigned==completed}


def compare(data):
    return {policy:simulate(data['weights'],data['capacities'],data['timed_events'],policy)
            for policy in ('smooth_weighted','least_connections')}
