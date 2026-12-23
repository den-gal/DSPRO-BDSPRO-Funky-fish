-- WP1 analytics idea 4 "Environment trends" (Analytics section / history charts).
-- Per 1-minute window (change SIZE to 10 MINUTES for coarser history): average, minimum and maximum of temperature, humidity, pressure and air quality (BME680)
-- and of brightness (LDR), plus the number of samples in the window.
--   twin/analytics/environment -> {"start_ms":...,"end_ms":...,"t_avg":23.7,"t_min":23.5,"t_max":23.9,...,"samples":12}
--   twin/analytics/brightness  -> {"start_ms":...,"end_ms":...,"br_avg":98.4,"br_min":98.3,"br_max":98.5,"samples":10}
-- A window result is published once the first message after the window's end has arrived (event time),
-- so a 1-minute window appears about 1 minute after it started.
-- The window needs a numeric time: the inner SELECT converts "ts" with CASTTOUNIXTS and drops the
-- placeholder time 1601-01-01 that the factory sent during a failure (it cannot be converted).
--
-- Broker address (used by every source and sink in this file):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE BME680_TREND(
    "ts" VARSIZED NOT NULL,
    "t" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR BME680_TREND TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/bme680' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_ENV_TRENDS(
    "start_ms" UINT64 NOT NULL,
    "end_ms" UINT64 NOT NULL,
    "t_avg" FLOAT64 NOT NULL,
    "t_min" FLOAT64 NOT NULL,
    "t_max" FLOAT64 NOT NULL,
    "h_avg" FLOAT64 NOT NULL,
    "h_min" FLOAT64 NOT NULL,
    "h_max" FLOAT64 NOT NULL,
    "p_avg" FLOAT64 NOT NULL,
    "p_min" FLOAT64 NOT NULL,
    "p_max" FLOAT64 NOT NULL,
    "iaq_avg" FLOAT64 NOT NULL,
    "iaq_min" FLOAT64 NOT NULL,
    "iaq_max" FLOAT64 NOT NULL,
    "samples" UINT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/analytics/environment' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT start AS "start_ms", end AS "end_ms",
       AVG("t") AS "t_avg", MIN("t") AS "t_min", MAX("t") AS "t_max",
       AVG("h") AS "h_avg", MIN("h") AS "h_min", MAX("h") AS "h_max",
       AVG("p") AS "p_avg", MIN("p") AS "p_min", MAX("p") AS "p_max",
       AVG("iaq") AS "iaq_avg", MIN("iaq") AS "iaq_min", MAX("iaq") AS "iaq_max",
       COUNT("t") AS "samples"
FROM (SELECT CASTTOUNIXTS("ts") AS "ts_ms", "t", "h", "p", "iaq"
      FROM BME680_TREND
      WHERE "ts" != '1601-01-01T00:00:00.000Z')
WINDOW TUMBLING("ts_ms", SIZE 1 MINUTES)
INTO TWIN_ENV_TRENDS;

CREATE LOGICAL SOURCE LDR_TREND(
    "ts" VARSIZED NOT NULL,
    "br" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR LDR_TREND TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/ldr' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_BRIGHTNESS_TRENDS(
    "start_ms" UINT64 NOT NULL,
    "end_ms" UINT64 NOT NULL,
    "br_avg" FLOAT64 NOT NULL,
    "br_min" FLOAT64 NOT NULL,
    "br_max" FLOAT64 NOT NULL,
    "samples" UINT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/analytics/brightness' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT start AS "start_ms", end AS "end_ms",
       AVG("br") AS "br_avg", MIN("br") AS "br_min", MAX("br") AS "br_max",
       COUNT("br") AS "samples"
FROM (SELECT CASTTOUNIXTS("ts") AS "ts_ms", "br"
      FROM LDR_TREND
      WHERE "ts" != '1601-01-01T00:00:00.000Z')
WINDOW TUMBLING("ts_ms", SIZE 1 MINUTES)
INTO TWIN_BRIGHTNESS_TRENDS;
