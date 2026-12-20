import time

from functions import run_task, run_task_many, run_task_pg, run_task_pg_many, run_radiomer_tree_task, run_radiomer_tree_task_many, run_radiomer_meter_info_task, run_radiomer_meter_info_task_many, run_meter_load_profile_task, run_weather_task, tick_weather_task, run_area_weather_task, tick_area_weather_task, claim_run_request, finish_run_request, schedule_tick, write_log, _error
from queries import *
from vars import *

TASKS = {
    AREA_INFORMATION_SOURCE_NAME: (run_task, OR_R_AREA_INFORMATION_REPORT, AREA_INFORMATION_TARGET_TABLE, PG_CAS_AREA_INFORMATION_INSERT),
    CAS_ALL_AREAS_INFORMATION_SOURCE_NAME: (run_task, OR_R_CAS_ALL_AREAS_INFORMATION, CAS_ALL_AREAS_INFORMATION_TARGET_TABLE, PG_CAS_ALL_AREAS_INFORMATION_INSERT),
    FEEDER_ON_OFF_STATUS_SOURCE_NAME: (run_task, OR_R_FEEDER_ON_OFF_STATUS, FEEDER_ON_OFF_STATUS_TARGET_TABLE, PG_FEEDER_ON_OFF_STATUS_INSERT),
    TR_OFF_STATUS_SOURCE_NAME: (run_task, OR_R_TR_OFF_STATUS, TR_OFF_STATUS_TARGET_TABLE, PG_TR_OFF_STATUS_INSERT),
    TR_LOAD_PROFILE_SOURCE_NAME: (run_task, OR_R_TR_LOAD_PROFILE, TR_LOAD_PROFILE_TARGET_TABLE, PG_TR_LOAD_PROFILE_INSERT),
    METER_LOAD_PROFILE_SOURCE_NAME: (run_meter_load_profile_task, PG_METER_LOAD_PROFILE_METERS, TS_R_METER_LOAD_PROFILE, METER_LOAD_PROFILE_TARGET_TABLE, PG_METER_LOAD_PROFILE_INSERT),
    OIK_DATA_SOURCE_NAME: (run_task_pg, PG_R_OIK_DATA, OIK_DATA_TARGET_TABLE, PG_OIK_DATA_INSERT),
    RADIOMER_TREE_SOURCE_NAME: (run_radiomer_tree_task, RADIOMER_TREE_TARGET_TABLE, PG_RADIOMER_TREE_INSERT),
    RADIOMER_METER_INFO_SOURCE_NAME: (run_radiomer_meter_info_task, RADIOMER_METER_INFO_TARGET_TABLE, PG_RADIOMER_METER_INFO_INSERT),
    WEATHER_SOURCE_NAME: (run_weather_task, PG_WEATHER_API_CONFIG, WEATHER_TARGET_TABLE, PG_WEATHER_HISTORY_INSERT),
    WEATHER_AREAS_SOURCE_NAME: (run_area_weather_task, PG_WEATHER_API_CONFIG, PG_WEATHER_AREA_POINTS, WEATHER_TARGET_TABLE, PG_WEATHER_HISTORY_INSERT),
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
    if runner is run_task and run.get('can_be_many_per_day'):
        runner = run_task_many
    if runner is run_task_pg and run.get('can_be_many_per_day'):
        runner = run_task_pg_many
    if runner is run_radiomer_tree_task and run.get('can_be_many_per_day'):
        runner = run_radiomer_tree_task_many
    if runner is run_radiomer_meter_info_task and run.get('can_be_many_per_day'):
        runner = run_radiomer_meter_info_task_many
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


def process_weather_tick():
    try:
        tick_weather_task(WEATHER_SOURCE_NAME, PG_WEATHER_API_CONFIG, WEATHER_TARGET_TABLE, PG_WEATHER_HISTORY_INSERT)
    except Exception as e:
        write_log('process_weather_tick', _error(e), 'ERROR')


def process_weather_areas_tick():
    try:
        tick_area_weather_task(WEATHER_AREAS_SOURCE_NAME, PG_WEATHER_API_CONFIG, PG_WEATHER_AREA_POINTS, WEATHER_TARGET_TABLE, PG_WEATHER_HISTORY_INSERT)
    except Exception as e:
        write_log('process_weather_areas_tick', _error(e), 'ERROR')
