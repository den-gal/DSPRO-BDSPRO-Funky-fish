-- WP4 camera control: turn the camera to the station that is active, with nothing but this query.
--   f/i/state/+ and i/ptu/pos -> o/ptu  {"ts":"...","cmd":"relmove_right","degree":71}
--
-- THIS QUERY MOVES THE CAMERA. Its sinks publish on o/ptu of ${CAMERA_CONTROL_BROKER_URI}, a placeholder of
-- its own so that a query cannot reach the real unit through FACTORY_BROKER_URI by accident.
--
-- How it works. The unit takes relative moves only, so "look at mpo" needs the current pose. Every station
-- reports "active" about every 2 s and the unit reports its pose about every 2 s; both go into one stream
-- and one 3 s window. Per window: the active station with the highest priority gives the wanted angle, the
-- pose messages give the angle the unit has, and the difference is the command. One query per axis.
--
-- Station table (pan and tilt as in NAMED_POSITIONS, factory_io/camera/ptu_position.py; tests/test_camera_control_query.py
-- checks that the two agree). A station is one number: priority * 1000 + angle + 100. MAX over the window
-- then picks the active station with the highest priority and carries its angle along.
--   station  priority  pan  tilt   pan code  tilt code
--   dso,dsi         6   25   -27       6125       6073
--   sld             5  -10   -29       5090       5071
--   mpo             4  -30   -30       4070       4070
--   hbw             3   80   -20       3180       3080
--   vgr             1   15   -20       1115       1080
-- vgr is lowest: while the gripper hands a piece to a station, both are active and the station wins.
--
-- Three things that look odd and are needed:
-- 1. Every aggregated value is kept positive (angle + 200, "no value" is 0). MAX over negative numbers
--    gave 0 on the NES build this was written against, which silently disabled the tilt axis.
-- 2. A command is sent only at the end of every second window ("end_ms" divisible by 6000) and only if all
--    pose messages of the window agree ("hi" = "lo"). The feed shows the old pose until a move is over, so
--    acting on every window would send the same move twice. The command stream itself cannot be used to
--    know that a move is under way: a window does not fire while one of its inputs is silent.
-- 3. The inner SELECTs drop the placeholder time 1601-01-01 like the twin queries do.
--
-- Consequence: the camera reacts 0 to 6 s after a station turns active, later than a script would.

CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);

CREATE LOGICAL SOURCE CAMERA_CONTROL_STATE(
    "ts" VARSIZED NOT NULL,
    "station" VARSIZED NOT NULL,
    "active" BOOLEAN NOT NULL
);
CREATE PHYSICAL SOURCE FOR CAMERA_CONTROL_STATE TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'f/i/state/+' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE LOGICAL SOURCE CAMERA_CONTROL_POSE(
    "ts" VARSIZED NOT NULL,
    "pan" FLOAT64 NOT NULL,
    "tilt" FLOAT64 NOT NULL
);
CREATE PHYSICAL SOURCE FOR CAMERA_CONTROL_POSE TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SOURCE"."HOST",
    '${FACTORY_BROKER_URI}' AS "MQTT_SOURCE"."SERVER_URI",
    'i/ptu/pos' AS "MQTT_SOURCE"."TOPIC",
    2 AS "MQTT_SOURCE"."QOS",
    100 AS "MQTT_SOURCE"."FLUSH_INTERVAL_MS",
    'JSON' AS "INPUT_FORMATTER"."TYPE"
);

