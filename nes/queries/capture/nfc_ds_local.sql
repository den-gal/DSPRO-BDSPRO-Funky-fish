-- Same NFC reader, read directly off the TXT's I2C bus. Payload shape not verified against the live broker.
CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE NFC_DS_LOCAL(
    "ts" VARSIZED,
    "workpiece/id" VARSIZED,
    "workpiece/type" VARSIZED,
    "workpiece/state" VARSIZED
);

CREATE PHYSICAL SOURCE FOR NFC_DS_LOCAL TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'fl/i/nfc/ds' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK NFC_DS_LOCAL_SINK(
    "ts" VARSIZED,
    "workpiece_id" VARSIZED,
    "workpiece_type" VARSIZED,
    "workpiece_state" VARSIZED
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/factory_nfc_ds_local.jsonl' AS "FILE_SINK"."FILE_PATH",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT
    "ts",
    "workpiece/id" AS "workpiece_id",
    "workpiece/type" AS "workpiece_type",
    "workpiece/state" AS "workpiece_state"
FROM NFC_DS_LOCAL
INTO NFC_DS_LOCAL_SINK;
