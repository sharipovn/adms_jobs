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
INSERT INTO het_dynamics.cas_area_information_report (
    ptes_name, ptes_code, esp_name, esp_code,
    substation_name, substation_code, feeder_name, feeder_code,
    tr_name, tr_code, manager_name, mobile, email,
    manager_area_name, description, tr_type,
    operation_date, insert_time
) VALUES %s
"""




OR_TR_LOAD_PROFILE_REPORT="""
SELECT 
        AMI.FUNC_GET_SOATO_FROM_AREA_ID(a.AREA_ID) soato,
        A.FULL_NAME,
       A.AREA_NAME TR_NAME,
       M.RESIDENTIAL_COUNT,
       M.INDUSTRIAL_COUNT,
       M.TR_POWER AS TR_POWER,
       M.BALANCE_METER_NO,
       M.CT_RATIO,
       M.PRE_MONTH_USAGE,
       M.PRE_MONTH_TOTAL_POWER,
       M.TOTAL_POWER,
       M.POWER_FACTORY,
       M.POWER_FACTORY_A,
       M.POWER_FACTORY_B,
       M.POWER_FACTORY_C,
       M.DEV_STATUS,
       M.REMARK,
       M.TR_LOAD_PROFILE,
       M.AVG_CURRENT_L1,
       M.AVG_CURRENT_L2,
       M.AVG_CURRENT_L3,
       M.AVG_VOLTAGE_L1,
       M.AVG_VOLTAGE_L2,
       M.AVG_VOLTAGE_L3,
       A.MASTER_TR_NAME,
       DECODE(A.TR_TYPE , 1, 'customer', 2, 'esp', 3, 'no_owner', 4, 'virtual', 'boshqa') AS TR_TYPE
FROM ami.C_AR_AREA A 
    LEFT JOIN (
    SELECT FREEZE_DATE,
       TR_ID,
       TR_NAME,
       FEEDER_NAME,
       SUBSTATION_NAME,
       ESP_NAME,
       FULL_AREA_ID,
       RESIDENTIAL_COUNT,
       INDUSTRIAL_COUNT,
       TR_POWER,
       CT_RATIO,
       BALANCE_METER_NO,
       TOTAL_POWER,
       TOTAL_POWER_A,
       TOTAL_POWER_B,
       TOTAL_POWER_C,
       POWER_FACTORY,
       POWER_FACTORY_A,
       POWER_FACTORY_B,
       POWER_FACTORY_C,
       TR_LOAD_PROFILE,
       PT_RATIO,
       PRE_MONTH_USAGE,
       CREATE_TIME,
       PRE_MONTH_TOTAL_POWER,
       DEV_STATUS,
       REMARK,
       AVG_CURRENT_L1,
       AVG_CURRENT_L2,
       AVG_CURRENT_L3,
       AVG_VOLTAGE_L1,
       AVG_VOLTAGE_L2,
       AVG_VOLTAGE_L3
FROM AMI.M_REPORT_TR_LOAD_PROFILE MM
    WHERE MM.FREEZE_DATE >= TRUNC(SYSDATE) - 1
  AND MM.FREEZE_DATE < TRUNC(SYSDATE)
    ) M ON M.TR_ID = A.AREA_ID
WHERE A.AREA_TYPE_ID = 11
    ORDER BY A.AREA_NAME ASC
"""


PG_CAS_TR_LOAD_PROFILE_INSERT = """
INSERT INTO het_dynamics.cas_tr_load_profile_report (
    soato, full_name, tr_name,
    residential_count, industrial_count, tr_power,
    balance_meter_no, ct_ratio,
    pre_month_usage, pre_month_total_power, total_power,
    power_factory, power_factory_a, power_factory_b, power_factory_c,
    dev_status, remark, tr_load_profile,
    avg_current_l1, avg_current_l2, avg_current_l3,
    avg_voltage_l1, avg_voltage_l2, avg_voltage_l3,
    master_tr_name, tr_type,
    operation_date, insert_time
) VALUES %s
"""



OR_BALANCE_METER_CALCULATING_REPORT="""
SELECT AMI.FUNC_GET_SOATO_FROM_AREA_ID(AR.AREA_ID) soato,
       AR.AREA_NAME,
       AR.FULL_NAME,
       AR.AREA_NO,
       CP.INSTALL_DEVICE_NO DCU,
       MP.INSTALL_METER_NO  BALANCEMETER,
       S.*,
       D.COLLECTED_QTY,
       D.SUPPLIED,
       D.CONSUMED,
       D.LOSS_USAGE,
       D.LOSS_RATIO
