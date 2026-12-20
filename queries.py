OR_R_AREA_INFORMATION_REPORT="""
SELECT PTES.AREA_NAME PTES_NAME,
       PTES.AREA_NO   PTEST_CODE,
       ESP.AREA_NAME  ESP_NAME,
       ESP.AREA_NO    ESP_CODE,
       SUB.AREA_NAME  SUBSTATION_NAME,
       SUB.AREA_NO    SUBSTATION_CODE,
       FEB.AREA_NAME  FEEDER_NAME,
       FEB.AREA_NO  FEEDER_CODE,
       TR.AREA_NAME   TR_NAME,
       TR.AREA_NO     TR_CODE,
       AM.MANAGER_NAME managerName,
       AM.MOBILE       mobile,
       AM.EMAIL        email,
       AMA.AREA_NAME managerAreaName,
       AM.DESCRIPTION  description,
       DECODE(TR.TR_TYPE , 1, 'customer', 2, 'esp', 3, 'no_owner', 4, 'virtual', 'boshqa') AS trType
FROM AMI.C_AR_AREA PTES
         INNER JOIN AMI.C_AR_AREA ESP ON PTES.AREA_ID = ESP.AREA_PARENT AND PTES.AREA_TYPE_ID = 2 AND ESP.AREA_TYPE_ID = 10
         INNER JOIN AMI.C_AR_AREA SUB ON SUB.AREA_PARENT = ESP.AREA_ID AND SUB.AREA_TYPE_ID = 12
         INNER JOIN AMI.C_AR_AREA FEB ON FEB.AREA_PARENT = SUB.AREA_ID AND FEB.AREA_TYPE_ID = 13
         INNER JOIN AMI.C_AR_AREA TR ON TR.AREA_PARENT = FEB.AREA_ID AND TR.AREA_TYPE_ID = 11
        LEFT JOIN AMI.C_AR_RESPONSIBLE_AREA RA ON RA.AREA_ID = TR.AREA_ID
        LEFT JOIN AMI.C_AR_AREA_MANAGER AM ON RA.MANAGER_ID = AM.MANAGER_ID
        LEFT JOIN AMI.C_AR_AREA AMA ON AMA.AREA_ID = AM.ADMIN_AREA_ID
where TR.COMPANY_TYPE_ID = 2
"""



PG_CAS_AREA_INFORMATION_INSERT = """
INSERT INTO adms.cas_area_information_report (
    ptes_name, ptes_code, esp_name, esp_code,
    substation_name, substation_code, feeder_name, feeder_code,
    tr_name, tr_code, manager_name, mobile, email,
    manager_area_name, description, tr_type,
    operation_date, insert_time
) VALUES %s
"""



OR_R_CAS_ALL_AREAS_INFORMATION = """
SELECT
      ca.AREA_ID,
       AMI.FUNC_GET_SOATO_FROM_AREA_ID(ca.AREA_ID) soato,
       ca.AREA_NO,
       ca.AREA_NAME,
       ca.FULL_NAME ,
       caat.ARAE_IMAGE_URL  AS AREA_TYPE,
       cp.AREA_ID PARENT_AREA_ID,
       cp.AREA_NO           AS PARENT_AREA_NO,
       cp.AREA_NAME         AS PARENT_AREA_NAME,
       cpat.ARAE_IMAGE_URL  AS PARENT_AREA_TYPE,
       caac.LATITUDE,
       caac.LONGITUDE,
       DECODE(ca.TR_TYPE , 1, 'customer', 2, 'esp', 3, 'no_owner', 4, 'virtual', null) AS TR_TYPE
FROM AMI.C_AR_AREA ca
LEFT JOIN AMI.C_AR_AREA cp
       ON cp.AREA_ID = ca.AREA_PARENT
LEFT JOIN AMI.C_AR_AREA cgp
       ON cgp.AREA_ID = cp.AREA_PARENT
LEFT JOIN AMI.C_AR_AREA_TYPE caat
       ON caat.AREA_TYPE_ID = ca.AREA_TYPE_ID
      AND (caat.PARENT_AREA_TYPE_ID = cp.AREA_TYPE_ID
           OR (caat.PARENT_AREA_TYPE_ID IS NULL AND cp.AREA_ID IS NULL))
LEFT JOIN AMI.C_AR_AREA_TYPE cpat
       ON cpat.AREA_TYPE_ID = cp.AREA_TYPE_ID
      AND (cpat.PARENT_AREA_TYPE_ID = cgp.AREA_TYPE_ID
           OR (cpat.PARENT_AREA_TYPE_ID IS NULL AND cgp.AREA_ID IS NULL))
LEFT JOIN AMI.C_AR_AREA_COORDINATE caac
       ON caac.AREA_ID = ca.AREA_ID
"""



