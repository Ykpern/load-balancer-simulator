# Load Balancer Simulator

Weighted routing and least-connections routing answer different scheduling needs. This repository provides a synthetic traffic replay where service health can change during a run.

[![Tests](https://github.com/Ykpern/load-balancer-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/load-balancer-simulator/actions/workflows/tests.yml)

## Start with a reproducible request

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/load-balancer-simulator.git
cd load-balancer-simulator
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Compare routing strategies without a live proxy

The weighted balancer distributes requests according to configured weights and health. The independent least-connections algorithm chooses minimum active connections normalized by weight and simulates connection completion after each request batch.

The weighted cycle is about distributing work by capacity; the alternative chooses the smallest current connection count divided by weight. Completion is simulated after each batch, so it does not model real overlapping request durations.

### Health events and weighted least-connections routing

The detailed flow shows `least_connections.py`. The separate weighted balancer replays the same event stream with a weighted cyclic schedule; both outputs appear in the combined report.

```mermaid
flowchart TD
    A["Weights, healthy nodes and zero active counts"] --> B{"Next event?"}
    B -->|No| Z["Return assignments, active counts and dropped requests"]
    B -->|Yes| C{"Health update or request batch?"}
    C -->|Health update| D["Update service health"]
    D --> B
    C -->|Request batch| E{"Requests remaining in batch?"}
    E -->|No| K["Decrement active counts to simulate completion"]
    K --> B
    E -->|Yes| F["Filter healthy services with positive weight"]
    F --> G{"Eligible service exists?"}
    G -->|No| H["Increment dropped-request count"]
    H --> E
    G -->|Yes| I["Select minimum active connections / weight"]
    I --> J["Increment selected service counters and append trace"]
    J --> E
```

## Model actual overlap with a completion heap

The original two-policy batch replay is useful for reasoning about distribution, but cannot represent overlapping requests. [`timed_routing.py`](timed_routing.py) adds a discrete-event simulator: request arrival and service health events advance a logical clock; a min-heap releases connections when their duration ends. Completions at a timestamp are processed before arrivals at that timestamp. Services have separate weights and maximum active connections.

Two policies run against the same event list: smooth weighted round robin and weighted least connections. Ineligible services are excluded; a request is dropped with `unavailable` if no service is healthy, or `saturated` if healthy capacity is exhausted. A health change stops new work but lets already assigned work complete. The report includes peak connections, busy connection-ticks, utilization, completions and a conservation check.

```sh
python report_cli.py --input examples/timed.json
```

In [the timed scenario](examples/timed.json), both policies receive six requests, assign and complete four, drop one due to saturation and another during a full outage, and drain at tick eight. Service `a` peaks at two active requests and `b` at one. Both utilization values are 0.625 for this fixture. They need not be equal on other arrival patterns or durations.

Try increasing a duration or changing capacity. This is still a deterministic local model, not a live network proxy or a benchmark of physical server performance.

## Nine requests across changing service health

Services `a` and `b` begin with weights two and one. Six requests arrive, `a` goes offline, two more arrive, then `b` goes offline before the final request. The weighted report assigns four to each and marks one unavailable; the least-connections replay also drops one.

`weights` maps service names to capacities; `events` contains request counts and service health changes.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `weights`: object (2 keys); `events`: array (5 items; object).

- Core routing distribution: `{"a": 4, "b": 4, "unavailable": 1}` (`distribution`)
- Requests unavailable in core model: `1` (`unavailable`)
- Requests dropped when no healthy candidate exists: `1` (`engineering_analysis.dropped`)

## Local service and batch requests

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

## Regression and integration checks

[`test_least_connections.py`](test_least_connections.py) checks the sample invariants, including:

```python
self.assertEqual(report['dropped'], 1)
self.assertEqual(sum(report['assignments'].values()), 8)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_weighted_balancer.py
python test_traffic_distribution.py
python test_server.py
python test_least_connections.py
python test_client.py
python test_batch_runner.py
python test_timed_routing.py
```

## Implementation entry points

- [`weighted_balancer.py`](weighted_balancer.py) — Distribute weighted requests. Code: `Balancer`.
- [`traffic_distribution.py`](traffic_distribution.py) — Routing distribution report (scenario orchestration). Code: `base_run`, `run`.
- [`least_connections.py`](least_connections.py) — Simulate least connections. Code: `analyze`.

## Exercise another request sequence

Take a weighted service offline mid-run, then all services offline and observe distribution and dropped requests.

## Deployment boundaries

No live reverse proxy, sockets, health probe integration or real connection duration measurements are included.
