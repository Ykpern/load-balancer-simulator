"""Route a synthetic request stream during health transitions and compare weighted load distribution and failed requests."""
from collections import Counter
from app import Balancer

def run(data):
    b = Balancer(data['weights'])
    trace = []
    counts = Counter()
    for event in data['events']:
        if event['type'] == 'health':
            b.health(event['service'], event['healthy'])
        elif event['type'] == 'requests':
            for _ in range(event['count']):
                service = b.choose()
                counts[service or 'unavailable'] += 1
                trace.append({'service': service})
        else:
            raise ValueError('Unknown event')
    return {'requests': len(trace), 'distribution': dict(counts), 'unavailable': counts['unavailable'], 'trace': trace}
