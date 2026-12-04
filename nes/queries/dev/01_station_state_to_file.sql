-- WP1 step 1: read the station status messages from MQTT and write them to a JSON-lines file.
--
-- Needs a running worker (addresses from .env) and nes.render --sink-dir for the file sink.
-- Broker address:
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
--
-- Every station publishes on f/i/state/<station> about every 2 s; the "+" wildcard covers all six,
-- and the station name is inside the payload, e.g.
--   {"ts":"2026-11-02T11:22:03.121Z","station":"vgr","code":2,"description":"","active":true,"target":"mpo"}
-- Schema follows nes/queries/capture/station_state.sql (Van Hoa),
-- which produced factory_station_state.jsonl from the live factory.

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE STATION_STATE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "description" VARSIZED,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
);

CREATE PHYSICAL SOURCE FOR STATION_STATE TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/state/+' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK STATION_STATE_FILE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/station_state.jsonl' AS "FILE_SINK"."FILE_PATH",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", "station", "code", "active", "target"
FROM STATION_STATE
INTO STATION_STATE_FILE;
