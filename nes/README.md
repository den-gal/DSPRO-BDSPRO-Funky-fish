# Run Projection Queries NES

`queries/capture/` contains the NES projection queries, one per factory MQTT
topic. Their output from the 2026-10-26 run is in
`datasets/recorded/idle_long_20261026/`.

The queries are submitted whole and carry their own addresses: the worker at
`localhost:8080`, the broker at `tcp://localhost:11883` (the SSH port forward
below), and sink paths under `fisher_sink/`, relative to where NES runs.

Start the single-node-worker (you can also add options, by default it uses 4
worker threads, and JIT Compilation mode):

```bash
$SINGLE_NODE_WORKER_PATH/nes-single-node-worker -- \
    --grpc=localhost:8080 --data_address=localhost:19090
```

Submit one query:

```bash
cmake-build-debug/nes-frontend/apps/nes-repl < queries/capture/bme680.sql
```

Submit all of the queries:

```bash
for f in queries/capture/*.sql; do cmake-build-debug/nes-frontend/apps/nes-repl < $f; done
```

Port forward to server:

```
ssh -N -R 11883:192.168.0.10:1883 <server-id> 
```
