import re
from datetime import datetime

DAILY_SUMMARY_TEMPLATE = """
WITH area AS (
            SELECT ptes_code,ptes_name, esp_code, esp_name
            FROM het_dynamics.cas_area_information_report cair
            WHERE operation_date = {cas_area_information_report}
            GROUP BY ptes_name, ptes_code, esp_code, esp_name
            ORDER BY
                CASE ptes_code
                    WHEN '35000' THEN 1
                    WHEN '03000' THEN 2
                    WHEN '06000' THEN 3
                    WHEN '08000' THEN 4
                    WHEN '10000' THEN 5
                    WHEN '12000' THEN 6
                    WHEN '14000' THEN 7
                    WHEN '18000' THEN 8
                    WHEN '22000' THEN 9
                    WHEN '24000' THEN 10
                    WHEN '27000' THEN 11
                    WHEN '30000' THEN 12
                    WHEN '33000' THEN 13
                    WHEN '26000' THEN 14
                    ELSE 99
                END,
                esp_name
),
total_meters AS (
    SELECT
        soato,
        count(CASE WHEN con_no IS not NULL AND install_count=0 THEN con_no ELSE NULL END) no_cust
    FROM het_dynamics.cas_commissioning_status_last_3days
    WHERE operation_date = {cas_commissioning_status_last_3days}
    GROUP BY soato
),
dcu_obxod AS (
    SELECT
        soato,
        count(CASE WHEN d_ratio=0 THEN con_no ELSE NULL END) dcu_0,
        count(CASE WHEN d_ratio>0  AND d_ratio<=30 THEN con_no ELSE NULL END) dcu_0_30,
        count(CASE WHEN d_ratio>30  AND d_ratio<=50 THEN con_no ELSE NULL END) dcu_30_50,
        count(CASE WHEN d_ratio>50  AND d_ratio<=80 THEN con_no ELSE NULL END) dcu_50_80,
        count(CASE WHEN d_ratio>80 THEN con_no ELSE NULL END) dcu_80_100
        FROM (
    SELECT
        soato,
        con_no,
        MAX(GREATEST(d_ratio_day_before_yesterday, d_ratio_yesterday, d_ratio_today)) AS d_ratio
    FROM
        het_dynamics.cas_commissioning_status_last_3days
    WHERE con_no IS NOT NULL AND
        operation_date = {cas_commissioning_status_last_3days} GROUP BY soato,con_no) t GROUP BY soato
),
no_met_data AS (SELECT
                    n.soato,
                    count(CASE WHEN period_day>=7  AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_all,
                    count(CASE WHEN period_day>=7  AND   period_day<30  AND consumer_status IS null THEN meter_no ELSE NULL END) no_met_7_30,
                    count(CASE WHEN period_day>=30 AND   period_day<90 AND consumer_status IS null THEN meter_no ELSE NULL END) no_met_30_90,
                    count(CASE WHEN period_day>=90 AND   consumer_status IS NULL  THEN meter_no  ELSE NULL END) no_met_90_more,
                    count(CASE WHEN period_day>=30 AND   customer_type ='Res' AND   period_day<90 AND consumer_status IS null THEN meter_no ELSE NULL END) no_met_30_90_aholi,
                    count(CASE WHEN period_day>=90 AND   customer_type ='Res' AND   consumer_status IS NULL  THEN meter_no  ELSE NULL END) no_met_90_more_aholi,
                    count(CASE WHEN period_day>=30 AND   customer_type ='Ind' AND   period_day<90 AND consumer_status IS null THEN meter_no ELSE NULL END) no_met_30_90_yur,
                    count(CASE WHEN period_day>=90 AND   customer_type ='Ind' AND   consumer_status IS NULL  THEN meter_no  ELSE NULL END) no_met_90_more_yur,
                    count(CASE WHEN period_day>=7  AND   consumer_status IS NOT NULL  THEN meter_no  ELSE NULL END) billing_otkl,
                    count(CASE WHEN period_day>=30 AND   consumer_status IS NOT NULL  THEN meter_no  ELSE NULL END) billing_otkl_30_more,
                    count(CASE WHEN n.customer_type ='Res' AND period_day>=7 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_aholi,
                    count(CASE WHEN n.customer_type ='Res' AND period_day>=7  AND   period_day<30 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_aholi_7_30,
                    count(CASE WHEN n.customer_type ='Res' AND period_day>=30  AND   period_day<90 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_aholi_30_90,
                    count(CASE WHEN n.customer_type ='Res' AND period_day>=90 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_aholi_90_more,
                    count(CASE WHEN n.customer_type ='Ind' AND period_day>=7 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_yur,
                    count(CASE WHEN n.customer_type ='Ind' AND period_day>=7  AND   period_day<30 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_yur_7_30,
                    count(CASE WHEN n.customer_type ='Ind' AND period_day>=30  AND   period_day<90 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_yur_30_90,
                    count(CASE WHEN n.customer_type ='Ind' AND period_day>=90 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_yur_90_more,
                    count(CASE WHEN n.customer_type ='Bal' AND period_day>=7 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_bal,
                    count(CASE WHEN n.customer_type ='Bal' AND period_day>=7  AND   period_day<30 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_bal_7_30,
                    count(CASE WHEN n.customer_type ='Bal' AND period_day>=30  AND   period_day<90 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_bal_30_90,
                    count(CASE WHEN n.customer_type ='Bal' AND period_day>=90 AND   consumer_status IS null THEN meter_no ELSE NULL END) no_met_bal_90_more
                FROM het_dynamics.cas_no_meter_data_report n
                LEFT JOIN  (
                SELECT DISTINCT ON (soato, meterno)
                    soato,
                    'Ind' AS customertype,
                    meterno,
                    consumer_status
                FROM het_dynamics.het_billing_customer_otkl
                WHERE customertype = 'J' AND consumer_status='Отключен' AND operation_date={het_billing_customer_otkl}
                ) ot ON  n.soato=ot.soato AND n.meter_no=ot.meterno AND n.customer_type='Ind'
                WHERE operation_date={cas_no_meter_data_report} GROUP BY n.soato
),
relay_stat AS (
SELECT
    soato,
    count(CASE WHEN status_period>=3  THEN  meterno ELSE NULL END) rel_off_total,
    count(CASE WHEN status_period>=3  AND status_period<7 THEN  meterno ELSE NULL END) rel_off_4_7,
    count(CASE WHEN status_period>=7  AND status_period<30 THEN  meterno ELSE NULL END) rel_off_7_30,
    count(CASE WHEN status_period>=30 THEN  meterno ELSE NULL END) rel_off_30_more
FROM
    het_dynamics.cas_relay_status_statistics
WHERE
    operation_date = {cas_relay_status_statistics} AND relaystatus=1 GROUP BY soato
),
direct_meter AS (
SELECT
    soato ,count(meter_no) dir_meters
FROM  het_dynamics.cas_direct_meter_report
WHERE  operation_date = {cas_direct_meter_report} GROUP BY  soato
),
reg_obxod AS (
    SELECT soato,total_meters,comm,not_comm,res_jami,res,ind_jami,ind,bal_jami,bal
    FROM het_dynamics.cas_daily_data_report WHERE operation_date ={cas_daily_data_report}
),
bal_m_calc AS (
    SELECT
        soato,
        count(area_name) tr_count,
        count(balance_meter) balance_meter_count,
        count(CASE WHEN loss_ratio<0 THEN balance_meter ELSE NULL END) loss_minus,
        count(CASE WHEN loss_ratio=0 THEN balance_meter ELSE NULL END) loss_0,
        count(CASE WHEN loss_ratio>0 AND loss_ratio<=0.1 THEN balance_meter ELSE NULL END) loss_0_10,
        count(CASE WHEN loss_ratio>0.1 AND loss_ratio<=0.2 THEN balance_meter ELSE NULL END) loss_10_20,
        count(CASE WHEN loss_ratio>0.2 AND loss_ratio<=0.5 THEN balance_meter ELSE NULL END) loss_20_50,
        count(CASE WHEN loss_ratio>0.5 THEN balance_meter ELSE NULL END) loss_50_100
    FROM
        het_dynamics.cas_balance_meter_calculating_report bm
    WHERE
        operation_date = {cas_balance_meter_calculating_report} GROUP BY soato
),
bill_mismatch AS (
        SELECT
            soato,
            count(CASE WHEN is_askue=1 AND (customer_type_xato=1 OR account_id_xato=1 OR casda_mavjud_emas=1) THEN meterno ELSE NULL END) all_mismatch,
            count(CASE WHEN is_askue=1 AND account_id_xato=1 AND casda_mavjud_emas=0 THEN meterno ELSE NULL END )  account_id_xato,
            count(CASE WHEN is_askue=1 AND casda_mavjud_emas=1 THEN meterno ELSE NULL END )  casda_mavjud_emas,
            count(CASE WHEN is_askue=1 AND customer_type_xato=1 AND casda_mavjud_emas=0 THEN meterno ELSE NULL END )  customer_type_xato,
            count(CASE WHEN is_askue=0 THEN meterno ELSE NULL END) not_askue,
            count(CASE WHEN is_askue=0 AND customertype ='P' THEN meterno ELSE NULL END) not_askue_aholi,
            count(CASE WHEN is_askue=0 AND customertype ='J'  THEN meterno ELSE NULL END) not_askue_ulgurji
        FROM
            het_dynamics.v_billing_cas_mismatch
        WHERE
            operation_date = {v_billing_cas_mismatch} GROUP BY soato
),
casda_bor_billingda_yoq AS (
    SELECT
        soato,
        count(meter_no) casda_bor_bilingda_yoq,
        count(CASE WHEN last_3_day_pok_bor=1 THEN meter_no ELSE NULL END) last_3_day_pok_bor,
        count(CASE WHEN last_30_day_pok_bor=1 THEN meter_no ELSE NULL END) last_30_day_pok_bor
        FROM het_dynamics.v_casda_bor_bilingda_yoq
    WHERE operation_date ={v_casda_bor_bilingda_yoq} GROUP BY soato
),
dublikat AS (
SELECT
    soato
    , count(meterno) dublikat
FROM  het_dynamics.v_dublicate_askue_meters WHERE operation_date={v_dublicate_askue_meters} GROUP BY soato
),
dcu_status AS (
    SELECT
        soato,
        count(con_no) dcu_all,
        count(CASE WHEN period_day<=1 THEN con_no ELSE NULL END) dcu_online,
        count(CASE WHEN period_day>=2  AND status ='Offline'    THEN con_no ELSE NULL END) dcu_offline,
        count(CASE WHEN period_day>=3  AND status ='Offline' THEN con_no ELSE NULL END) dcu_off_3days,
        count(CASE WHEN status ='Unknown' THEN con_no ELSE NULL END) dcu_unknown
    FROM
        het_dynamics.cas_online_device_monitoring_report codmr
    WHERE   operation_date = {cas_online_device_monitoring_report}  GROUP BY soato
),
balance AS (
WITH balance AS (
SELECT
    esp_no soato,
    meter_no,
    period_day,
    lp.tr_power,
    lp.ct_ratio,
    pre_month_total_power yesterday_power,
    total_power today_power,
    balance_meter_no ,
    power_factory,
    tr_load_profile
FROM
    het_dynamics.cas_balance_metering_devices_report  md
LEFT JOIN het_dynamics.cas_tr_load_profile_report lp
ON md.meter_no=lp.balance_meter_no AND lp.operation_date={cas_tr_load_profile_report}
WHERE
    md.operation_date = {cas_balance_metering_devices_report})
SELECT
    soato,
    count(meter_no) balance_all,
    count(CASE WHEN period_day IS NOT NULL THEN  meter_no ELSE NULL END) balance_obxod,
    count(CASE WHEN period_day IS  NULL THEN  meter_no ELSE NULL END) balance_no_obxod,
    count(CASE WHEN period_day >=2 THEN  meter_no ELSE NULL END) balance_nodata_3day,
    count(CASE WHEN balance_meter_no IS NOT NULL AND tr_power <=10 THEN meter_no else null END ) no_quvvat,
    count(CASE WHEN ct_ratio<10   THEN  meter_no ELSE NULL END) no_tt,
    count(CASE WHEN tr_load_profile=0   THEN  meter_no ELSE NULL END) tr_load_0,
    count(CASE WHEN tr_load_profile>=1.5   THEN  meter_no ELSE NULL END) tr_load_150,
    count(CASE WHEN power_factory<0   THEN  meter_no ELSE NULL END) sxema_xato,
    count(DISTINCT CASE WHEN period_day IS NULL
                          OR (balance_meter_no IS NOT NULL AND tr_power <=10)
                          OR ct_ratio<10
                          OR tr_load_profile=0
                          OR tr_load_profile>=1.5
                          OR power_factory<0
                        THEN meter_no ELSE NULL END) problem_trs
FROM balance GROUP BY soato
)
SELECT
    a.*,
    COALESCE(dcu_all, 0)                AS dcu_all,
    COALESCE(dcu_online, 0)             AS dcu_online,
    COALESCE(dcu_offline, 0)            AS dcu_offline,
    COALESCE(dcu_off_3days, 0)          AS dcu_off_3days,
    COALESCE(dcu_unknown, 0)            AS dcu_unknown,
    COALESCE(total_meters, 0)           AS total_meters,
    COALESCE(comm, 0)                   AS comm,
    COALESCE(not_comm, 0)               AS not_comm,
    COALESCE(dcu_0, 0)                  AS dcu_0,
    COALESCE(dcu_0_30, 0)               AS dcu_0_30,
    COALESCE(dcu_30_50, 0)              AS dcu_30_50,
    COALESCE(dcu_50_80, 0)              AS dcu_50_80,
    COALESCE(dcu_80_100, 0)             AS dcu_80_100,
    COALESCE(no_cust, 0)                AS no_cust,
    COALESCE(no_met_all, 0)             AS no_met_all,
    COALESCE(no_met_7_30, 0)            AS no_met_7_30,
    COALESCE(no_met_30_90, 0)           AS no_met_30_90,
    COALESCE(no_met_90_more, 0)         AS no_met_90_more,
    COALESCE(billing_otkl, 0)           AS billing_otkl,
    COALESCE(rel_off_total, 0)          AS rel_off_total,
    COALESCE(rel_off_4_7, 0)            AS rel_off_4_7,
    COALESCE(rel_off_7_30, 0)           AS rel_off_7_30,
    COALESCE(rel_off_30_more, 0)        AS rel_off_30_more,
    COALESCE(dir_meters, 0)             AS dir_meters,
    COALESCE(balance_all, 0)            AS balance_all,
    COALESCE(balance_obxod, 0)          AS balance_obxod,
    COALESCE(balance_no_obxod, 0)       AS balance_no_obxod,
    COALESCE(balance_nodata_3day, 0)    AS balance_nodata_3day,
    COALESCE(problem_trs, 0)            AS problem_trs,
    COALESCE(no_quvvat, 0)              AS no_quvvat,
    COALESCE(no_tt, 0)                  AS no_tt,
    COALESCE(sxema_xato, 0)             AS sxema_xato,
    COALESCE(tr_load_0, 0)              AS tr_load_0,
    COALESCE(tr_load_150, 0)            AS tr_load_150,
    COALESCE(res_jami, 0)               AS res_jami,
    COALESCE(res, 0)                    AS res,
    COALESCE(ind_jami, 0)               AS ind_jami,
    COALESCE(ind, 0)                    AS ind,
    COALESCE(bal_jami, 0)               AS bal_jami,
    COALESCE(bal, 0)                    AS bal,
    COALESCE(no_met_aholi, 0)           AS no_met_aholi,
    COALESCE(no_met_yur, 0)             AS no_met_yur,
    COALESCE(no_met_bal, 0)             AS no_met_bal,
    COALESCE(tr_count, 0)               AS tr_count,
    COALESCE(balance_meter_count, 0)    AS balance_meter_count,
    COALESCE(loss_minus, 0)             AS loss_minus,
    COALESCE(loss_0, 0)                 AS loss_0,
    COALESCE(loss_0_10, 0)              AS loss_0_10,
    COALESCE(loss_10_20, 0)             AS loss_10_20,
    COALESCE(loss_20_50, 0)             AS loss_20_50,
    COALESCE(loss_50_100, 0)            AS loss_50_100,
    COALESCE(all_mismatch, 0)           AS all_mismatch,
    COALESCE(casda_mavjud_emas, 0)      AS casda_mavjud_emas,
    COALESCE(customer_type_xato, 0)     AS customer_type_xato,
    COALESCE(account_id_xato, 0)        AS account_id_xato,
    COALESCE(not_askue, 0)              AS not_askue,
    COALESCE(casda_bor_bilingda_yoq, 0) AS casda_bor_bilingda_yoq,
    COALESCE(last_3_day_pok_bor, 0)     AS last_3_day_pok_bor,
    COALESCE(last_30_day_pok_bor, 0)    AS last_30_day_pok_bor,
    COALESCE(dublikat, 0)               AS dublikat,
    COALESCE(not_askue_aholi, 0)        AS not_askue_aholi,
    COALESCE(not_askue_ulgurji, 0)      AS not_askue_ulgurji,
    COALESCE(no_met_30_90_aholi, 0)     AS no_met_30_90_aholi,
    COALESCE(no_met_90_more_aholi, 0)   AS no_met_90_more_aholi,
    COALESCE(no_met_30_90_yur, 0)       AS no_met_30_90_yur,
    COALESCE(no_met_90_more_yur, 0)     AS no_met_90_more_yur,
    COALESCE(billing_otkl_30_more, 0)   AS billing_otkl_30_more,
    COALESCE(no_met_aholi_7_30, 0)      AS no_met_aholi_7_30,
    COALESCE(no_met_aholi_30_90, 0)     AS no_met_aholi_30_90,
    COALESCE(no_met_aholi_90_more, 0)   AS no_met_aholi_90_more,
    COALESCE(no_met_yur_7_30, 0)        AS no_met_yur_7_30,
    COALESCE(no_met_yur_30_90, 0)       AS no_met_yur_30_90,
    COALESCE(no_met_yur_90_more, 0)     AS no_met_yur_90_more,
    COALESCE(no_met_bal_7_30, 0)        AS no_met_bal_7_30,
    COALESCE(no_met_bal_30_90, 0)       AS no_met_bal_30_90,
    COALESCE(no_met_bal_90_more, 0)     AS no_met_bal_90_more
FROM area a
    LEFT JOIN total_meters tm       ON a.esp_code=tm.soato
    LEFT JOIN dcu_obxod dob         ON a.esp_code=dob.soato
    LEFT JOIN no_met_data nmd       ON a.esp_code=nmd.soato
    LEFT JOIN relay_stat rs         ON a.esp_code=rs.soato
    LEFT JOIN direct_meter dm       ON a.esp_code=dm.soato
    LEFT JOIN reg_obxod ro          ON a.esp_code=ro.soato
    LEFT JOIN bal_m_calc bc         ON a.esp_code=bc.soato
    LEFT JOIN bill_mismatch bm      ON a.esp_code=bm.soato
    LEFT JOIN casda_bor_billingda_yoq cby ON a.esp_code=cby.soato
    LEFT JOIN dublikat db           ON a.esp_code=db.soato
    LEFT JOIN dcu_status ds         ON a.esp_code=ds.soato
    LEFT JOIN balance bal           ON a.esp_code=bal.soato
"""


