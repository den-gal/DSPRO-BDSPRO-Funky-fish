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
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/broadcast' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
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
    '${NES_SINK_DIR}/factory_broadcast.jsonl' AS "FILE_SINK"."FILE_PATH",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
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