PG_CAS_ALL_AREAS_INFORMATION_INSERT = """
INSERT INTO adms.cas_all_areas_information (
    area_id, soato, area_no, area_name, full_name, area_type,
    parent_area_id, parent_area_no, parent_area_name, parent_area_type,
    latitude, longitude, tr_type,
    operation_date, insert_time
) VALUES %s
"""



PG_WEATHER_API_CONFIG = """
SELECT config_id, url, daily_limit, default_lat, default_lon, default_city_name,
       current_leftover_limit, last_run_date, request_interval_minutes
FROM adms.weather_api_config
WHERE is_active = true
ORDER BY config_id
LIMIT 1
FOR UPDATE
"""



PG_WEATHER_LATEST_POINT = """
SELECT max(update_time)
FROM adms.weather_history
WHERE area_id IS NULL
  AND lat = %s
  AND lon = %s
"""



PG_WEATHER_API_CONFIG_UPDATE = """
UPDATE adms.weather_api_config
SET current_leftover_limit = %s,
    last_run_date = %s,
    last_run_time = %s,
    last_response_status_code = %s,
    update_time = now()
WHERE config_id = %s
"""



PG_WEATHER_API_CONFIG_HISTORY_INSERT = """
INSERT INTO adms.weather_api_config_history (
    config_id, action, name, url, daily_limit, default_lat, default_lon,
    default_city_name, is_active, request_interval_minutes,
    current_leftover_limit, last_run_date, last_run_time, last_response_status_code,
    change_user_id, change_time
)
SELECT config_id, 'RUN', name, url, daily_limit, default_lat, default_lon,
       default_city_name, is_active, request_interval_minutes,
       current_leftover_limit, last_run_date, last_run_time, last_response_status_code,
       NULL, now()
FROM adms.weather_api_config
WHERE config_id = %s
"""



PG_WEATHER_HISTORY_INSERT = """
INSERT INTO adms.weather_history (
    area_id, city_name, lat, lon, weather_time, sunrise, sunset,
    temp, feels_like, pressure, humidity, dew_point, uvi,
    clouds, visibility, wind_speed, wind_deg, wind_gust,
    rain_1h, snow_1h, condition_id, condition_main,
    condition_description, condition_icon, alerts, raw_response,
    create_time, update_time
) VALUES (
    %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s,
    %s, %s, %s, %s,
    %s, %s, %s, %s,
    %s, %s
)
"""



PG_WEATHER_AREA_POINTS = """
SELECT area_id,latitude,longitude
  FROM adms.cas_all_areas_information t
 WHERE t.operation_date = (SELECT t2.operation_date
                             FROM adms.cas_all_areas_information t2
                            ORDER BY t2.operation_date DESC
                            LIMIT 1) AND area_type IN ('esp','ptes')
AND latitude IS NOT NULL AND longitude IS NOT null
"""



PG_WEATHER_AREAS_LATEST = """
SELECT area_id, max(update_time)
FROM adms.weather_history
WHERE area_id IS NOT NULL
GROUP BY area_id
"""



PG_WEATHER_AREA_LATEST = """
SELECT max(update_time)
FROM adms.weather_history
WHERE area_id = %s
"""


