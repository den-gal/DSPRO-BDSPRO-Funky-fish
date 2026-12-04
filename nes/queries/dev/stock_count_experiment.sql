-- WP1 Q2 "Stock summary" for the Digital Twin (panel "Stock & Order": White: 3, Red: 2, Blue: 3).
-- The high-bay warehouse publishes the content of its 9 slots on f/i/stock (about every 2 s), e.g.
--   {"ts":"...","stockItems":[{"workpiece":{"id":"04bb...","type":"WHITE","state":"RAW"},"location":"A1"}, ...]}
-- NES addresses nested JSON fields with "/", so slot N's colour is "stockItems/N/workpiece/type".
-- An empty slot has type "" and a slot that is being moved has no workpiece (NULL); both count as 0,
-- because Conditional() takes the default branch when its condition is not true (also when it is NULL).
-- Published on twin/stock, e.g.
--   {"ts":"2026-09-30T12:36:39.076Z","ts_ms":1790771799076,"white":2,"red":2,"blue":2}
--
-- Broker address (used by source and sink):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE STOCK(
    "ts" VARSIZED NOT NULL,
    "stockItems/0/workpiece/type" VARSIZED,
    "stockItems/1/workpiece/type" VARSIZED,
    "stockItems/2/workpiece/type" VARSIZED,
    "stockItems/3/workpiece/type" VARSIZED,
    "stockItems/4/workpiece/type" VARSIZED,
    "stockItems/5/workpiece/type" VARSIZED,
    "stockItems/6/workpiece/type" VARSIZED,
    "stockItems/7/workpiece/type" VARSIZED,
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
    "white" INT32 NOT NULL,
    "red" INT32 NOT NULL,
    "blue" INT32 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/stock' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts",
       CASTTOUNIXTS("ts") AS "ts_ms",
       Conditional("stockItems/0/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/1/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/2/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/3/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/4/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/5/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/6/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/7/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/8/workpiece/type" == 'WHITE', INT32(1), INT32(0))
       AS "white",
       Conditional("stockItems/0/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/1/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/2/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/3/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/4/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/5/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/6/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/7/workpiece/type" == 'RED', INT32(1), INT32(0))
         + Conditional("stockItems/8/workpiece/type" == 'RED', INT32(1), INT32(0))
       AS "red",
       Conditional("stockItems/0/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/1/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/2/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/3/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/4/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/5/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/6/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/7/workpiece/type" == 'BLUE', INT32(1), INT32(0))
         + Conditional("stockItems/8/workpiece/type" == 'BLUE', INT32(1), INT32(0))
       AS "blue"
FROM STOCK
INTO TWIN_STOCK;