FROM ami.C_AR_AREA AR
         LEFT JOIN AMI.C_AR_COMM_PNT CP ON CP.AREA_ID = AR.AREA_ID
         LEFT JOIN AMI.C_AR_METER_PNT MP ON MP.AREA_ID = AR.AREA_ID AND MP.IS_GM = 1
         LEFT JOIN (SELECT SS.REGION_ID,
                           SUM(CASE WHEN SS.DEVICE_STATUS = 4 AND SS.CONSUME_TYPE = 1
                                    THEN SS.DEVICE_NUMBER ELSE 0 END) INDUSTRIALCOMMISSIONED,
                           SUM(CASE WHEN SS.DEVICE_STATUS = 4 AND SS.CONSUME_TYPE = 6
                                    THEN SS.DEVICE_NUMBER ELSE 0 END) RESIDENTIALCOMMISSIONED,
                           SUM(CASE WHEN SS.DEVICE_STATUS IN (2, 3, 4) AND SS.CONSUME_TYPE = 1
                                    THEN SS.DEVICE_NUMBER ELSE 0 END) INDUSTRIALINSTALLED,
                           SUM(CASE WHEN SS.DEVICE_STATUS IN (2, 3, 4) AND SS.CONSUME_TYPE = 6
                                    THEN SS.DEVICE_NUMBER ELSE 0 END) RESIDENTIALINSTALLED
                    FROM AMI.C_AR_PNT_STATUS_STATIS SS
                    WHERE SS.IS_GM = 0
                      AND SS.STATIS_DATE = TRUNC(SYSDATE) - 1
                    GROUP BY SS.REGION_ID) S ON S.REGION_ID = AR.AREA_ID
         LEFT JOIN (SELECT DA.*
                    FROM AMI.M_ENERGY_STATIS_REGION_DAILY DA
                    WHERE DA.STATIS_DATE = TRUNC(SYSDATE) - 1) D ON D.REGION_ID = AR.AREA_ID
WHERE AR.AREA_TYPE_ID = 11
"""


PG_CAS_BALANCE_METER_CALCULATING_INSERT = """
INSERT INTO het_dynamics.cas_balance_meter_calculating_report (
    soato, area_name, full_name, area_no, dcu, balance_meter, region_id,
    industrial_commissioned, residential_commissioned,
    industrial_installed, residential_installed,
    collected_qty, supplied, consumed, loss_usage, loss_ratio,
    operation_date, insert_time
) VALUES %s
"""


OR_DIRECT_METER_REPORT="""
SELECT
    aa.soato,
    REGEXP_SUBSTR(aa.FULL_NAME, '[^>]+', 1, 1) AS ptes_name,
    REGEXP_SUBSTR(aa.FULL_NAME, '[^>]+', 1, 2) AS esp_name,
    REGEXP_SUBSTR(aa.FULL_NAME, '[^>]+', 1, 3) AS subsation_name,
    REGEXP_SUBSTR(aa.FULL_NAME, '[^>]+', 1, 4) AS feeder_name,
    aa.area_name AS TR,
    a.meter_no meter_no,
    mp.METER_PNT_NO  account_id,
    mp.CUSTOMER_NAME name,
    DECODE(MP.CONSUME_TYPE, 1, 'Ind', 6, 'Res', 'Bal') AS customer_type,
    DECODE(mp.meter_type, '10', 'S_P',
       '11', 'T_P',
       '14', 'CT',
       '15', 'PT',
       'Other') AS meter_type,
    mp.latitude||','||mp.longitude xyz
    ,ca.ADDRESS
  FROM
    (SELECT DISTINCT meter_no FROM ami.M_METER_CURRENT_DIRECT
    ) a
  JOIN ami.c_ar_meter_pnt mp ON a.meter_no = mp.INSTALL_METER_NO
  join (SELECT
          ar.*,
          esp.area_no soato
        FROM ami.C_AR_AREA ar
        inner join ami.c_ar_area esp on AMI.FUNC_GET_ROOT_REGION_ID(ar.FULL_AREA_ID) = esp.area_id
       ) aa on aa.area_id=mp.area_id
LEFT JOIN (
    SELECT 
    MP.METER_PNT_ID,
    CAC.AREA_ID,
    CAA.AREA_NAME,
    CAC.ADDRESS FROM ami.C_AR_METER_PNT MP
    INNER JOIN ami.C_AR_CUSTOMER CAC ON MP.CUST_ID = CAC.CUST_ID
    INNER JOIN ami.C_AR_AREA CAA ON CAA.AREA_ID = CAC.AREA_ID
) ca ON ca.METER_PNT_ID = mp.METER_PNT_ID
       where 1=1
