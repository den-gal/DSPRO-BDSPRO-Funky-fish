-- WP1 step 1: read the station status messages from MQTT and write them to a JSON-lines file.
--
-- Run with nes-repl-embedded (single embedded worker, so no CREATE WORKER and no HOST settings).
-- Broker address:
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
--
-- Every station publishes on f/i/state/<station> about every 2 s; the "+" wildcard covers all six,
-- and the station name is inside the payload, e.g.
--   {"ts":"2026-11-02T11:22:03.121Z","station":"vgr","code":2,"description":"","active":true,"target":"mpo"}
-- Schema follows nes/queries/capture/station_state.sql (Van Hoa),
-- which produced factory_station_state.jsonl from the live factory.

CREATE LOGICAL SOURCE STATION_STATE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "description" VARSIZED,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
);

CREATE PHYSICAL SOURCE FOR STATION_STATE TYPE MQTT SET(
    '${FACTORY_BROKER_URI}' AS "SOURCE"."SERVER_URI",
    'f/i/state/+' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK STATION_STATE_FILE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE File SET(
    '/tmp/nebulastream-public/wp1-out/station_state.jsonl' AS "SINK"."FILE_PATH",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", "station", "code", "active", "target"
FROM STATION_STATE
INTO STATION_STATE_FILE;