CREATE SINK CAMERA_CONTROL_PAN(
    "ts" VARSIZED NOT NULL,
    "cmd" VARSIZED NOT NULL,
    "degree" INT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${CAMERA_CONTROL_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'o/ptu' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

CREATE SINK CAMERA_CONTROL_TILT(
    "ts" VARSIZED NOT NULL,
    "cmd" VARSIZED NOT NULL,
    "degree" INT64 NOT NULL
) TYPE MQTT SET(
    '${NES_WORKER_GRPC}' AS "SINK"."HOST",
    '${CAMERA_CONTROL_BROKER_URI}' AS "MQTT_SINK"."SERVER_URI",
    'o/ptu' AS "MQTT_SINK"."TOPIC",
    1 AS "MQTT_SINK"."QOS",
    'JSON' AS "OUTPUT_FORMATTER"."TYPE"
);

-- Pan: positive is to the right.
SELECT CASTFROMUNIXTS("end_ms") AS "ts",
       Conditional("want" > "have", VARSIZED('relmove_right'), VARSIZED('relmove_left')) AS "cmd",
       CASTTOTYPE(ROUND(ABS("want" - "have")) AS INT64) AS "degree"
FROM (SELECT "end_ms", "tgt", "hi", "lo",
             "tgt" - FLOOR("tgt" / 1000.0) * 1000.0 + 100.0 AS "want",
             "hi" AS "have"
      FROM (SELECT end AS "end_ms", MAX("tgt") AS "tgt", MAX("cur_hi") AS "hi", MIN("cur_lo") AS "lo"
            FROM (SELECT CASTTOUNIXTS("ts") AS "ts_ms",
                         Conditional(
                             "active" AND "station" = 'dso', 6125.0,
                             "active" AND "station" = 'dsi', 6125.0,
                             "active" AND "station" = 'sld', 5090.0,
                             "active" AND "station" = 'mpo', 4070.0,
                             "active" AND "station" = 'hbw', 3180.0,
                             "active" AND "station" = 'vgr', 1115.0,
                             0.0) AS "tgt",
                         0.0 AS "cur_hi", 1000.0 AS "cur_lo"
                  FROM CAMERA_CONTROL_STATE
                  WHERE "ts" != '1601-01-01T00:00:00.000Z'
                  UNION
                  SELECT CASTTOUNIXTS("ts") AS "ts_ms", 0.0 AS "tgt",
                         "pan" / 0.0112 + 200.0 AS "cur_hi", "pan" / 0.0112 + 200.0 AS "cur_lo"
                  FROM CAMERA_CONTROL_POSE)
            WINDOW TUMBLING("ts_ms", SIZE 3 SEC)))
WHERE "end_ms" % UINT64(6000) = UINT64(0)
  AND "tgt" > 0.5 AND "hi" > 1.0 AND "hi" = "lo"
  AND ABS("want" - "have") >= 1.0
INTO CAMERA_CONTROL_PAN;

-- Tilt: positive is up.
SELECT CASTFROMUNIXTS("end_ms") AS "ts",
       Conditional("want" > "have", VARSIZED('relmove_up'), VARSIZED('relmove_down')) AS "cmd",
       CASTTOTYPE(ROUND(ABS("want" - "have")) AS INT64) AS "degree"
FROM (SELECT "end_ms", "tgt", "hi", "lo",
             "tgt" - FLOOR("tgt" / 1000.0) * 1000.0 + 100.0 AS "want",
             "hi" AS "have"
      FROM (SELECT end AS "end_ms", MAX("tgt") AS "tgt", MAX("cur_hi") AS "hi", MIN("cur_lo") AS "lo"
            FROM (SELECT CASTTOUNIXTS("ts") AS "ts_ms",
                         Conditional(
                             "active" AND "station" = 'dso', 6073.0,
                             "active" AND "station" = 'dsi', 6073.0,
                             "active" AND "station" = 'sld', 5071.0,
                             "active" AND "station" = 'mpo', 4070.0,
                             "active" AND "station" = 'hbw', 3080.0,
                             "active" AND "station" = 'vgr', 1080.0,
                             0.0) AS "tgt",
                         0.0 AS "cur_hi", 1000.0 AS "cur_lo"
                  FROM CAMERA_CONTROL_STATE
                  WHERE "ts" != '1601-01-01T00:00:00.000Z'
                  UNION
                  SELECT CASTTOUNIXTS("ts") AS "ts_ms", 0.0 AS "tgt",
                         "tilt" / 0.0112 + 200.0 AS "cur_hi", "tilt" / 0.0112 + 200.0 AS "cur_lo"
                  FROM CAMERA_CONTROL_POSE)
            WINDOW TUMBLING("ts_ms", SIZE 3 SEC)))
WHERE "end_ms" % UINT64(6000) = UINT64(0)
  AND "tgt" > 0.5 AND "hi" > 1.0 AND "hi" = "lo"
  AND ABS("want" - "have") >= 1.0
INTO CAMERA_CONTROL_TILT;