"""



PG_CAS_DIRECT_METER_REPORT_INSERT = """
INSERT INTO het_dynamics.cas_direct_meter_report (
    soato, ptes_name, esp_name, substation_name, feeder_name, tr,
    meter_no, account_id, name, customer_type, meter_type, xyz, address,
    operation_date, insert_time
) VALUES %s
"""



OR_COMMISSIONING_STATUS_LAST_3DAYS = """
WITH I AS (
  SELECT DISTINCT
    AMI.FUNC_GET_SOATO_FROM_AREA_ID(AR.AREA_ID) soato,
    AR.AREA_ID,
    TB_ONLINE.INSTALLCOUNT,
    AR.AREA_NAME,
    CP.INSTALL_DATE,
    A_ESP.FULL_NAME ESP,
    C.CON_NO,
    C.NETWORK_STATUS,
    C.APP_VERSION,
    TB_ONLINE.ABNORMAL_CONNECTION,
    TB_ONLINE.ONLINECOUNT
  FROM (SELECT A.AREA_ID, A.AREA_NAME
        FROM AMI.C_AR_AREA A
        WHERE A.AREA_TYPE_ID = 11) AR
    LEFT JOIN AMI.C_AR_AREA A_ESP       ON A_ESP.AREA_ID = AR.AREA_ID
    LEFT JOIN AMI.C_AR_COMM_PNT CP      ON AR.AREA_ID = CP.AREA_ID
    LEFT JOIN AMI.C_AR_CONCENTRATOR C   ON C.CON_NO = CP.INSTALL_DEVICE_NO
    LEFT JOIN (
      SELECT
        WIS.TR_ID AREA_ID,
        WIS.ABNORMAL_CONNECTION_B + WIS.ABNORMAL_CONNECTION_C +
        WIS.ABNORMAL_CONNECTION_S + WIS.ABNORMAL_CONNECTION_T         ABNORMAL_CONNECTION,
        WIS.INSTALLED_S + WIS.INSTALLED_T +
        WIS.INSTALLED_C + WIS.INSTALLED_B                             INSTALLCOUNT,
        WIS.COMMISSIONED_S + WIS.COMMISSIONED_T +
        WIS.COMMISSIONED_C + WIS.COMMISSIONED_B                       ONLINECOUNT
      FROM (SELECT STATISTIC_ID
            FROM (SELECT STATISTIC_ID
                  FROM AMI.W_INSTALLATION_STATISTIC_MAIN
                  WHERE STATUS = 1
                  ORDER BY STATISTIC_TIME DESC)
            WHERE ROWNUM = 1) M
        LEFT JOIN AMI.W_INSTALLATION_STATUS WIS ON M.STATISTIC_ID = WIS.STATISTIC_ID
    ) TB_ONLINE ON TB_ONLINE.AREA_ID = AR.AREA_ID
),
DSUM AS (
  SELECT
    R.REGION_ID,
    TRUNC(R.STATIS_DATE) DT,
    SUM(R.NOT_COLLECTED) NOT_COLLECTED,
    SUM(R.COLLECTED)     COLLECTED
  FROM AMI.M_ENERGY_COL_BY_REGION_D R
  WHERE R.STATIS_DATE >= TRUNC(SYSDATE) - 2
    AND R.STATIS_DATE <  TRUNC(SYSDATE) + 1
  GROUP BY R.REGION_ID, TRUNC(R.STATIS_DATE)
),
P AS (
  SELECT
    REGION_ID,
    MAX(CASE WHEN DT = TRUNC(SYSDATE) - 2
             THEN ROUND(COLLECTED / NULLIF(NOT_COLLECTED + COLLECTED, 0), 4) * 100 END) D_RATIO_DAY_BEFORE_YESTERDAY,
    MAX(CASE WHEN DT = TRUNC(SYSDATE) - 1
             THEN ROUND(COLLECTED / NULLIF(NOT_COLLECTED + COLLECTED, 0), 4) * 100 END) D_RATIO_YESTERDAY,
    MAX(CASE WHEN DT = TRUNC(SYSDATE)
             THEN ROUND(COLLECTED / NULLIF(NOT_COLLECTED + COLLECTED, 0), 4) * 100 END) D_RATIO_TODAY
  FROM DSUM
  GROUP BY REGION_ID
)
SELECT
    I.soato,
  --I.AREA_ID,
  I.AREA_NAME tr,
  NVL(I.INSTALLCOUNT, 0)                 INSTALL_COUNT,
  NVL(I.ONLINECOUNT, 0)                  comissioned,
  I.NETWORK_STATUS,
  TO_CHAR(I.INSTALL_DATE, 'YYYY/MM/DD')  INSTALL_DATE,
  I.CON_NO,
  NVL(I.ABNORMAL_CONNECTION, 0)          ABNORMAL_CONNECTION,
  I.APP_VERSION                          FIRM_VER,
  I.ESP,
  P.D_RATIO_DAY_BEFORE_YESTERDAY,
  P.D_RATIO_YESTERDAY,
  P.D_RATIO_TODAY
FROM I
  LEFT JOIN P ON P.REGION_ID = I.AREA_ID
ORDER BY I.AREA_NAME
"""

PG_CAS_COMMISSIONING_STATUS_LAST_3DAYS_INSERT = """
INSERT INTO het_dynamics.cas_commissioning_status_last_3days (
    soato, tr, install_count, commissioned, network_status, install_date,
    con_no, abnormal_connection, firm_ver, esp,
    d_ratio_day_before_yesterday, d_ratio_yesterday, d_ratio_today,
    operation_date, insert_time
) VALUES %s
"""




OR_NO_METER_DATA_REPORT = """
SELECT
    AMI.FUNC_GET_SOATO_FROM_AREA_ID(vm.AREA_ID) soato,
      vm.area_name tr,
       t.meter_no,
       mpnt.CUSTOMER_NAME                     customer_name,
       DECODE(MPNT.CONSUME_TYPE, 1, 'Ind', 6, 'Res', 'Bal') AS customer_type,
        DECODE(mpnt.COMMUNICATION_TYPE, '1', 'RS485',
       '2', 'GPRS',
       '3', 'Zigbee',
       '4', 'PLC',
       '5', 'PRIME',
       '6', 'PLC',
       '7', 'RF',
       '8', 'PSK PLC',
       '9', 'FSK PLC',
       '10', 'HPLC',
       'Other') AS communication_type,
       mpnt.meter_pnt_no account_id,
       mpnt.latitude || ',' || mpnt.longitude gps,
       mpnt.latitude,
       mpnt.longitude,
       manager.MANAGER_NAME manager_name,
       manager.MOBILE manager_Phone_Number,
       mpnt.METER_INS_LOC install_address,
       (floor(TO_NUMBER(SYSDATE - to_date(to_char(t.last_collect_time,'yyyy-mm-dd hh24:mi:ss'),'yyyy-mm-dd hh24:mi:ss')))) period_day,
       vm.full_name                           full_name