OR_R_FEEDER_ON_OFF_STATUS = """
WITH area AS (
    SELECT /*+ MATERIALIZE */
           caa.AREA_ID,
           caa.AREA_PARENT,
           DECODE(cac.NETWORK_STATUS, NULL, 'Unknown', 0, 'Offline', 1, 'Online', 'Other') AS STATUS
    FROM ami.C_AR_CONCENTRATOR cac
    LEFT JOIN ami.C_AR_COMM_PNT cm ON cac.COMM_PNT_ID = cm.COMM_PNT_ID
    LEFT JOIN ami.C_AR_AREA caa    ON cm.FULL_AREA_ID = caa.FULL_AREA_ID
    WHERE cac.DEV_STATUS IN (2, 4, 3)
),
meters AS (
    SELECT mp.AREA_ID,
           COUNT(CASE WHEN mp.CONSUME_TYPE = 1 THEN 1 END) AS Y,
           COUNT(CASE WHEN mp.CONSUME_TYPE = 6 THEN 1 END) AS A,
           COUNT(*)
             - COUNT(CASE WHEN mp.CONSUME_TYPE = 1 THEN 1 END)
             - COUNT(CASE WHEN mp.CONSUME_TYPE = 6 THEN 1 END) AS B
    FROM ami.c_ar_meter_pnt mp
    WHERE mp.INSTALL_METER_NO IS NOT NULL
      AND mp.AREA_ID IN (SELECT AREA_ID FROM area)
    GROUP BY mp.AREA_ID
)
SELECT a.AREA_PARENT,
       COUNT(CASE WHEN a.STATUS = 'Online'  THEN 1 END)                  AS "Online",
       COUNT(CASE WHEN a.STATUS = 'Offline' THEN 1 END)                  AS "Offline",
       COUNT(CASE WHEN a.STATUS NOT IN ('Online', 'Offline') THEN 1 END) AS "Other",
       SUM(m.Y)                                                          AS Y,
       SUM(m.A)                                                          AS A,
       SUM(m.B)                                                          AS B,
       SUM(CASE WHEN a.STATUS = 'Offline' THEN m.Y END)                  AS Y_offline,
       SUM(CASE WHEN a.STATUS = 'Offline' THEN m.A END)                  AS A_offline,
       SUM(CASE WHEN a.STATUS = 'Offline' THEN m.B END)                  AS B_offline
FROM area a
LEFT JOIN meters m ON a.AREA_ID = m.AREA_ID
GROUP BY a.AREA_PARENT
ORDER BY a.AREA_PARENT
"""



PG_FEEDER_ON_OFF_STATUS_INSERT = """
INSERT INTO adms.feeder_on_off_status (
    area_parent, online, offline, other,
    ulgurji, aholi, balans,
    ulgurji_offline, aholi_offline, balans_offline,
    operation_date, insert_time
) VALUES %s
"""


OR_R_TR_OFF_STATUS = """
WITH area AS (
    SELECT /*+ MATERIALIZE */ caa.AREA_ID, caa.FULL_AREA_ID,
           count(CASE WHEN cac.NETWORK_STATUS = 0 THEN 1 ELSE NULL END) AS OFFLINE_CNT
    FROM ami.C_AR_CONCENTRATOR cac
    LEFT JOIN ami.C_AR_COMM_PNT cm ON cac.COMM_PNT_ID = cm.COMM_PNT_ID
    LEFT JOIN ami.C_AR_AREA caa    ON cm.FULL_AREA_ID = caa.FULL_AREA_ID
    WHERE cac.DEV_STATUS IN (2, 4, 3)
    GROUP BY caa.AREA_ID, caa.FULL_AREA_ID
    HAVING count(CASE WHEN cac.NETWORK_STATUS = 0 THEN 1 ELSE NULL END) > 0
),
meters AS (
    SELECT mp.AREA_ID,
           count(CASE WHEN mp.CONSUME_TYPE = 1 THEN 1 ELSE NULL END) AS Y,
           count(CASE WHEN mp.CONSUME_TYPE = 6 THEN 1 ELSE NULL END) AS A,
           count(*) - count(CASE WHEN mp.CONSUME_TYPE = 1 THEN 1 ELSE NULL END)
                    - count(CASE WHEN mp.CONSUME_TYPE = 6 THEN 1 ELSE NULL END) AS B
    FROM ami.c_ar_meter_pnt mp
    WHERE mp.INSTALL_METER_NO IS NOT NULL
      AND mp.AREA_ID IN (SELECT AREA_ID FROM area)
    GROUP BY mp.AREA_ID
)
SELECT a.AREA_ID,
       TO_NUMBER(REGEXP_SUBSTR(a.FULL_AREA_ID, '[^/]+', 1, 2)) AS PTES_ID,
       TO_NUMBER(REGEXP_SUBSTR(a.FULL_AREA_ID, '[^/]+', 1, 3)) AS ESP_ID,
       TO_NUMBER(REGEXP_SUBSTR(a.FULL_AREA_ID, '[^/]+', 1, 4)) AS SUB_ID,
       TO_NUMBER(REGEXP_SUBSTR(a.FULL_AREA_ID, '[^/]+', 1, 5)) AS FEEDER_ID,
       a.OFFLINE_CNT AS "Offline",
       m.Y AS Y_offline, m.A AS A_offline, m.B AS B_offline
FROM area a
LEFT JOIN meters m ON a.AREA_ID = m.AREA_ID
ORDER BY a.AREA_ID
"""


