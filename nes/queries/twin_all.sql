-- WP1: all Digital Twin queries at once. Submit this one file to feed every panel.
--   twin/stations, twin/order            (Factory Status)
--   twin/stock                           (Stock & Order)
--   twin/environment/bme680, .../ldr     (Environment Data)
-- Broker address (used by every source and sink in this file):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
-- Every result carries the factory time twice: "ts" (original string) and "ts_ms" (Unix epoch milliseconds).
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.

-- Factory status -> twin/stations, twin/order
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

-- Stock -> twin/stock
CREATE LOGICAL SOURCE STOCK(
    "ts" VARSIZED NOT NULL,
    "stockItems/0/location" VARSIZED,
    "stockItems/0/workpiece/type" VARSIZED,
    "stockItems/1/location" VARSIZED,
    "stockItems/1/workpiece/type" VARSIZED,
    "stockItems/2/location" VARSIZED,
    "stockItems/2/workpiece/type" VARSIZED,
    "stockItems/3/location" VARSIZED,
    "stockItems/3/workpiece/type" VARSIZED,
    "stockItems/4/location" VARSIZED,
    "stockItems/4/workpiece/type" VARSIZED,
    "stockItems/5/location" VARSIZED,
    "stockItems/5/workpiece/type" VARSIZED,
    "stockItems/6/location" VARSIZED,
    "stockItems/6/workpiece/type" VARSIZED,
    "stockItems/7/location" VARSIZED,
    "stockItems/7/workpiece/type" VARSIZED,
    "stockItems/8/location" VARSIZED,
    "stockItems/8/workpiece/type" VARSIZED
);
CREATE PHYSICAL SOURCE FOR STOCK TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/stock' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_STOCK(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "slot0_location" VARSIZED,
    "slot0_type" VARSIZED,
    "slot1_location" VARSIZED,
    "slot1_type" VARSIZED,
    "slot2_location" VARSIZED,
    "slot2_type" VARSIZED,
    "slot3_location" VARSIZED,
    "slot3_type" VARSIZED,
    "slot4_location" VARSIZED,
    "slot4_type" VARSIZED,
    "slot5_location" VARSIZED,
    "slot5_type" VARSIZED,
    "slot6_location" VARSIZED,
    "slot6_type" VARSIZED,
    "slot7_location" VARSIZED,
    "slot7_type" VARSIZED,
    "slot8_location" VARSIZED,
    "slot8_type" VARSIZED
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/stock' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts",
       CASTTOUNIXTS("ts") AS "ts_ms",
       "stockItems/0/location" AS "slot0_location",
       "stockItems/0/workpiece/type" AS "slot0_type",
       "stockItems/1/location" AS "slot1_location",
       "stockItems/1/workpiece/type" AS "slot1_type",
       "stockItems/2/location" AS "slot2_location",
       "stockItems/2/workpiece/type" AS "slot2_type",
       "stockItems/3/location" AS "slot3_location",
       "stockItems/3/workpiece/type" AS "slot3_type",
       "stockItems/4/location" AS "slot4_location",
       "stockItems/4/workpiece/type" AS "slot4_type",
       "stockItems/5/location" AS "slot5_location",
       "stockItems/5/workpiece/type" AS "slot5_type",
       "stockItems/6/location" AS "slot6_location",
       "stockItems/6/workpiece/type" AS "slot6_type",
       "stockItems/7/location" AS "slot7_location",
       "stockItems/7/workpiece/type" AS "slot7_type",
       "stockItems/8/location" AS "slot8_location",
       "stockItems/8/workpiece/type" AS "slot8_type"
FROM STOCK
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_STOCK;

-- Environment -> twin/environment/bme680, twin/environment/ldr
-- Status labels "Good" / "Moderate" / "Warning". The thresholds are a first proposal and must be agreed
-- with the team (WP3 GUI); change only the numbers below:
--   iaq (Bosch BME680 air quality index, lower is better): <= 100 Good, <= 200 Moderate, else Warning
--   h   (humidity %):                                      30-60 Good, 20-70 Moderate, else Warning
--   t   (temperature degC):                                18-26 Good, 15-30 Moderate, else Warning
CREATE LOGICAL SOURCE BME680(
    "ts" VARSIZED NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR BME680 TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/bme680' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_BME680(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL,
    "t_status" VARSIZED NOT NULL,
    "h_status" VARSIZED NOT NULL,
    "iaq_status" VARSIZED NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/environment/bme680' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "t", "h", "p", "iaq", "aq",
       Conditional("t" >= 18.0 AND "t" <= 26.0, VARSIZED('Good'),
                   "t" >= 15.0 AND "t" <= 30.0, VARSIZED('Moderate'),
                   VARSIZED('Warning')) AS "t_status",
       Conditional("h" >= 30.0 AND "h" <= 60.0, VARSIZED('Good'),
                   "h" >= 20.0 AND "h" <= 70.0, VARSIZED('Moderate'),
                   VARSIZED('Warning')) AS "h_status",
       Conditional("iaq" <= 100.0, VARSIZED('Good'),
                   "iaq" <= 200.0, VARSIZED('Moderate'),
                   VARSIZED('Warning')) AS "iaq_status"
FROM BME680
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_BME680;

CREATE LOGICAL SOURCE LDR(
    "ts" VARSIZED NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR LDR TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/ldr' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_LDR(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/environment/ldr' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "br", "ldr"
FROM LDR
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_LDR;
