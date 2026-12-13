-- WP1 step 1 at the FACTORY (Wi-Fi TP-Link_8C59): station status from the live broker 192.168.0.10 into a JSON-lines file.
--
-- Run with nes-repl-embedded (single embedded worker, so no CREATE WORKER and no HOST settings).
-- Broker address:
--   home (Mosquitto in Docker on the Mac, NES in another container): tcp://192.168.0.10:1883
--   factory (TP-Link_8C59 Wi-Fi):                                    tcp://192.168.0.10:1883
--
-- Every station publishes on f/i/state/<station> about every 2 s; the "+" wildcard covers all six,
-- and the station name is inside the payload, e.g.
--   {"ts":"2026-11-02T11:22:03.121Z","station":"vgr","code":2,"description":"","active":true,"target":"mpo"}
-- Schema follows tests-datasets/CollectedDataSet/fisher_queries/station_state.sql (Van Hoa),
-- which produced fisher_sink/factory_station_state.jsonl from the live factory.

CREATE LOGICAL SOURCE STATION_STATE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "description" VARSIZED,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
);

CREATE PHYSICAL SOURCE FOR STATION_STATE TYPE MQTT SET(
    'tcp://192.168.0.10:1883' AS MQTT_SOURCE.SERVER_URI,
    'f/i/state/+' AS MQTT_SOURCE.TOPIC,
    2 AS MQTT_SOURCE.QOS,
    100 AS MQTT_SOURCE.FLUSH_INTERVAL_MS,
    'JSON' AS INPUT_FORMATTER."TYPE"
);

CREATE SINK STATION_STATE_FILE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "code" INT64 NOT NULL,
    "active" BOOLEAN NOT NULL,
    "target" VARSIZED
) TYPE File SET(
    '/tmp/nebulastream-public/wp1-out/factory_station_state_2026-11-23.jsonl' AS FILE_SINK.FILE_PATH,
    'JSON' AS OUTPUT_FORMATTER."TYPE"
);

SELECT "ts", "station", "code", "active", "target"
FROM STATION_STATE
INTO STATION_STATE_FILE;