PG_TR_OFF_STATUS_INSERT = """
INSERT INTO adms.tr_off_status (
    area_id, ptes_id, esp_id, sub_id, feeder_id, offline,
    ulgurji_offline, aholi_offline, balans_offline,
    operation_date, insert_time
) VALUES %s
"""


OR_R_TR_LOAD_PROFILE = """
WITH lp AS (
SELECT *
FROM AMI.M_REPORT_TR_LOAD_PROFILE M
    WHERE M.FREEZE_DATE >= TRUNC(SYSDATE) - 1
  AND M.FREEZE_DATE < TRUNC(SYSDATE))
SELECT
    CAA.AREA_ID
    , TO_NUMBER(REGEXP_SUBSTR(CAA.FULL_AREA_ID, '[^/]+', 1, 2)) AS PTES_ID
    , TO_NUMBER(REGEXP_SUBSTR(CAA.FULL_AREA_ID, '[^/]+', 1, 3)) AS ESP_ID
    , TO_NUMBER(REGEXP_SUBSTR(CAA.FULL_AREA_ID, '[^/]+', 1, 4)) AS SUB_ID
    , TO_NUMBER(REGEXP_SUBSTR(CAA.FULL_AREA_ID, '[^/]+', 1, 5)) AS FEEDER_ID
    , CAA.AREA_NAME tr_NAME
    , DECODE(CAA.TR_TYPE, 1, 'customer', 2, 'esp', 3, 'no_owner', 4, 'virtual', NULL) AS TR_TYPE
    , M.INSTALL_METER_NO BALANCE_METER
    , COALESCE(C.aholi, 0) AS aholi
    , COALESCE(C.ulgurji, 0) AS ulgurji
    , COALESCE(C.balans, 0) AS balans
    , COALESCE(ct.ct_mult, 1) * COALESCE(pt.pt_mult, 1) AS TOTAL_RATIO
    ,lp.FREEZE_DATE,
       lp.TR_POWER AS TR_POWER,
       lp.POWER_FACTORY,
       lp.POWER_FACTORY_A,
       lp.POWER_FACTORY_B,
       lp.POWER_FACTORY_C,
       lp.TR_LOAD_PROFILE,
       lp.AVG_CURRENT_L1,
       lp.AVG_CURRENT_L2,
       lp.AVG_CURRENT_L3,
       lp.AVG_VOLTAGE_L1,
       lp.AVG_VOLTAGE_L2,
       lp.AVG_VOLTAGE_L3
FROM
    AMI.C_AR_AREA CAA
LEFT JOIN AMI.C_AR_METER_PNT M ON CAA.AREA_ID = M.AREA_ID AND M.INSTALL_METER_NO IS NOT NULL AND M.IS_GM = 1
LEFT JOIN AMI.c_ar_ct ct  ON ct.ct_id = M.RATE_CURRENT
LEFT JOIN AMI.c_ar_pt pt  ON pt.pt_id = M.RATE_POWER
LEFT JOIN lp  ON lp.tr_id = caa.AREA_ID
LEFT JOIN (
    SELECT
        MP.AREA_ID
        , count(CASE WHEN MP.CONSUME_TYPE = 6 THEN 1 ELSE NULL END) AS aholi
        , count(CASE WHEN MP.CONSUME_TYPE = 1 THEN 1 ELSE NULL END) AS ulgurji
        , count(CASE WHEN MP.CONSUME_TYPE NOT IN (1, 6) OR MP.CONSUME_TYPE IS NULL THEN 1 ELSE NULL END) AS balans
    FROM
        AMI.C_AR_METER_PNT MP
    WHERE
        MP.INSTALL_METER_NO IS NOT NULL
    GROUP BY MP.AREA_ID
) C ON CAA.AREA_ID = C.AREA_ID
WHERE
    CAA.AREA_TYPE_ID = 11
"""


