-- WP1 analytics idea 1 "Station utilization" (Analytics section).
-- Per 1-minute window and station: share of time the station was active, in percent.
-- Every station reports its status about every 2 s (f/i/state/<station>), so the share of messages with
-- active = true equals the share of time the station was active.
--   twin/analytics/utilization -> {"start_ms":...,"end_ms":...,"station":"mpo","active_pct":42.86,"samples":28}
-- One message per station and window (6 per minute). A window result is published once the first message
-- after the window's end has arrived (event time).
-- The inner SELECT converts "ts" to numbers for the window, drops the placeholder time 1601-01-01 and turns
-- "active" into 100 (active) or 0 (idle), so that AVG gives the percentage directly.
--
-- Broker address (used by the source and the sink):
--   set in .env: FACTORY_BROKER_URI for sources, TWIN_BROKER_URI for MQTT sinks. Submit via nes.render (nes/README.md).

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE STATION_UTIL(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "active" BOOLEAN NOT NULL
);
CREATE PHYSICAL SOURCE FOR STATION_UTIL TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/state/+' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK TWIN_UTILIZATION(
    "start_ms" UINT64 NOT NULL,
    "end_ms" UINT64 NOT NULL,
    "station" VARSIZED NOT NULL,
    "active_pct" FLOAT64 NOT NULL,
    "samples" UINT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${TWIN_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'twin/analytics/utilization' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

SELECT start AS "start_ms", end AS "end_ms", "station",
       AVG("active_val") AS "active_pct",
       COUNT("active_val") AS "samples"
FROM (SELECT CASTTOUNIXTS("ts") AS "ts_ms", "station",
             Conditional("active", 100.0, 0.0) AS "active_val"
      FROM STATION_UTIL
      WHERE "ts" != '1601-01-01T00:00:00.000Z')
GROUP BY "station"
WINDOW TUMBLING("ts_ms", SIZE 1 MINUTES)
INTO TWIN_UTILIZATION;
