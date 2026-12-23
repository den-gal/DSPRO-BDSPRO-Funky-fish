-- Runs an image model on every camera frame. Needs the NES build of this repository:
-- DECODE_JPEG comes from nes/patches/decode-jpeg-function.patch.
--
-- DECODE_JPEG takes the "data" field of i/cam as it is (data URI, base64, JPEG), resizes the
-- picture and returns width * height * 3 float32 values in 0..1, rows first, RGB.
-- That is the input layout of the model below; another model needs its own size here.
--
-- "logits" is the raw float32 output of the model as base64, 1001 values for this model.
CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE CAM(
    "ts" VARSIZED NOT NULL,
    "data" VARSIZED NOT NULL
);

CREATE PHYSICAL SOURCE FOR CAM TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/cam' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE MODEL cam_model ('${CAM_MODEL_PATH}')
INPUT (pixels VARSIZED)
OUTPUT (logits VARSIZED);

CREATE SINK CAM_CLASSIFY_SINK(
    "ts" VARSIZED NOT NULL,
    "logits" VARSIZED NOT NULL
) TYPE File SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${NES_SINK_DIR}/cam_classify.jsonl' AS "FILE_SINK"."FILE_PATH",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT
    "ts",
    TO_BASE64(logits) AS "logits"
FROM MODEL_INFERENCE(
    cam_model,
    (SELECT "ts", DECODE_JPEG("data", 224, 224) AS pixels FROM CAM)
)
INTO CAM_CLASSIFY_SINK;
