-- Debug for Q2: which part of the stock query produces no output?
-- Query A only reads "ts" from f/i/stock, query B also reads the nested colour of slot 0.
-- Both write to files in wp1-out/, so no MQTT sink is involved.

CREATE LOGICAL SOURCE STOCK_A("ts" VARSIZED NOT NULL);
CREATE PHYSICAL SOURCE FOR STOCK_A TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/stock' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);
CREATE SINK DEBUG_A("ts" VARSIZED NOT NULL) TYPE File SET(
    '/tmp/nebulastream-public/wp1-out/debug_stock_A.jsonl' AS FILE_SINK.FILE_PATH,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);
SELECT "ts" FROM STOCK_A INTO DEBUG_A;

CREATE LOGICAL SOURCE STOCK_B("ts" VARSIZED NOT NULL, "stockItems/0/workpiece/type" VARSIZED);
CREATE PHYSICAL SOURCE FOR STOCK_B TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/stock' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);
CREATE SINK DEBUG_B("ts" VARSIZED NOT NULL, "slot0_type" VARSIZED, "slot0_white" INT32 NOT NULL) TYPE File SET(
    '/tmp/nebulastream-public/wp1-out/debug_stock_B.jsonl' AS FILE_SINK.FILE_PATH,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);
SELECT "ts",
       "stockItems/0/workpiece/type" AS "slot0_type",
       Conditional("stockItems/0/workpiece/type" == 'WHITE', INT32(1), INT32(0)) AS "slot0_white"
FROM STOCK_B INTO DEBUG_B;