AG_PQ_SUMMARY_TEMPLATE = """
WITH area AS (
            SELECT ptes_code,ptes_name, esp_code, esp_name
            FROM het_dynamics.cas_area_information_report cair
            WHERE operation_date = {cas_area_information_report}
            GROUP BY ptes_name, ptes_code, esp_code, esp_name
            ORDER BY
                CASE ptes_code
                    WHEN '35000' THEN 1
                    WHEN '03000' THEN 2
                    WHEN '06000' THEN 3
                    WHEN '08000' THEN 4
                    WHEN '10000' THEN 5
                    WHEN '12000' THEN 6
                    WHEN '14000' THEN 7
                    WHEN '18000' THEN 8
                    WHEN '22000' THEN 9
                    WHEN '24000' THEN 10
                    WHEN '27000' THEN 11
                    WHEN '30000' THEN 12
                    WHEN '33000' THEN 13
                    WHEN '26000' THEN 14
                    ELSE 99
                END,
                esp_name
),
total_meters AS (
    SELECT
        soato,
        count(CASE WHEN con_no IS not NULL AND install_count=0 THEN con_no ELSE NULL END) no_cust
    FROM het_dynamics.cas_commissioning_status_last_3days
    WHERE operation_date = {cas_commissioning_status_last_3days}
    GROUP BY soato
),
no_met_data AS (SELECT
                    n.soato,
                    count(CASE WHEN period_day>=30  AND consumer_status IS null THEN meter_no ELSE NULL END) no_met_all,
                    count(CASE WHEN period_day>=30 AND   period_day<90 AND consumer_status IS null THEN meter_no ELSE NULL END) no_met_30_90,
                    count(CASE WHEN period_day>=90 AND   consumer_status IS NULL  THEN meter_no  ELSE NULL END) no_met_90_more,
                    count(CASE WHEN  consumer_status IS NOT NULL AND period_day>=30  THEN meter_no  ELSE NULL END) billing_otkl
                FROM het_dynamics.cas_no_meter_data_report n
                LEFT JOIN  (
                SELECT DISTINCT ON (soato, meterno)
                    soato,
                    'Ind' AS customertype,
                    meterno,
                    consumer_status
                FROM het_dynamics.het_billing_customer_otkl
                WHERE customertype = 'J' AND consumer_status='Отключен' AND operation_date={het_billing_customer_otkl}
                ) ot ON  n.soato=ot.soato AND n.meter_no=ot.meterno AND n.customer_type='Ind'
                WHERE n.operation_date={cas_no_meter_data_report} GROUP BY n.soato
),
direct_meter AS (
SELECT
    soato ,count(meter_no) dir_meters
FROM  het_dynamics.cas_direct_meter_report
WHERE  operation_date = {cas_direct_meter_report} GROUP BY  soato
),
reg_obxod AS (
    SELECT soato,total_meters,comm,not_comm,res_jami,res,ind_jami,ind,bal_jami,bal
    FROM het_dynamics.cas_daily_data_report WHERE operation_date ={cas_daily_data_report}
),
events AS (
SELECT soato,
       count(CASE WHEN event_code = '0110' THEN meter END) AS kuchlanishsiz_tok_oqib_otayotgan,
       count(CASE WHEN event_code = '0040' THEN meter END) AS hisoblagich_qutisi_ochilgan,
       count(CASE WHEN event_code = '0050' THEN meter END) AS klemmasi_ochilgan,
       count(CASE WHEN event_code = '0030' THEN meter END) AS kirish_va_chiqish_quvvati_orasidagi_nomutanosiblik
FROM het_dynamics.cas_daily_events cde
WHERE operation_date = {cas_daily_events} AND soato IS NOT null
GROUP BY soato
)
SELECT
    a.*,
    COALESCE(not_comm, 0)                                           AS not_comm,
    COALESCE(no_met_all, 0)                                         AS no_met_all,
    COALESCE(no_met_30_90, 0)                                       AS no_met_30_90,
    COALESCE(no_met_90_more, 0)                                     AS no_met_90_more,
    COALESCE(billing_otkl, 0)                                       AS billing_otkl,
    COALESCE(dir_meters, 0)                                         AS dir_meters,
    COALESCE(kuchlanishsiz_tok_oqib_otayotgan, 0)                   AS kuchlanishsiz_tok_oqib_otayotgan,
    COALESCE(hisoblagich_qutisi_ochilgan, 0)                        AS hisoblagich_qutisi_ochilgan,
    COALESCE(klemmasi_ochilgan, 0)                                  AS klemmasi_ochilgan,
    COALESCE(kirish_va_chiqish_quvvati_orasidagi_nomutanosiblik, 0) AS kirish_va_chiqish_quvvati_orasidagi_nomutanosiblik
FROM area a
    LEFT JOIN total_meters tm       ON a.esp_code=tm.soato
    LEFT JOIN no_met_data nmd       ON a.esp_code=nmd.soato
    LEFT JOIN direct_meter dm       ON a.esp_code=dm.soato
    LEFT JOIN reg_obxod ro          ON a.esp_code=ro.soato
    LEFT JOIN events ev             ON a.esp_code=ev.soato
"""


def _sql_date(value):
    return f"DATE '{datetime.strptime(value.strip(), '%d.%m.%Y').date().isoformat()}'"


def create_certain_day_pq(pq_date, template=None, **table_days):
    template = template or DAILY_SUMMARY_TEMPLATE
    tables = set(re.findall(r'\{(\w+)\}', template))
    unknown = set(table_days) - tables
    if unknown:
        raise ValueError(f'unknown tables: {", ".join(sorted(unknown))}')

    sql = template
    for table in tables:
        sql = sql.replace('{' + table + '}', _sql_date(table_days.get(table, pq_date)))
    return sql
