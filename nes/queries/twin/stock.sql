-- WP1 Q2 "Stock" for the Digital Twin (panel "Stock & Order", the 3x3 warehouse grid).
-- f/i/stock lists the 9 slots of the high-bay warehouse (A1..C3, row-major) about every 2 s.
-- Published on twin/stock: per slot its location and workpiece colour ("WHITE"/"RED"/"BLUE";
-- "" = empty slot, null = slot is being moved). Counting colours is left to the twin.
-- Broker address (used by every source and sink in this file):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
-- Every result carries the factory time twice: "ts" (original string) and "ts_ms" (Unix epoch milliseconds).
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.

-- Live data quality: during a factory error (2026-11-30, gripper missed a workpiece) a station sent the placeholder
-- time "1601-01-01T00:00:00.000Z". CASTTOUNIXTS cannot convert times before 1970 and the whole query failed,
-- so every query drops messages with that placeholder time before converting "ts".

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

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