FROM AMI.m_meter_lately_data t
         JOIN AMI.c_ar_meter_pnt mpnt
              ON mpnt.INSTALL_METER_NO = t.meter_no
         JOIN AMI.C_AR_AREA vm
              ON mpnt.AREA_ID = vm.AREA_ID
         LEFT JOIN AMI.C_AR_RESPONSIBLE_AREA response ON mpnt.AREA_ID = response.AREA_ID
        LEFT JOIN AMI.C_AR_AREA_MANAGER manager ON response.MANAGER_ID = manager.MANAGER_ID
WHERE
  floor(TO_NUMBER(SYSDATE - to_date(to_char(t.last_collect_time,'yyyy-mm-dd hh24:mi:ss'),'yyyy-mm-dd hh24:mi:ss')))>=2
  and mpnt.dev_status in ('3','4','2')
"""

PG_CAS_NO_METER_DATA_REPORT_INSERT = """
INSERT INTO het_dynamics.cas_no_meter_data_report (
    soato, tr, meter_no, customer_name, customer_type, communication_type,
    account_id, gps, latitude, longitude,
    manager_name, manager_phone_number, install_address, period_day, full_name,
    operation_date, insert_time
) VALUES %s
"""




OR_NOT_COM_METERS = """
SELECT
    REGEXP_SUBSTR(caa.FULL_NAME, '[^>]+', 1, 1) AS ptes,
    REGEXP_SUBSTR(caa.FULL_NAME, '[^>]+', 1, 2) AS esp,
    REGEXP_SUBSTR(caa.FULL_NAME, '[^>]+', 1, 3) AS sub,
    REGEXP_SUBSTR(caa.FULL_NAME, '[^>]+', 1, 4) AS fed,
    REGEXP_SUBSTR(caa.FULL_NAME, '[^>]+', 1, 5) AS tr,
    (SELECT AMI.FUNC_GET_SOATO_FROM_AREA_ID(mp.AREA_ID) FROM DUAL) AS soato,
    mp.INSTALL_METER_NO,
    mp.METER_PNT_NO,
    DECODE(mp.CONSUME_TYPE, 1, 'Ind', 6, 'Res', 'Bal') AS customer,
    DECODE(cam.COMM_MODULE_TYPE, '1', 'RS485', '2', 'GPRS', '3', 'Zigbee', '4', 'PLC',
                                 '5', 'PRIME', '6', 'PLC', '7', 'RF', '8', 'PSK PLC',
                                 '9', 'FSK PLC', 'Other') AS com_type,
    DECODE(mp.DEV_STATUS, '0', 'INITIAL', '6', 'In Stock', '1', 'Not Installed',
                          '2', 'Installed', '3', 'Commissioning', '4', 'Commissioned',
                          '5', 'Removed', '9', 'Scrapped', 'Other') AS dev_status
FROM AMI.C_AR_METER_PNT mp
LEFT JOIN AMI.C_AR_AREA  caa ON caa.AREA_ID  = mp.AREA_ID
LEFT JOIN AMI.C_AR_METER cam ON cam.METER_NO = mp.INSTALL_METER_NO
WHERE mp.INSTALL_METER_NO IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM AMI.M_BILLING_LATEST_DATA mb
      WHERE mb.METER_NO = mp.INSTALL_METER_NO
  )
"""

PG_CAS_NOT_COM_METERS_INSERT = """
INSERT INTO het_dynamics.cas_not_com_meters (
    ptes, esp, sub, fed, tr, soato, install_meter_no, meter_pnt_no,
    customer, com_type, dev_status, operation_date, insert_time
) VALUES %s
"""



OR_RELAY_STATUS_STATISTICS="""
SELECT
    ami.FUNC_GET_SOATO_FROM_AREA_ID(mp.AREA_ID) soato,
    mp.METER_PNT_NO       accountNo,
    mp.METER_PNT_ID       pointId,
    MP.INSTALL_METER_NO            meterNo,
    MP.CUSTOMER_NAME               customerName,
    MP.METER_TYPE       meterType,
    MP.CONSUME_TYPE,
    MP.RELAY_REASON,
    MP.LATITUDE,
    MP.LONGITUDE,
    MP.COMMUNICATION_TYPE  communicationType,
    MP.RELAY_UPDATE_TIME refreshDate,
    MP.RELAY_STATUS        relayStatus,
    MP.IS_GM              isGm,
    mp.RELAY_UPDATE_TIME,
    MD.RELAY_ERROR        RElayError,
    user_region.FULL_NAME  user_region_espName,
    user_region.AREA_ID   regionId,
    a.area_no,
    (floor(TO_NUMBER(SYSDATE - to_date(to_char( mp.RELAY_UPDATE_TIME,'yyyy-mm-dd hh24:mi:ss'),'yyyy-mm-dd hh24:mi:ss')))) status_period,
    user_region.AREA_NAME regionName
FROM AMI.C_AR_METER_PNT MP
    LEFT JOIN AMI.C_AR_METER_DETAIL MD ON MP.METER_ID = MD.METER_ID
    LEFT JOIN (
              SELECT
                ar.AREA_ID,
                ar.AREA_NAME,
                ar.FULL_NAME,
                ar.FULL_AREA_ID
              FROM AMI.C_AR_AREA ar
            ) user_region ON user_region.AREA_ID = mp.AREA_ID
   LEFT JOIN AMI.C_AR_AREA A ON A.AREA_ID = AMI.FUNC_GET_ROOT_REGION_ID(user_region.FULL_AREA_ID)
 WHERE MP.INSTALL_METER_NO IS NOT NULL AND MP.DEV_STATUS in(2,3,4) AND MP.RELAY_STATUS=1
