-- WP1 Q1 "Station status" for the Digital Twin (panel "Factory Status").
-- Reads every station status message (f/i/state/<station>, about every 2 s per station) and publishes it on
-- twin/stations, with the factory timestamp both as the original string ("ts") and as Unix epoch milliseconds
-- ("ts_ms", so the twin can use it as a number), e.g.
--   {"ts":"2026-11-16T12:27:46.573Z","ts_ms":1795350466573,"station":"vgr","code":2,"active":true,"target":"mpo"}
-- All updates are forwarded (active true AND false), so the twin sees when a station starts and when it stops.
--
-- Run with nes-repl-embedded. Broker address (used by source and sink):
--   home (Mosquitto in Docker on the Mac, NES in another container): tcp://host.docker.internal:1883
--   factory (TP-Link_8C59 Wi-Fi):                                    tcp://192.168.0.10:1883

CREATE LOGICAL SOURCE STATION_STATE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "description" VARSIZED,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
);

CREATE PHYSICAL SOURCE FOR STATION_STATE TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SOURCE"."SERVER_URI",
    'f/i/state/+' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_STATIONS(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SINK"."SERVER_URI",
    'twin/stations' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "station", "code", "active", "target"
FROM STATION_STATE
INTO TWIN_STATIONS;
