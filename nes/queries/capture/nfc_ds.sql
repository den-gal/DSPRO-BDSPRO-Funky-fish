-- NFC reads at the DPS station via PLC/Node-RED. The payload also carries a history array (ts and code per step), which this query does not record.
CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE NFC_DS(
    "ts" VARSIZED,
    "workpiece/id" VARSIZED,
    "workpiece/type" VARSIZED,
    "workpiece/state" VARSIZED
);

CREATE PHYSICAL SOURCE FOR NFC_DS TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/nfc/ds' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK NFC_DS_SINK(
    "ts" VARSIZED,
    "workpiece_id" VARSIZED,
    "workpiece_type" VARSIZED,
    "workpiece_state" VARSIZED
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/factory_nfc_ds.jsonl' AS "FILE_SINK"."FILE_PATH",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT
    "ts",
    "workpiece/id" AS "workpiece_id",
    "workpiece/type" AS "workpiece_type",
    "workpiece/state" AS "workpiece_state"
FROM NFC_DS
INTO NFC_DS_SINK;