"""


PG_CAS_RELAY_STATUS_STATISTICS_INSERT = """
INSERT INTO het_dynamics.cas_relay_status_statistics (
    soato, accountno, pointid, meterno, customername, metertype, consume_type,
    relay_reason, latitude, longitude, communicationtype, refreshdate,
    relaystatus, isgm, relay_update_time, relayerror, user_region_espname,
    regionid, area_no, status_period, regionname, operation_date, insert_time
) VALUES %s
"""



OR_CAS_ALL = """
SELECT
    (SELECT AMI.FUNC_GET_SOATO_FROM_AREA_ID(mp.AREA_ID) FROM DUAL) AS soato,
    mp.INSTALL_METER_NO AS meter_no,
    mp.METER_PNT_NO     AS account_id,
    DECODE(mp.CONSUME_TYPE, 1, 'J', 6, 'P', 'B') AS customer,
    DECODE(cam.EX_METER_TYPE, '10', 'S_P', '11', 'T_P', '14', 'CT', '15', 'PT', 'Other') AS phase,
    DECODE(mp.RELAY_STATUS, 1, 'Off', 0, 'On', 'other') AS relay_status,
    d.FREEZE_DATE
FROM AMI.C_AR_METER_PNT mp
LEFT JOIN AMI.C_AR_METER cam ON cam.METER_NO = mp.INSTALL_METER_NO
LEFT JOIN AMI.M_BILLING_LATEST_DATA d ON d.METER_NO = mp.INSTALL_METER_NO
WHERE mp.INSTALL_METER_NO IS NOT NULL
"""


PG_CAS_ALL_INSERT = """
INSERT INTO het_dynamics.cas_all (
    soato, meter_no, account_id, customer, phase, relay_status, freeze_date,
    operation_date, insert_time
) VALUES %s
"""








OR_CAS_DAILY_DATA_REPORT = """
WITH esp_map AS (
    SELECT
        SUBSTR(FULL_NAME, INSTR(FULL_NAME, '>') + 1) AS esp_name,
        MIN(AREA_NO)                                 AS soato
    FROM ami.C_AR_AREA
    WHERE AREA_TYPE_ID = '10'
    GROUP BY SUBSTR(FULL_NAME, INSTR(FULL_NAME, '>') + 1)
),
area_soato AS (
    SELECT
        a.AREA_ID,
        e.soato
    FROM ami.C_AR_AREA a
    LEFT JOIN esp_map e
      ON e.esp_name = SUBSTR(a.FULL_NAME,
                             INSTR(a.FULL_NAME, '>', 1, 1) + 1,
                             INSTR(a.FULL_NAME, '>', 1, 2) - INSTR(a.FULL_NAME, '>', 1, 1) - 1)
),
m AS (
    SELECT
        s.soato,
        mp.CONSUME_TYPE AS ct,
        CASE WHEN ld.FREEZE_DATE IS NOT NULL    THEN 1 ELSE 0 END AS has_data,
        CASE WHEN ld.FREEZE_DATE >= SYSDATE - 3 THEN 1 ELSE 0 END AS fresh
    FROM ami.C_AR_METER_PNT mp
    LEFT JOIN ami.M_BILLING_LATEST_DATA ld ON ld.METER_NO = mp.INSTALL_METER_NO
    LEFT JOIN area_soato s                 ON s.AREA_ID   = mp.AREA_ID
    WHERE mp.INSTALL_METER_NO IS NOT NULL
)
SELECT
    soato,
    COUNT(*)                                                       AS total_meters,
    SUM(has_data)                                                  AS comm,
    SUM(1 - has_data)                                              AS not_comm,
    SUM(CASE WHEN ct = 6 THEN 1 ELSE 0 END)                        AS res_jami,
    SUM(CASE WHEN ct = 6 THEN fresh ELSE 0 END)                    AS res,
    SUM(CASE WHEN ct = 1 THEN 1 ELSE 0 END)                        AS ind_jami,
    SUM(CASE WHEN ct = 1 THEN fresh ELSE 0 END)                    AS ind,
    SUM(CASE WHEN NVL(ct, -1) NOT IN (1, 6) THEN 1 ELSE 0 END)     AS bal_jami,
    SUM(CASE WHEN NVL(ct, -1) NOT IN (1, 6) THEN fresh ELSE 0 END) AS bal
FROM m
GROUP BY soato
"""

PG_CAS_DAILY_DATA_REPORT_INSERT = """
INSERT INTO het_dynamics.cas_daily_data_report (
    soato, total_meters, comm, not_comm,
    res_jami, res, ind_jami, ind, bal_jami, bal,
    operation_date, insert_time
) VALUES %s
"""


PG_BILLING_CAS_MISMATCH = """
SELECT
    soato,
    meterno,
    customertype,
    accountid,
    cas_customer_type,
    cas_account_id,
    customer_type_xato,
    account_id_xato,
    casda_mavjud_emas,
    is_askue
