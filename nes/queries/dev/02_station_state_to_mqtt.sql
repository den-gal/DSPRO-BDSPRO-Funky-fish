-- WP1 step 2: read the station status messages from MQTT and publish them for the Digital Twin (WP2/WP3)
-- on the topic twin/stations, one JSON message per station update, e.g.
--   {"ts":"2026-11-16T12:27:46.573Z","station":"dsi","code":1,"active":false,"target":""}
--
-- Run with nes-repl-embedded, exactly like 01_station_state_to_file.sql.
-- Broker address (source and sink use the same broker):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
-- All station updates are forwarded (active true AND false): the twin needs both to know when a
-- station starts and stops working.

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

CREATE SINK TWIN_STATIONS(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE MQTT SET(
    '${TWIN_BROKER_URI}' AS "SINK"."SERVER_URI",
    'twin/stations' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", "station", "code", "active", "target"
FROM STATION_STATE
INTO TWIN_STATIONS;
