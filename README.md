# Load Balancer Simulator

[![Tests](https://github.com/Ykpern/load-balancer-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/load-balancer-simulator/actions/workflows/tests.yml)

Weighted routing and least-connections routing answer different scheduling needs. This repository provides a synthetic traffic replay where service health can change during a run.

## How it works

The weighted balancer distributes requests according to configured weights and health. The independent least-connections algorithm chooses minimum active connections normalized by weight and simulates connection completion after each request batch.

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

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/load-balancer-simulator.git
cd load-balancer-simulator
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`weights` maps service names to capacities; `events` contains request counts and service health changes.

| Field | Shape in the fixture |
| --- | --- |
| `weights` | object (2 keys) |
| `events` | array (5 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "weights": {
    "a": 2,
    "b": 1
  },
  "events": [
    {
      "type": "requests",
      "count": 6
    },
    {
      "type": "health",
      "service": "a",
      "healthy": false
    },
    {
      "type": "requests",
      "count": 2
    },
    {
      "type": "health",
      "service": "b",
      "healthy": false
    },
    {
      "type": "requests",
      "count": 1
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `distribution` | Core routing distribution | `{"a": 4, "b": 4, "unavailable": 1}` |
| `unavailable` | Requests unavailable in core model | `1` |
| `engineering_analysis.dropped` | Requests dropped when no healthy candidate exists | `1` |

The `engineering_analysis` section comes from `least_connections.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Take a weighted service offline mid-run, then all services offline and observe distribution and dropped requests.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`weighted_balancer.py`](weighted_balancer.py) | Distribute weighted requests. |
| [`traffic_distribution.py`](traffic_distribution.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`least_connections.py`](least_connections.py) | Simulate least connections. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `least_connections.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_least_connections.py`](test_least_connections.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['dropped'], 1)
self.assertEqual(sum(report['assignments'].values()), 8)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_weighted_balancer.py
python test_traffic_distribution.py
python test_server.py
python test_least_connections.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

No live reverse proxy, sockets, health probe integration or real connection duration measurements are included.
