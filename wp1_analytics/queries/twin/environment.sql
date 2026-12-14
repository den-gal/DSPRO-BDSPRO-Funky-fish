-- WP1 environment: i/bme680 (t degC, rt, h %, rh, p hPa, iaq, aq 0-3, gr) -> twin/factory_bme680,
-- plus status labels for the GUI (extra fields, ignored by WP2); i/ldr (br %, ldr) -> twin/factory_ldr.
-- Status labels "Good" / "Moderate" / "Warning" (first proposal, to be agreed with WP3):
--   iaq (lower is better): <= 100 Good, <= 200 Moderate, else Warning
--   h   (humidity %):     30-60 Good, 20-70 Moderate, else Warning
--   t   (degC):           18-26 Good, 15-30 Moderate, else Warning
-- Output format = the WP2 / dataset format (tests_datasets/TestDatasets/dataset_description.txt):
--   the same field names as the factory_*.csv files, and "ts" as Unix epoch milliseconds (UINT64),
--   published on twin/<dataset name>, e.g. twin/factory_station_state. The WP2 topic parsers use
--   <dataset name> (without "twin/") as the signal's "topic_name".
-- Broker address (used by every source and sink in this file):
--   home (Mosquitto in Docker on the Mac, NES in another container): tcp://host.docker.internal:1883
--   factory (TP-Link_8C59 Wi-Fi):                                    tcp://192.168.0.10:1883 (sources only)
-- NES may put several result lines into one MQTT message: split the payload by lines before json.loads.
-- Live data quality: during a factory error (2026-11-30) a station sent the placeholder time
-- "1601-01-01T00:00:00.000Z". CASTTOUNIXTS cannot convert times before 1970 and the whole query failed,
-- so every query drops messages with that placeholder time before converting "ts".

CREATE LOGICAL SOURCE BME680(
    "ts" VARSIZED NOT NULL,
    "t" FLOAT64 NOT NULL,
    "rt" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "rh" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL,
    "gr" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR BME680 TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'i/bme680' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_BME680(
    "ts" UINT64 NOT NULL,
    "t" FLOAT64 NOT NULL,
    "rt" FLOAT64 NOT NULL,
    "h" FLOAT64 NOT NULL,
    "rh" FLOAT64 NOT NULL,
    "p" FLOAT64 NOT NULL,
    "iaq" FLOAT64 NOT NULL,
    "aq" UINT64 NOT NULL,
    "gr" FLOAT64 NOT NULL,
    "t_status" VARSIZED NOT NULL,
    "h_status" VARSIZED NOT NULL,
    "iaq_status" VARSIZED NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_bme680' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "t", "rt", "h", "rh", "p", "iaq", "aq", "gr",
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
INTO FACTORY_BME680;

CREATE LOGICAL SOURCE LDR(
    "ts" VARSIZED NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR LDR TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SOURCE.SERVER_URI,
    'i/ldr' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK FACTORY_LDR(
    "ts" UINT64 NOT NULL,
    "br" FLOAT64 NOT NULL,
    "ldr" FLOAT64 NOT NULL
) TYPE MQTT SET(
    'tcp://host.docker.internal:1883' AS MQTT_SINK.SERVER_URI,
    'twin/factory_ldr' AS MQTT_SINK.TOPIC,
    1 AS MQTT_SINK.QOS,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT CASTTOUNIXTS("ts") AS "ts", "br", "ldr"
FROM LDR
WHERE "ts" != '1601-01-01T00:00:00.000Z'
INTO FACTORY_LDR;
