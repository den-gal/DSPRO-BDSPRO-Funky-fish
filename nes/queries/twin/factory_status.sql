-- WP1 "Factory status" for the Digital Twin (panel "Factory Status"): station status + order status.
-- Station status: every station message from f/i/state/<station> (about every 2 s per station) -> twin/stations,
--   e.g. {"ts":"...","ts_ms":...,"station":"vgr","code":2,"active":true,"target":"mpo"}. All updates are
--   forwarded (active true AND false), so the twin sees when a station starts and when it stops.
-- Order status: -> twin/order, e.g. {"ts":"...","ts_ms":...,"state":"IN_PROCESS","type":"RED"}
-- Broker address (used by every source and sink in this file):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
-- Every result carries the factory time twice: "ts" (original string) and "ts_ms" (Unix epoch milliseconds).
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.

-- Live data quality: during a factory error (2026-11-30, gripper missed a workpiece) a station sent the placeholder
-- time "1601-01-01T00:00:00.000Z". CASTTOUNIXTS cannot convert times before 1970 and the whole query failed,
-- so every query drops messages with that placeholder time before converting "ts".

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

CREATE SINK TWIN_STATIONS(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/stations' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "station", "code", "active", "target"
FROM STATION_STATE
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_STATIONS;

-- Order status: f/i/order publishes the current order about once per second while an order runs,
-- e.g. {"ts":"...","state":"IN_PROCESS","type":"RED"}. States: ORDERED, IN_PROCESS, SHIPPED, WAITING_FOR_ORDER.
-- "type" (order colour) is "" when no order is active. While the factory is idle, the live factory sends
-- WAITING_FOR_ORDER with the placeholder time "1990-01-01T00:00:00.000Z": the state is valid, the time is not.
CREATE LOGICAL SOURCE ORDERS(
    "ts" VARSIZED NOT NULL,
    "state" VARSIZED NOT NULL,
    "type" VARSIZED
);
CREATE PHYSICAL SOURCE FOR ORDERS TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/order' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_ORDER(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "state" VARSIZED NOT NULL,
    "type" VARSIZED
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/order' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "state", "type"
FROM ORDERS
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_ORDER;
