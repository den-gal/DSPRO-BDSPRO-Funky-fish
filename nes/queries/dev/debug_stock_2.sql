-- Debug 2 for Q2. Query C: the full Q2 (all 9 slots, 3 colours, ts_ms) but into a file instead of MQTT.
-- Query D: only slots 0 and 1, sum of two Conditionals, into a file. Slot 1 (A2) is empty in TwoOrdersComplete.

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE STOCK_C(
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

CREATE PHYSICAL SOURCE FOR STOCK_C TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/stock' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK DEBUG_C(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "white" INT32 NOT NULL,
    "red" INT32 NOT NULL,
    "blue" INT32 NOT NULL
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/debug_stock_C.jsonl' AS "FILE_SINK"."FILE_PATH",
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
FROM STOCK_C
INTO DEBUG_C;

CREATE LOGICAL SOURCE STOCK_D("ts" VARSIZED NOT NULL, "stockItems/0/workpiece/type" VARSIZED, "stockItems/1/workpiece/type" VARSIZED);
CREATE PHYSICAL SOURCE FOR STOCK_D TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/stock' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);
CREATE SINK DEBUG_D("ts" VARSIZED NOT NULL, "slot0_type" VARSIZED, "slot1_type" VARSIZED, "white_0_1" INT32 NOT NULL) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/debug_stock_D.jsonl' AS "FILE_SINK"."FILE_PATH",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);
SELECT "ts",
       "stockItems/0/workpiece/type" AS "slot0_type",
       "stockItems/1/workpiece/type" AS "slot1_type",
       Conditional("stockItems/0/workpiece/type" == 'WHITE', INT32(1), INT32(0))
         + Conditional("stockItems/1/workpiece/type" == 'WHITE', INT32(1), INT32(0)) AS "white_0_1"
FROM STOCK_D INTO DEBUG_D;
