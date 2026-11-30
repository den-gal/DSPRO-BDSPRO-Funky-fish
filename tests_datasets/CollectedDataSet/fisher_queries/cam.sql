-- Camera frames. "data" is a data URI holding a base64 encoded JPEG (data:image/jpeg;base64,...).
CREATE WORKER 'localhost:8080' SET ('localhost:19090' AS DATA);

CREATE LOGICAL SOURCE CAM(
    "ts" VARSIZED NOT NULL,
    "data" VARSIZED NOT NULL
);

CREATE PHYSICAL SOURCE FOR CAM TYPE MQTT SET(
    'localhost:8080' AS "SOURCE"."HOST",
    'tcp://localhost:11883' AS "SOURCE"."SERVER_URI",
    'i/cam' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK CAM_SINK(
    "ts" VARSIZED NOT NULL,
    "data" VARSIZED NOT NULL
) TYPE File SET(
    'localhost:8080' AS "SINK"."HOST",
    'fisher_sink/factory_cam.jsonl' AS "SINK"."FILE_PATH",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT
    "ts",
    "data"
FROM CAM
INTO CAM_SINK;
