-- TXT controller identity/keep-alive; fires on connect, then rarely. Topic and payload shape not verified against the live broker.
CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE BROADCAST(
    "ts" VARSIZED,
    "hardwareId" VARSIZED,
    "hardwareModel" VARSIZED,
    "softwareName" VARSIZED,
    "softwareVersion" VARSIZED,
    "message" VARSIZED
);

CREATE PHYSICAL SOURCE FOR BROADCAST TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "SOURCE"."SERVER_URI",
    'f/i/broadcast' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK BROADCAST_SINK(
    "ts" VARSIZED,
    "hardwareId" VARSIZED,
    "hardwareModel" VARSIZED,
    "softwareName" VARSIZED,
    "softwareVersion" VARSIZED,
    "message" VARSIZED
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/factory_broadcast.jsonl' AS "SINK"."FILE_PATH",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT
    "ts",
    "hardwareId",
    "hardwareModel",
    "softwareName",
    "softwareVersion",
    "message"
FROM BROADCAST
INTO BROADCAST_SINK;
