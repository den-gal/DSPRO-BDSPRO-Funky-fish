-- NFC reads at the DPS station via PLC/Node-RED; the topic has no timestamp. Payload shape not verified against the live broker.
CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE NFC_DS(
    "workpiece/id" VARSIZED,
    "workpiece/type" VARSIZED,
    "workpiece/state" VARSIZED
);

CREATE PHYSICAL SOURCE FOR NFC_DS TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "SOURCE"."SERVER_URI",
    'f/i/nfc/ds' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK NFC_DS_SINK(
    "workpiece_id" VARSIZED,
    "workpiece_type" VARSIZED,
    "workpiece_state" VARSIZED
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/factory_nfc_ds.jsonl' AS "SINK"."FILE_PATH",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT
    "workpiece/id" AS "workpiece_id",
    "workpiece/type" AS "workpiece_type",
    "workpiece/state" AS "workpiece_state"
FROM NFC_DS
INTO NFC_DS_SINK;