FROM het_billing.v_billing_cas_mismatch
WHERE NOT (
        COALESCE(customer_type_xato, 0) = 0
    AND COALESCE(account_id_xato, 0)    = 0
    AND COALESCE(casda_mavjud_emas, 0)  = 0
    AND COALESCE(is_askue, 0)           = 1
)
"""

PG_BILLING_CAS_MISMATCH_INSERT = """
INSERT INTO het_dynamics.v_billing_cas_mismatch (
    soato, meterno, customertype, accountid, cas_customer_type, cas_account_id,
    customer_type_xato, account_id_xato, casda_mavjud_emas, is_askue,
    operation_date, insert_time
) VALUES %s
"""


PG_CASDA_BOR_BILINGDA_YOQ = """
SELECT
    soato,
    account_id,
    customer_type,
    meter_no,
    phase,
    freeze_date,
    last_3_day_pok_bor,
    last_30_day_pok_bor
FROM het_billing.v_casda_bor_bilingda_yoq
"""

PG_CASDA_BOR_BILINGDA_YOQ_INSERT = """
INSERT INTO het_dynamics.v_casda_bor_bilingda_yoq (
    soato, account_id, customer_type, meter_no, phase, freeze_date,
    last_3_day_pok_bor, last_30_day_pok_bor,
    operation_date, insert_time
) VALUES %s
"""


PG_DUBLICATE_ASKUE_METERS = """
SELECT
    soato,
    customertype,
    accountid,
    meterno
FROM het_billing.v_dublicate_askue_meters
"""

PG_DUBLICATE_ASKUE_METERS_INSERT = """
INSERT INTO het_dynamics.v_dublicate_askue_meters (
    soato, customertype, accountid, meterno,
    operation_date, insert_time
) VALUES %s
"""


PG_HET_BILLING_CUSTOMER_OTKL = """
SELECT
    soato,
    customertype,
    accountid,
    meterno,
    consumer_status,
    meterstatus
FROM het_billing.get_daily_table(het_billing.get_max_table_sana())
WHERE customertype = 'J'
  AND consumer_status = 'Отключен'
  AND  het_billing.is_askue(meterno) = 1
"""

PG_HET_BILLING_CUSTOMER_OTKL_INSERT = """
INSERT INTO het_dynamics.het_billing_customer_otkl (
    soato, customertype, accountid, meterno, consumer_status, meterstatus,
    operation_date, insert_time
) VALUES %s
"""


OR_ONLINE_DEVICE_MONITORING_REPORT = """
SELECT
    ami.FUNC_GET_SOATO_FROM_AREA_ID(cac.AREA_ID) soato
    ,caa.AREA_NAME TR
    , CON_NO
    ,CASE
        WHEN SUBSTR(device_ip, 1, INSTR(device_ip, '.', 1, 2) - 1)  IN ('185.139', '84.54', '92.63') THEN 'uzmobile'
        WHEN SUBSTR(device_ip, 1, INSTR(device_ip, '.', 1, 2) - 1) IN ('185.213','185.163') THEN 'mobi'
        WHEN SUBSTR(device_ip, 1, INSTR(device_ip, '.', 1, 2) - 1) IN ('185.208', '188.113') THEN 'ucell'
        WHEN SUBSTR(device_ip, 1, INSTR(device_ip, '.', 1, 2) - 1) IN ('37.110', '95.214') THEN 'beeline'
        ELSE null
    END provider
    ,decode(NETWORK_STATUS ,null, 'Unknown',0,'Offline',1,'Online','Other') STATUS
    , decode(DEV_STATUS , 1, 'Not Installed', 2, 'Installed', 4, 'Comissioned', 3, 'Commissioning', 5, 'Removed', 6, 'In Stock', 9, 'Scrapped', 'Other') DEV_STATUS
    ,cac.NETWORK_UPDATE_TIME
    ,(floor(TO_NUMBER(SYSDATE - to_date(to_char(cac.NETWORK_UPDATE_TIME,'yyyy-mm-dd hh24:mi:ss'),'yyyy-mm-dd hh24:mi:ss')))) period_day
FROM
    ami.C_AR_CONCENTRATOR cac
LEFT JOIN ami.C_AR_COMM_PNT cm
    ON cac.COMM_PNT_ID =cm.COMM_PNT_ID
LEFT JOIN ami.C_AR_AREA caa
    ON cm.FULL_AREA_ID =caa.FULL_AREA_ID
WHERE cac.DEV_STATUS IN (2,4,3)
"""

PG_CAS_ONLINE_DEVICE_MONITORING_REPORT_INSERT = """
INSERT INTO het_dynamics.cas_online_device_monitoring_report (
    soato, tr, con_no, provider, status, dev_status, network_update_time, period_day,
    operation_date, insert_time
) VALUES %s
"""


OR_BALANCE_METERING_DEVICES_REPORT = """
SELECT MP.CONSUME_TYPE,
  MP.METER_PNT_NO CUST_NO,
  MP.CUSTOMER_NAME,
  MP.METER_INS_LOC,
  M.RELAY_STATUS,
  AR.AREA_NO,
  AR.AREA_NAME,
  ESP.AREA_NO ESP_NO,
  ESP.AREA_NAME ESP_NAME,
  MOD.MODEL_NAME,
  M.METER_NO,
  M.EX_METER_TYPE,
  CT.CT_DESC,
  PT.PT_DESC,
  MD.FREEZE_DATE,
  (floor(TO_NUMBER(SYSDATE - to_date(to_char(MD.FREEZE_DATE,'yyyy-mm-dd hh24:mi:ss'),'yyyy-mm-dd hh24:mi:ss')))) period_day,
  MD.P0300,
  MD.P0310,
  MD.P0320,
  MD.P0330,
  MD.P0340,
  MD.P0400,
  MD.P0410,
  MD.P0420,
  MD.P0430,
  MD.P0440,
  MD.P0500,
  MD.P0600
