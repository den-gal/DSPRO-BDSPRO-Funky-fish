-- WP1 Q3 "Environment" for the Digital Twin (panel "Environment Data").
-- i/bme680: t = temperature degC, h = humidity %, p = pressure hPa, iaq = air quality index, aq = IAQ accuracy 0-3
--   (rt, rh, gr are always 0 and are dropped) -> twin/environment/bme680
-- i/ldr: br = brightness %, ldr = raw resistance (FLOAT64: the recorded datasets store it as 1136.0) -> twin/environment/ldr
-- Both sensors publish about once a minute.
-- Broker address (used by every source and sink in this file):
--   home (Mosquitto in Docker on the Mac, NES in another container): tcp://host.docker.internal:1883
--   factory (TP-Link_8C59 Wi-Fi):                                    tcp://192.168.0.10:1883
-- Every result carries the factory time twice: "ts" (original string) and "ts_ms" (Unix epoch milliseconds).
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.

CREATE LOGICAL SOURCE BME680(
    "ts" VARSIZED NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR BME680 TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SOURCE"."SERVER_URI",
    'i/bme680' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_BME680(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SINK"."SERVER_URI",
    'twin/environment/bme680' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "t", "h", "p", "iaq", "aq"
FROM BME680
INTO TWIN_BME680;

CREATE LOGICAL SOURCE LDR(
    "ts" VARSIZED NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR LDR TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SOURCE"."SERVER_URI",
    'i/ldr' AS "SOURCE"."TOPIC",
    2 AS "SOURCE"."QOS",
    100 AS "SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_LDR(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS "SINK"."SERVER_URI",
    'twin/environment/ldr' AS "SINK"."TOPIC",
    1 AS "SINK"."QOS",
    'JSON' AS "SINK"."OUTPUT_FORMAT"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "br", "ldr"
FROM LDR
INTO TWIN_LDR;
