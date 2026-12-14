-- WP1 stock: the 9 slots of the high-bay warehouse (f/i/stock, about every 2 s; slot index 0-8 = A1,A2,A3,B1..C3)
-- -> twin/factory_stock with slotN_location / slotN_workpiece_id / _type / _state per slot.
-- An empty slot has workpiece_id "0" and empty type/state; a slot whose workpiece is being moved
-- has no workpiece fields and an empty location (the fields are then null). Counting colours is left to the twin.
-- Output format = the WP2 / dataset format (tests_datasets/TestDatasets/dataset_description.txt):
--   the same field names as the factory_*.csv files, and "ts" as Unix epoch milliseconds (UINT64),
--   published on twin/<dataset name>, e.g. twin/factory_station_state. The WP2 topic parsers use
--   <dataset name> (without "twin/") as the signal's "topic_name".
-- Broker address (used by every source and sink in this file):
--   home (Mosquitto in Docker on the Mac, NES in another container): tcp://host.docker.internal:1883
--   factory (TP-Link_8C59 Wi-Fi):                                    tcp://192.168.0.10:1883 (sources only)
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.
-- Live data quality: during a factory error (2026-11-30) a station sent the placeholder time
-- "1601-01-01T00:00:00.000Z". CASTTOUNIXTS cannot convert times before 1970 and the whole query failed,
-- so every query drops messages with that placeholder time before converting "ts".

