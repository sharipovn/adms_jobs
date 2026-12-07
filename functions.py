import functools
import time
import os

import oracledb
import psycopg2
import requests
from datetime import date, datetime
from psycopg2.extras import execute_values
import vars
from report_queries import create_certain_day_pq
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')



oracledb.defaults.fetch_lobs = False

def measure_time(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        failed = True
        try:
            result = func(*args, **kwargs)
            failed = False
            return result
        finally:
            seconds = time.perf_counter() - start
            wrapper.last_minutes = round(seconds / 60, 2)
            note = ' — xato bilan tugadi' if failed else ''
            print(f'[{func.__name__}] {wrapper.last_minutes} min ({seconds:.1f} s){note}', flush=True)

    wrapper.last_minutes = None
    return wrapper


SUCCESS_MESSAGE = 'success'


def _error(e):
    return f'{type(e).__name__}: {e}'


def get_oracle_connection():
    try:
        conn = oracledb.connect(**vars.ORACLE_PARAMS)
        return conn, 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)


def get_pg_connection():
    try:
        conn = psycopg2.connect(**vars.PG_PARAMS)
        return conn, 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)




def oracle_select(query):
    conn, success, message = get_oracle_connection()
    if not success:
        return None, 0, message
    try:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
        return rows, 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)
    finally:
        conn.close()




def pg_select(query):
    conn, success, message = get_pg_connection()
    if not success:
        return None, 0, message
    try:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
        return rows, 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)
    finally:
        conn.close()



def write_log(function_name, message, level='INFO'):
    now = datetime.now()
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, f'log_{now:%Y-%m-%d}.txt')
    line = f'{now:%Y-%m-%d %H:%M:%S} | {level:<5} | {function_name:<45} | {message}\n{"-" * 120}\n'
    with open(path, 'a', encoding='utf-8') as f:
        f.write(line)



def pg_insert(table, insert_query, rows, operation_date=None):
    try:
        operation_date = datetime.strptime(operation_date, '%d.%m.%Y').date() if operation_date else date.today()
    except ValueError as e:
        return None, 0, _error(e)
    insert_time = datetime.now().astimezone()
    values = [
        tuple(v.replace('\x00', '') if isinstance(v, str) else v for v in row) + (operation_date, insert_time)
        for row in rows
    ]

    conn, success, message = get_pg_connection()
    if not success:
        return None, 0, message
    try:
        inserted = 0
        with conn, conn.cursor() as cur:
            cur.execute(f'SELECT count(*) FROM {table} WHERE operation_date = %s', (operation_date,))
            existing = cur.fetchone()[0]
            if not existing:
                for i in range(0, len(values), 1000):
                    chunk = values[i:i + 1000]
                    execute_values(cur, insert_query, chunk, page_size=len(chunk))
                    inserted += cur.rowcount
        return inserted, 1, f'total: {len(values)}, existing: {existing}, inserted: {inserted}'
    except Exception as e:
        return None, 0, _error(e)
    finally:
        conn.close()
        
        
        
def write_history(source_name, success, message, last_execution_time):
    try:
        response = requests.post(
            f'{vars.BACKEND_URL}/api/sources/record-run/',
            json={
                'source_name': source_name,
                'success': success,
                'message': message,
                'last_execution_time': last_execution_time.isoformat(),
            },
            auth=(vars.BACKEND_USER, vars.BACKEND_PASSWORD),
            timeout=30,
        )
        response.raise_for_status()
        return response.json(), 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)


def claim_run_request():
    try:
        response = requests.post(
            f'{vars.BACKEND_URL}/api/sources/run-requests/claim/',
            auth=(vars.BACKEND_USER, vars.BACKEND_PASSWORD),
            timeout=30,
        )
        if response.status_code == 204:
            return None, 1, SUCCESS_MESSAGE
        response.raise_for_status()
        return response.json(), 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)


def schedule_tick():
    try:
        response = requests.post(
            f'{vars.BACKEND_URL}/api/sources/run-requests/schedule-tick/',
            auth=(vars.BACKEND_USER, vars.BACKEND_PASSWORD),
            timeout=30,
        )
        response.raise_for_status()
        return response.json(), 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)


def finish_run_request(request_id, success, message):
    try:
        response = requests.post(
            f'{vars.BACKEND_URL}/api/sources/run-requests/{request_id}/finish/',
            json={'success': success, 'message': message},
            auth=(vars.BACKEND_USER, vars.BACKEND_PASSWORD),
            timeout=30,
        )
        response.raise_for_status()
        return response.json(), 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)


def retrieve_import(oracle_query, table, insert_query, operation_date=None):
    start = time.perf_counter()
    result = None
    rows, success, message = oracle_select(oracle_query)
    if success:
        result, success, message = pg_insert(table, insert_query, rows, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message
        
        
def run_task(source_name, oracle_query, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_import(oracle_query, table, insert_query, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def retrieve_import_pg(pg_query, table, insert_query, operation_date=None):
    start = time.perf_counter()
    result = None
    rows, success, message = pg_select(pg_query)
    if success:
        result, success, message = pg_insert(table, insert_query, rows, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_task_pg(source_name, pg_query, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_import_pg(pg_query, table, insert_query, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def retrieve_import_cas_pq(table, insert_query, pq_date, template=None, **table_days):
    start = time.perf_counter()
    result = None
    try:
        query = create_certain_day_pq(pq_date, template, **table_days)
    except ValueError as e:
        query, success, message = None, 0, _error(e)
    if query:
        rows, success, message = pg_select(query)
        if success:
            result, success, message = pg_insert(table, insert_query, rows, pq_date)
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{pq_date} | {message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_task_cas_pq(source_name, table, insert_query, pq_date=None, template=None, **table_days):
    pq_date = pq_date or datetime.now().strftime('%d.%m.%Y')
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_import_cas_pq(table, insert_query, pq_date, template, **table_days)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{pq_date} | {message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message