FROM ami.C_AR_METER M
  INNER JOIN ami.C_AR_METER_PNT MP ON M.METER_NO = MP.INSTALL_METER_NO
  LEFT JOIN ami.C_AR_MODEL MOD ON MOD.MODEL_CODE = M.MODEL_CODE
  LEFT JOIN ami.C_AR_CT CT ON CT.CT_ID = MP.RATE_CURRENT
  LEFT JOIN ami.C_AR_PT PT ON PT.PT_ID = MP.RATE_POWER
  INNER JOIN ami.C_AR_AREA AR ON AR.AREA_ID = MP.AREA_ID
  INNER JOIN ami.C_AR_AREA ESP ON ESP.AREA_ID = AR.ADMIN_AREA_ID
  LEFT JOIN ami.m_billing_latest_data MD ON MD.METER_NO = M.METER_NO
WHERE 
--MD.FREEZE_DATE is not NULL and 
MP.is_gm = 1
ORDER BY MD.FREEZE_DATE DESC,m.METER_NO
"""

PG_CAS_BALANCE_METERING_DEVICES_REPORT_INSERT = """
INSERT INTO het_dynamics.cas_balance_metering_devices_report (
    consume_type, cust_no, customer_name, meter_ins_loc, relay_status,
    area_no, area_name, esp_no, esp_name, model_name,
    meter_no, ex_meter_type, ct_desc, pt_desc, freeze_date, period_day,
    p0300, p0310, p0320, p0330, p0340,
    p0400, p0410, p0420, p0430, p0440,
    p0500, p0600,
    operation_date, insert_time
) VALUES %s
"""


PG_CAS_PQ_SUMMARY_INSERT = """
INSERT INTO het_dynamics.cas_pq_summary (
    ptes_code, ptes_name, esp_code, esp_name, dcu_all, dcu_online, dcu_offline, dcu_off_3days,
    dcu_unknown, total_meters, comm, not_comm, dcu_0, dcu_0_30, dcu_30_50, dcu_50_80, dcu_80_100,
    no_cust, no_met_all, no_met_7_30, no_met_30_90, no_met_90_more, billing_otkl, rel_off_total,
    rel_off_4_7, rel_off_7_30, rel_off_30_more, dir_meters, balance_all, balance_obxod,
    balance_no_obxod, balance_nodata_3day, problem_trs, no_quvvat, no_tt, sxema_xato, tr_load_0,
    tr_load_150, res_jami, res, ind_jami, ind, bal_jami, bal, no_met_aholi, no_met_yur,
    no_met_bal, tr_count, balance_meter_count, loss_minus, loss_0, loss_0_10, loss_10_20,
    loss_20_50, loss_50_100, all_mismatch, casda_mavjud_emas, customer_type_xato, account_id_xato,
    not_askue, casda_bor_bilingda_yoq, last_3_day_pok_bor, last_30_day_pok_bor, dublikat,
    not_askue_aholi, not_askue_ulgurji, no_met_30_90_aholi, no_met_90_more_aholi,
    no_met_30_90_yur, no_met_90_more_yur, billing_otkl_30_more,
    no_met_aholi_7_30, no_met_aholi_30_90, no_met_aholi_90_more,
    no_met_yur_7_30, no_met_yur_30_90, no_met_yur_90_more,
    no_met_bal_7_30, no_met_bal_30_90, no_met_bal_90_more,
    operation_date, insert_time
) VALUES %s
"""


PG_SMART_APP_AGREGATE_DATA = """
SELECT
    soato
    , count(dev_no) jami
    , count(CASE WHEN sana >= date_trunc('month', current_date) THEN dev_no ELSE NULL END) jami_oy_boshidan
    , count(CASE WHEN sana::date = current_date     THEN dev_no ELSE NULL END) bugun
    , count(CASE WHEN sana::date = current_date - 1 THEN dev_no ELSE NULL END) kecha
    , count(CASE WHEN sana::date = current_date - 2 THEN dev_no ELSE NULL END) kun_2_oldin
    , count(CASE WHEN sana::date = current_date - 3 THEN dev_no ELSE NULL END) kun_3_oldin
    , count(CASE WHEN sana::date = current_date - 4 THEN dev_no ELSE NULL END) kun_4_oldin
    , count(CASE WHEN sana::date = current_date - 5 THEN dev_no ELSE NULL END) kun_5_oldin
    , count(CASE WHEN sana::date = current_date - 6 THEN dev_no ELSE NULL END) kun_6_oldin
    , count(CASE WHEN sana >= date_trunc('month', current_date) - interval '1 month'
        AND sana <  date_trunc('month', current_date) THEN dev_no ELSE NULL END) jami_otgan_oy
FROM
    sch_grafana.smart_app sa
WHERE
    soato IS NOT NULL GROUP BY soato