CREATE LOGICAL SOURCE STOCK(
    "ts" VARSIZED NOT NULL,
    "stockItems/0/location" VARSIZED,
    "stockItems/0/workpiece/id" VARSIZED,
    "stockItems/0/workpiece/type" VARSIZED,
    "stockItems/0/workpiece/state" VARSIZED,
    "stockItems/1/location" VARSIZED,
    "stockItems/1/workpiece/id" VARSIZED,
    "stockItems/1/workpiece/type" VARSIZED,
    "stockItems/1/workpiece/state" VARSIZED,
    "stockItems/2/location" VARSIZED,
    "stockItems/2/workpiece/id" VARSIZED,
    "stockItems/2/workpiece/type" VARSIZED,
    "stockItems/2/workpiece/state" VARSIZED,
    "stockItems/3/location" VARSIZED,
    "stockItems/3/workpiece/id" VARSIZED,
    "stockItems/3/workpiece/type" VARSIZED,
    "stockItems/3/workpiece/state" VARSIZED,
    "stockItems/4/location" VARSIZED,
    "stockItems/4/workpiece/id" VARSIZED,
    "stockItems/4/workpiece/type" VARSIZED,
    "stockItems/4/workpiece/state" VARSIZED,
    "stockItems/5/location" VARSIZED,
    "stockItems/5/workpiece/id" VARSIZED,
    "stockItems/5/workpiece/type" VARSIZED,
    "stockItems/5/workpiece/state" VARSIZED,
    "stockItems/6/location" VARSIZED,
    "stockItems/6/workpiece/id" VARSIZED,
    "stockItems/6/workpiece/type" VARSIZED,
    "stockItems/6/workpiece/state" VARSIZED,
    "stockItems/7/location" VARSIZED,
    "stockItems/7/workpiece/id" VARSIZED,
    "stockItems/7/workpiece/type" VARSIZED,
    "stockItems/7/workpiece/state" VARSIZED,
    "stockItems/8/location" VARSIZED,
    "stockItems/8/workpiece/id" VARSIZED,
    "stockItems/8/workpiece/type" VARSIZED,
    "stockItems/8/workpiece/state" VARSIZED
);
CREATE PHYSICAL SOURCE FOR STOCK TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/stock' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_STOCK(
    "ts" UINT64 NOT NULL,
    "slot0_location" VARSIZED,
    "slot0_workpiece_id" VARSIZED,
    "slot0_workpiece_type" VARSIZED,
    "slot0_workpiece_state" VARSIZED,
    "slot1_location" VARSIZED,
    "slot1_workpiece_id" VARSIZED,
    "slot1_workpiece_type" VARSIZED,
    "slot1_workpiece_state" VARSIZED,
    "slot2_location" VARSIZED,
    "slot2_workpiece_id" VARSIZED,
    "slot2_workpiece_type" VARSIZED,
    "slot2_workpiece_state" VARSIZED,
    "slot3_location" VARSIZED,
    "slot3_workpiece_id" VARSIZED,
    "slot3_workpiece_type" VARSIZED,
    "slot3_workpiece_state" VARSIZED,
    "slot4_location" VARSIZED,
    "slot4_workpiece_id" VARSIZED,
    "slot4_workpiece_type" VARSIZED,
    "slot4_workpiece_state" VARSIZED,
    "slot5_location" VARSIZED,
    "slot5_workpiece_id" VARSIZED,
    "slot5_workpiece_type" VARSIZED,
    "slot5_workpiece_state" VARSIZED,
    "slot6_location" VARSIZED,
    "slot6_workpiece_id" VARSIZED,
    "slot6_workpiece_type" VARSIZED,
    "slot6_workpiece_state" VARSIZED,
    "slot7_location" VARSIZED,
    "slot7_workpiece_id" VARSIZED,
    "slot7_workpiece_type" VARSIZED,
    "slot7_workpiece_state" VARSIZED,
    "slot8_location" VARSIZED,
    "slot8_workpiece_id" VARSIZED,
    "slot8_workpiece_type" VARSIZED,
    "slot8_workpiece_state" VARSIZED
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_stock' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts",
       "stockItems/0/location" AS "slot0_location",
       "stockItems/0/workpiece/id" AS "slot0_workpiece_id",
       "stockItems/0/workpiece/type" AS "slot0_workpiece_type",
       "stockItems/0/workpiece/state" AS "slot0_workpiece_state",
       "stockItems/1/location" AS "slot1_location",
       "stockItems/1/workpiece/id" AS "slot1_workpiece_id",
       "stockItems/1/workpiece/type" AS "slot1_workpiece_type",
       "stockItems/1/workpiece/state" AS "slot1_workpiece_state",
       "stockItems/2/location" AS "slot2_location",
       "stockItems/2/workpiece/id" AS "slot2_workpiece_id",
       "stockItems/2/workpiece/type" AS "slot2_workpiece_type",
       "stockItems/2/workpiece/state" AS "slot2_workpiece_state",
       "stockItems/3/location" AS "slot3_location",
       "stockItems/3/workpiece/id" AS "slot3_workpiece_id",
       "stockItems/3/workpiece/type" AS "slot3_workpiece_type",
       "stockItems/3/workpiece/state" AS "slot3_workpiece_state",
       "stockItems/4/location" AS "slot4_location",
       "stockItems/4/workpiece/id" AS "slot4_workpiece_id",
       "stockItems/4/workpiece/type" AS "slot4_workpiece_type",
       "stockItems/4/workpiece/state" AS "slot4_workpiece_state",
       "stockItems/5/location" AS "slot5_location",
       "stockItems/5/workpiece/id" AS "slot5_workpiece_id",
       "stockItems/5/workpiece/type" AS "slot5_workpiece_type",
       "stockItems/5/workpiece/state" AS "slot5_workpiece_state",
       "stockItems/6/location" AS "slot6_location",
       "stockItems/6/workpiece/id" AS "slot6_workpiece_id",
       "stockItems/6/workpiece/type" AS "slot6_workpiece_type",
       "stockItems/6/workpiece/state" AS "slot6_workpiece_state",
       "stockItems/7/location" AS "slot7_location",
       "stockItems/7/workpiece/id" AS "slot7_workpiece_id",
       "stockItems/7/workpiece/type" AS "slot7_workpiece_type",
       "stockItems/7/workpiece/state" AS "slot7_workpiece_state",
       "stockItems/8/location" AS "slot8_location",
       "stockItems/8/workpiece/id" AS "slot8_workpiece_id",
       "stockItems/8/workpiece/type" AS "slot8_workpiece_type",
       "stockItems/8/workpiece/state" AS "slot8_workpiece_state"
FROM STOCK
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_STOCK;
