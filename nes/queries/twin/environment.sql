-- WP1 Q3 "Environment" for the Digital Twin (panel "Environment Data").
-- i/bme680: t = temperature degC, h = humidity %, p = pressure hPa, iaq = air quality index, aq = IAQ accuracy 0-3
--   (rt, rh, gr are always 0 and are dropped), plus status labels -> twin/environment/bme680
-- i/ldr: br = brightness %, ldr = raw resistance (FLOAT64: the recorded datasets store it as 1136.0) -> twin/environment/ldr
-- Broker address (used by every source and sink in this file):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).
-- Every result carries the factory time twice: "ts" (original string) and "ts_ms" (Unix epoch milliseconds).
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.

-- Status labels "Good" / "Moderate" / "Warning". The thresholds are a first proposal and must be agreed
-- with the team (WP3 GUI); change only the numbers below:
--   iaq (Bosch BME680 air quality index, lower is better): <= 100 Good, <= 200 Moderate, else Warning
--   h   (humidity %):                                      30-60 Good, 20-70 Moderate, else Warning
--   t   (temperature degC):                                18-26 Good, 15-30 Moderate, else Warning
-- Live data quality: during a factory error (2026-11-30, gripper missed a workpiece) a station sent the placeholder
-- time "1601-01-01T00:00:00.000Z". CASTTOUNIXTS cannot convert times before 1970 and the whole query failed,
-- so every query drops messages with that placeholder time before converting "ts".

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE BME680(
    "ts" VARSIZED NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR BME680 TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/bme680' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_BME680(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL,
    "t_status" VARSIZED NOT NULL,
    "h_status" VARSIZED NOT NULL,
    "iaq_status" VARSIZED NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/environment/bme680' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "t", "h", "p", "iaq", "aq",
       Conditional("t" >= 18.0 AND "t" <= 26.0, VARSIZED('Good'),
                   "t" >= 15.0 AND "t" <= 30.0, VARSIZED('Moderate'),
                   VARSIZED('Warning')) AS "t_status",
       Conditional("h" >= 30.0 AND "h" <= 60.0, VARSIZED('Good'),
                   "h" >= 20.0 AND "h" <= 70.0, VARSIZED('Moderate'),
                   VARSIZED('Warning')) AS "h_status",
       Conditional("iaq" <= 100.0, VARSIZED('Good'),
                   "iaq" <= 200.0, VARSIZED('Moderate'),
                   VARSIZED('Warning')) AS "iaq_status"
FROM BME680
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_BME680;

CREATE LOGICAL SOURCE LDR(
    "ts" VARSIZED NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR LDR TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/ldr' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_LDR(
    "ts" VARSIZED NOT NULL,
    "ts_ms" UINT64 NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/environment/ldr' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT "ts", CASTTOUNIXTS("ts") AS "ts_ms", "br", "ldr"
FROM LDR
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO TWIN_LDR;
