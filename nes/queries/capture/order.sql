-- Order-state tracking. Payload shape not verified against the live broker.
CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE ORDERS(
    "ts" VARSIZED,
    "state" VARSIZED,
    "type" VARSIZED
);

CREATE PHYSICAL SOURCE FOR ORDERS TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "SOURCE"."SERVER_URI",
    'f/i/order' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK ORDERS_SINK(
    "ts" VARSIZED,
    "state" VARSIZED,
    "type" VARSIZED
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/factory_order.jsonl' AS "SINK"."FILE_PATH",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT
    "ts",
    "state",
    "type"
FROM ORDERS
INTO ORDERS_SINK;