PG_TR_LOAD_PROFILE_INSERT = """
INSERT INTO adms.tr_load_profile (
    area_id, ptes_id, esp_id, sub_id, feeder_id, tr_name, tr_type, balance_meter,
    aholi, ulgurji, balans, total_ratio,
    freeze_date, tr_power, power_factory,
    power_factory_a, power_factory_b, power_factory_c,
    tr_load_profile,
    avg_current_l1, avg_current_l2, avg_current_l3,
    avg_voltage_l1, avg_voltage_l2, avg_voltage_l3,
    operation_date, insert_time
) VALUES %s
"""



PG_METER_LOAD_PROFILE_METERS = """
SELECT e -> 'p' ->> 'serial' AS zavod_raqami
FROM adms.substation_schemas s
CROSS JOIN LATERAL jsonb_array_elements(s.elements) AS e
WHERE e ->> 'type' = 'meter'
  AND COALESCE(e -> 'p' ->> 'serial', '') <> ''
ORDER BY 1
"""



TS_R_METER_LOAD_PROFILE = """
SELECT
    meter_no
    , freeze_date
    , pe300 usage_aplus
    , pe400 usage_aminus
    , p8361 s_plus
    , p8362 s_minus
    , p8391 avg_l1_amper
    , p8392 avg_l2_amper
    , p8393 avg_l3_amper
    , p8311 avg_l1_voltage
    , p8312 avg_l2_voltage
    , p8313 avg_l3_voltage
    , p8330 consph
    , p8331 l1_consph
    , p8332 l2_consph
    , p8333 l3_consph
    , p0920 freq_hz
FROM
    ami.m_data_view_lp mdvl
WHERE
    meter_no = ANY(%s)
    AND freeze_date >= now()-INTERVAL '2 hours'
"""



PG_METER_LOAD_PROFILE_INSERT = """
INSERT INTO adms.meter_load_profile (
    meter_no, freeze_date, usage_aplus, usage_aminus,
    s_plus, s_minus, avg_l1_amper, avg_l2_amper, avg_l3_amper,
    avg_l1_voltage, avg_l2_voltage, avg_l3_voltage, consph,
    l1_consph, l2_consph, l3_consph, freq_hz,
    operation_date, insert_time
) VALUES %s
ON CONFLICT (meter_no, freeze_date) DO UPDATE SET
    usage_aplus = EXCLUDED.usage_aplus,
    usage_aminus = EXCLUDED.usage_aminus,
    s_plus = EXCLUDED.s_plus,
    s_minus = EXCLUDED.s_minus,
    avg_l1_amper = EXCLUDED.avg_l1_amper,
    avg_l2_amper = EXCLUDED.avg_l2_amper,
    avg_l3_amper = EXCLUDED.avg_l3_amper,
    avg_l1_voltage = EXCLUDED.avg_l1_voltage,
    avg_l2_voltage = EXCLUDED.avg_l2_voltage,
    avg_l3_voltage = EXCLUDED.avg_l3_voltage,
    consph = EXCLUDED.consph,
    l1_consph = EXCLUDED.l1_consph,
    l2_consph = EXCLUDED.l2_consph,
    l3_consph = EXCLUDED.l3_consph,
    freq_hz = EXCLUDED.freq_hz,
    operation_date = EXCLUDED.operation_date,
    insert_time = EXCLUDED.insert_time
"""


