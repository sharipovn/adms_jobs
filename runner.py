import time

from functions import run_task, run_task_pg, run_task_cas_pq, claim_run_request, finish_run_request, schedule_tick, write_log, _error
from queries import *
from report_queries import AG_PQ_SUMMARY_TEMPLATE
from vars import *

TASKS = {
    AREA_INFORMATION_SOURCE_NAME: (run_task, OR_R_AREA_INFORMATION_REPORT, AREA_INFORMATION_TARGET_TABLE, PG_CAS_AREA_INFORMATION_INSERT),
    TR_LOAD_PROFILE_REPORT_SOURCE_NAME: (run_task, OR_TR_LOAD_PROFILE_REPORT, TR_LOAD_PROFILE_REPORT_TARGET_TABLE, PG_CAS_TR_LOAD_PROFILE_INSERT),
    BALANCE_METER_CALCULATING_REPORT_SOURCE_NAME: (run_task, OR_BALANCE_METER_CALCULATING_REPORT, BALANCE_METER_CALCULATING_REPORT_TARGET_TABLE, PG_CAS_BALANCE_METER_CALCULATING_INSERT),
    DIRECT_METER_REPORT_SOURCE_NAME: (run_task, OR_DIRECT_METER_REPORT, DIRECT_METER_REPORT_TARGET_TABLE, PG_CAS_DIRECT_METER_REPORT_INSERT),
    COMMISSIONING_STATUS_LAST_3DAYS_SOURCE_NAME: (run_task, OR_COMMISSIONING_STATUS_LAST_3DAYS, COMMISSIONING_STATUS_LAST_3DAYS_TARGET_TABLE, PG_CAS_COMMISSIONING_STATUS_LAST_3DAYS_INSERT),
    NO_METER_DATA_REPORT_SOURCE_NAME: (run_task, OR_NO_METER_DATA_REPORT, NO_METER_DATA_REPORT_TARGET_TABLE, PG_CAS_NO_METER_DATA_REPORT_INSERT),
    NOT_COM_METERS_SOURCE_NAME: (run_task, OR_NOT_COM_METERS, NOT_COM_METERS_TARGET_TABLE, PG_CAS_NOT_COM_METERS_INSERT),
    RELAY_STATUS_STATISTICS_SOURCE_NAME: (run_task, OR_RELAY_STATUS_STATISTICS, RELAY_STATUS_STATISTICS_TARGET_TABLE, PG_CAS_RELAY_STATUS_STATISTICS_INSERT),
    CAS_ALL_SOURCE_NAME: (run_task, OR_CAS_ALL, CAS_ALL_TARGET_TABLE, PG_CAS_ALL_INSERT),
    CAS_DAILY_DATA_REPORT_SOURCE_NAME: (run_task, OR_CAS_DAILY_DATA_REPORT, CAS_DAILY_DATA_REPORT_TARGET_TABLE, PG_CAS_DAILY_DATA_REPORT_INSERT),
    BILLING_CAS_MISMATCH_SOURCE_NAME: (run_task_pg, PG_BILLING_CAS_MISMATCH, BILLING_CAS_MISMATCH_TARGET_TABLE, PG_BILLING_CAS_MISMATCH_INSERT),
    CASDA_BOR_BILINGDA_YOQ_SOURCE_NAME: (run_task_pg, PG_CASDA_BOR_BILINGDA_YOQ, CASDA_BOR_BILINGDA_YOQ_TARGET_TABLE, PG_CASDA_BOR_BILINGDA_YOQ_INSERT),
    DUBLICATE_ASKUE_METERS_SOURCE_NAME: (run_task_pg, PG_DUBLICATE_ASKUE_METERS, DUBLICATE_ASKUE_METERS_TARGET_TABLE, PG_DUBLICATE_ASKUE_METERS_INSERT),
    HET_BILLING_CUSTOMER_OTKL_SOURCE_NAME: (run_task_pg, PG_HET_BILLING_CUSTOMER_OTKL, HET_BILLING_CUSTOMER_OTKL_TARGET_TABLE, PG_HET_BILLING_CUSTOMER_OTKL_INSERT),
    ONLINE_DEVICE_MONITORING_REPORT_SOURCE_NAME: (run_task, OR_ONLINE_DEVICE_MONITORING_REPORT, ONLINE_DEVICE_MONITORING_REPORT_TARGET_TABLE, PG_CAS_ONLINE_DEVICE_MONITORING_REPORT_INSERT),
    BALANCE_METERING_DEVICES_REPORT_SOURCE_NAME: (run_task, OR_BALANCE_METERING_DEVICES_REPORT, BALANCE_METERING_DEVICES_REPORT_TARGET_TABLE, PG_CAS_BALANCE_METERING_DEVICES_REPORT_INSERT),
    CAS_PQ_SUMMARY_SOURCE_NAME: (run_task_cas_pq, CAS_PQ_SUMMARY_TARGET_TABLE, PG_CAS_PQ_SUMMARY_INSERT),
    SMART_APP_AGREGATE_DATA_SOURCE_NAME: (run_task_pg, PG_SMART_APP_AGREGATE_DATA, SMART_APP_AGREGATE_DATA_TARGET_TABLE, PG_SMART_APP_AGREGATE_DATA_INSERT),
    CAS_DAILY_EVENTS_SOURCE_NAME: (run_task, OR_CAS_DAILY_EVENTS, CAS_DAILY_EVENTS_TARGET_TABLE, PG_CAS_DAILY_EVENTS_INSERT),
    AG_PQ_SUMMARY_SOURCE_NAME: (run_task_cas_pq, AG_PQ_SUMMARY_TARGET_TABLE, PG_AG_PQ_SUMMARY_INSERT, None, AG_PQ_SUMMARY_TEMPLATE),
}

_last_claim_error = None
_last_tick_error = None


def process_run_requests():
    global _last_claim_error

    run, success, message = claim_run_request()
    if not success:
        if message != _last_claim_error:
            write_log('process_run_requests', f'claim: {message}', 'ERROR')
            _last_claim_error = message
        return
    _last_claim_error = None
    if not run:
        return

    request_id = run['request_id']
    source_name = run['source_name']
    task = TASKS.get(source_name)
    write_log('process_run_requests', f'#{request_id} {source_name} | requested by {run.get("requested_user")}')

    if task is None:
        message = f'error: unknown task {source_name}'
        write_log('process_run_requests', f'#{request_id} {message}', 'ERROR')
        finish_run_request(request_id, 0, message)
        return

    runner, *args = task
    start = time.perf_counter()
    try:
        _, task_success, task_message = runner(source_name, *args)
    except Exception as e:
        task_success, task_message = 0, _error(e)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, finish_success, finish_message = finish_run_request(request_id, task_success, f'{task_message} | {minutes} min')
    if not finish_success:
        write_log('process_run_requests', f'#{request_id} finish: {finish_message}', 'ERROR')


def process_schedule_tick():
    global _last_tick_error

    result, success, message = schedule_tick()
    if not success:
        if message != _last_tick_error:
            write_log('process_schedule_tick', f'tick: {message}', 'ERROR')
            _last_tick_error = message
        return
    _last_tick_error = None
    if result and result.get('created'):
        write_log('process_schedule_tick', f'auto queued: {", ".join(result["created"])}')
