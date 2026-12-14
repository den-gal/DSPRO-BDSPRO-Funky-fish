-- WP1 factory status: station states (f/i/state/<station>, about every 2 s per station) and the order
-- state (f/i/order, about once per second while an order runs) -> twin/factory_station_state, twin/factory_order.
-- All station updates are forwarded (active true AND false). While idle, the live factory sends
-- WAITING_FOR_ORDER with the time 1990-01-01: the time converts fine, so those messages are kept.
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

CREATE LOGICAL SOURCE STATION_STATE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "description" VARSIZED,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
);
CREATE PHYSICAL SOURCE FOR STATION_STATE TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/state/+' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_STATION_STATE(
    "ts" UINT64 NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "description" VARSIZED,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_station_state' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "station", "code", "description", "active", "target"
FROM STATION_STATE
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_STATION_STATE;

CREATE LOGICAL SOURCE ORDERS(
    "ts" VARSIZED NOT NULL,
    "state" VARSIZED NOT NULL,
    "type" VARSIZED
);
CREATE PHYSICAL SOURCE FOR ORDERS TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/order' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_ORDER(
    "ts" UINT64 NOT NULL,
    "state" VARSIZED NOT NULL,
    "type" VARSIZED
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_order' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "state", "type"
FROM ORDERS
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_ORDER;