PG_RADIOMER_TREE_INSERT = """
INSERT INTO adms.radiomer_tree (
    level, parent_id, parent_name, item_id, item_name,
    meter_total, day_active_total, month_active_total,
    status, online, modems, size,
    operation_date, insert_time
) VALUES %s
"""


PG_RADIOMER_METER_INFO_INSERT = """
INSERT INTO adms.radiomer_meter_info (
    parent_id, parent_name,
    meter_id, number, name, description, meter_key,
    type_id, type_text, ug, ig,
    a_amper, b_amper, c_amper,
    a_volt, b_volt, c_volt,
    frequency,
    a_uu, b_uu, c_uu,
    a_ui, b_ui, c_ui,
    a_apower, b_apower, c_apower,
    a_rpower, b_rpower, c_rpower,
    a_spower, b_spower, c_spower,
    a_power_total, r_power_total,
    wtotal, qtotal, nwtotal, nqtotal,
    prev_half_w,
    first_wtotal, first_qtotal, first_nwtotal, first_nqtotal,
    yesterday_wtotal, yesterday_qtotal, yesterday_nwtotal, yesterday_nqtotal,
    on_time_count, sorting, current_limit, temperature, oil_level,
    add_status, neatral_status, consumer, visible,
    status, alarm, alarm_text,
    first_day_time, yesterday_time,
    start_time, last_time,
    tarifs,
    operation_date, insert_time
) VALUES %s
ON CONFLICT (number, last_time) DO NOTHING
"""


PG_R_OIK_DATA = """
SELECT
    (x.j->>'current_timestamp')::timestamp AS current_ts,
    r.reg->>'name' AS hudud,
    COALESCE(v.viloyat, r.reg->>'name') AS viloyat,
    (r.reg->'tekushie'->>'fakt')::int AS tek_fakt,
    (r.reg->'tekushie'->>'zadan')::int AS tek_zadan,
    (r.reg->'tekushie'->>'razn')::int AS tek_razn,
    (r.reg->'s_nachala_sutok'->>'fakt')::int AS sut_fakt,
    (r.reg->'s_nachala_sutok'->>'zadan')::int AS sut_zadan,
    (r.reg->'s_nachala_sutok'->>'razn')::int AS sut_razn,
    (x.j->>'l530_l532_l539')::int AS l530_l532_l539
FROM (
    SELECT d.json_data::jsonb AS j
    FROM door.oik_data d
    WHERE d.data_type = 'data'
    ORDER BY (d.json_data::jsonb->>'current_timestamp')::timestamp DESC
    LIMIT 1
) x
CROSS JOIN LATERAL jsonb_array_elements(x.j->'regions') WITH ORDINALITY AS r(reg, ord)
LEFT JOIN (VALUES
    ('К-КЭС', 'Qoraqalpoq R.'),
    ('АндЭС', 'Andijon v.'),
    ('БухЭС', 'Buxoro v.'),
    ('ДжЭС', 'Jizzax v.'),
    ('КашЭС', 'Qashqadaryo v.'),
    ('НамЭС', 'Namangan v.'),
    ('НавЭС', 'Navoiy v.'),
    ('СамЭС', 'Samarqand v.'),
    ('СурхЭС', 'Surxondaryo v.'),
    ('СДЭС', 'Sirdaryo v.'),
    ('ТашЭС', 'Toshkent v.'),
    ('ФерЭС', 'Farg‘ona v.'),
    ('ХорЭС', 'Xorazm v.'),
    ('ТашГор', 'Toshkent sh.')
) AS v(hudud, viloyat) ON v.hudud = r.reg->>'name'
ORDER BY r.ord
"""


PG_OIK_DATA_INSERT = """
INSERT INTO adms.oik_data (
    current_ts, hudud, viloyat,
    tek_fakt, tek_zadan, tek_razn,
    sut_fakt, sut_zadan, sut_razn,
    l530_l532_l539,
    operation_date, insert_time
) VALUES %s
ON CONFLICT (current_ts, hudud) DO NOTHING
"""