"""

PG_SMART_APP_AGREGATE_DATA_INSERT = """
INSERT INTO het_dynamics.smart_app_agregate_data (
    soato, jami, jami_oy_boshidan, bugun, kecha,
    kun_2_oldin, kun_3_oldin, kun_4_oldin, kun_5_oldin, kun_6_oldin, jami_otgan_oy,
    operation_date, insert_time
) VALUES %s
"""


OR_CAS_DAILY_EVENTS = """
WITH base_data AS (
    SELECT 
        SUBSTR(caa.FULL_NAME, 1, INSTR(caa.FULL_NAME, '>') - 1) AS PTES,
        AMI.FUNC_GET_SOATO_FROM_AREA_ID(caa.area_id) soato,
        SUBSTR(caa.FULL_NAME, INSTR(caa.FULL_NAME, '>') + 1, INSTR(caa.FULL_NAME, '>', 1, 2) - INSTR(caa.FULL_NAME, '>') - 1) AS ESP,
        hd.DEVICE_NO AS Meter,
        hd.ACCOUNT_NO,
        hd.EARLIEST_OCCURRED_TIME,
        hd.LATEST_OCCURRED_TIME,
        csec.EVENT_NAME,
        csec.EVENT_CUSTOMIZED_CODE AS EVENT_CODE,
        ROW_NUMBER() OVER (
            PARTITION BY 
                CASE 
                    WHEN csec.EVENT_CUSTOMIZED_CODE = '0030' AND SUBSTR(caa.FULL_NAME, 1, INSTR(caa.FULL_NAME, '>') - 1) = 'Toshkent shahar ETK' 
                    THEN SUBSTR(caa.FULL_NAME, 1, INSTR(caa.FULL_NAME, '>') - 1) 
                    ELSE NULL 
                END
            ORDER BY hd.EARLIEST_OCCURRED_TIME DESC
        ) AS rn
        ,(floor(TO_NUMBER(SYSDATE - to_date(to_char(hd.LATEST_OCCURRED_TIME,'yyyy-mm-dd hh24:mi:ss'),'yyyy-mm-dd hh24:mi:ss')))) period_day
    FROM ami.H_DATA_EVENT_UNHANDLED hd
    LEFT JOIN AMI.C_SYS_EVENT_CODE csec ON hd.EVENT_CODE = csec.STDEVENT_CODE
    LEFT JOIN ami.C_AR_METER_PNT camp ON camp.INSTALL_METER_NO = hd.DEVICE_NO 
    LEFT JOIN ami.C_AR_AREA caa ON caa.AREA_ID = camp.AREA_ID 
    WHERE csec.EVENT_CUSTOMIZED_CODE IN ('0110','0040','0050','0030')
      AND camp.INSTALL_METER_NO IS NOT null
      AND hd.ACK_OPERATOR_ID IS NULL
      AND hd.ACCOUNT_NO  NOT LIKE '%-%'
      AND hd.ACCOUNT_NO  NOT LIKE '%!%'
)
SELECT SOATO,PTES, ESP, Meter, ACCOUNT_NO, EARLIEST_OCCURRED_TIME, LATEST_OCCURRED_TIME, EVENT_NAME, EVENT_CODE
FROM base_data
WHERE period_day<=30
    AND ((
        (EVENT_CODE = '0030' AND PTES = 'Toshkent shahar ETK' AND rn <= 15)
        OR
         (EVENT_CODE = '0030' AND PTES = 'Toshkent HETK' AND rn <= 2000)
          OR
         (EVENT_CODE = '0030' AND PTES = 'Namangan HETK' AND rn <= 1000)
         OR
         (EVENT_CODE = '0030' AND PTES = 'Farg‘ona HETK' AND rn <= 3000)
          OR
         (EVENT_CODE = '0030' AND PTES = 'Qashqadaryo HETK' AND rn <= 3000)
         OR
         (EVENT_CODE = '0030' AND PTES = 'Navoiy HETK' AND rn <= 1500)
         OR
         (EVENT_CODE = '0030' AND PTES = 'Xorazm HETK' AND rn <= 2000)
          OR
         (EVENT_CODE = '0030' AND PTES = 'Surxondaryo HETK' AND rn <= 2000)
         OR
         (EVENT_CODE = '0030' AND PTES = 'Andijon HETK' AND rn <= 3000)
    )
    OR NOT (EVENT_CODE = '0030' AND PTES IN ('Andijon HETK','Toshkent shahar ETK','Toshkent HETK','Namangan HETK','Farg‘ona HETK','Qashqadaryo HETK','Navoiy HETK','Xorazm HETK','Surxondaryo HETK')))
"""

PG_CAS_DAILY_EVENTS_INSERT = """
INSERT INTO het_dynamics.cas_daily_events (
    soato, ptes, esp, meter, account_no,
    earliest_occurred_time, latest_occurred_time, event_name, event_code,
    operation_date, insert_time
) VALUES %s
"""


PG_AG_PQ_SUMMARY_INSERT = """
INSERT INTO het_dynamics.ag_pq_summary (
    ptes_code, ptes_name, esp_code, esp_name, not_comm, no_met_all, no_met_30_90, no_met_90_more,
    billing_otkl, dir_meters, kuchlanishsiz_tok_oqib_otayotgan, hisoblagich_qutisi_ochilgan,
    klemmasi_ochilgan, kirish_va_chiqish_quvvati_orasidagi_nomutanosiblik,
    operation_date, insert_time
) VALUES %s
"""
