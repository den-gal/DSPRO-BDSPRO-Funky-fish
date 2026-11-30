-- WP1: all Digital Twin queries at once (Q1 station status, Q2 stock, Q3 environment).
-- Run this one file with nes-repl-embedded to feed every panel of the twin.
-- Broker address (used by every source and sink in this file):
--   home (Mosquitto in Docker on the Mac, NES in another container): tcp://host.docker.internal:1883
--   factory (TP-Link_8C59 Wi-Fi):                                    tcp://192.168.0.10:1883
-- Every result carries the factory time twice: "ts" (original string) and "ts_ms" (Unix epoch milliseconds).
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.

-- Q1 Station status -> twin/stations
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

-- Q2 Stock -> twin/stock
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
    'tcp://host.docker.internal:1883' AS "SOURCE"."SERVER_URI",
    'f/i/stock' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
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
    'tcp://host.docker.internal:1883' AS "SINK"."SERVER_URI",
    'twin/stock' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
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
INTO TWIN_STOCK;

-- Q3 Environment -> twin/environment/bme680, twin/environment/ldr
CREATE LOGICAL SOURCE BME680(
    "ts" VARSIZED NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR BME680 TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SOURCE"."SERVER_URI",
    'i/bme680' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_BME680(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SINK"."SERVER_URI",
    'twin/environment/bme680' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "t", "h", "p", "iaq", "aq"
FROM BME680
INTO TWIN_BME680;

CREATE LOGICAL SOURCE LDR(
    "ts" VARSIZED NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR LDR TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SOURCE"."SERVER_URI",
    'i/ldr' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_LDR(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SINK"."SERVER_URI",
    'twin/environment/ldr' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "br", "ldr"
FROM LDR
INTO TWIN_LDR;
