-- WP1 devices: controller broadcast (f/i/broadcast, rare keep-alive), NFC reads at the delivery station
-- (fl/i/nfc/ds: read directly off the TXT, carries "ts" and a nested "workpiece"; the PLC copy f/i/nfc/ds
-- has no ts in the test datasets) and the camera pan/tilt (i/ptu/pos)
-- -> twin/factory_broadcast, twin/factory_nfc_ds, twin/factory_ptu_pos.
-- NFC is published as twin/factory_nfc_ds because the WP2 units handle topic_name "factory_nfc_ds".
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

CREATE LOGICAL SOURCE BROADCAST(
    "ts" VARSIZED NOT NULL,
    "hardwareId" VARSIZED,
    "hardwareModel" VARSIZED,
    "softwareName" VARSIZED,
    "softwareVersion" VARSIZED,
    "message" VARSIZED
);
CREATE PHYSICAL SOURCE FOR BROADCAST TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/broadcast' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_BROADCAST(
    "ts" UINT64 NOT NULL,
    "hardwareId" VARSIZED,
    "hardwareModel" VARSIZED,
    "softwareName" VARSIZED,
    "softwareVersion" VARSIZED,
    "message" VARSIZED
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_broadcast' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "hardwareId", "hardwareModel", "softwareName", "softwareVersion", "message"
FROM BROADCAST
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_BROADCAST;

CREATE LOGICAL SOURCE NFC_DS(
    "ts" VARSIZED NOT NULL,
    "workpiece/id" VARSIZED,
    "workpiece/type" VARSIZED,
    "workpiece/state" VARSIZED
);
CREATE PHYSICAL SOURCE FOR NFC_DS TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'fl/i/nfc/ds' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_NFC_DS(
    "ts" UINT64 NOT NULL,
    "workpiece_id" VARSIZED,
    "workpiece_type" VARSIZED,
    "workpiece_state" VARSIZED
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_nfc_ds' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "workpiece/id" AS "workpiece_id", "workpiece/type" AS "workpiece_type", "workpiece/state" AS "workpiece_state"
FROM NFC_DS
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_NFC_DS;

CREATE LOGICAL SOURCE PTU_POS(
    "ts" VARSIZED NOT NULL,
    "pan" FLOAT64 NOT NULL,
    "tilt" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR PTU_POS TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'i/ptu/pos' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_PTU_POS(
    "ts" UINT64 NOT NULL,
    "pan" FLOAT64 NOT NULL,
    "tilt" FLOAT64 NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_ptu_pos' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "pan", "tilt"
FROM PTU_POS
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_PTU_POS;
