import functools
import time
import os

import oracledb
import psycopg2
import requests
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from psycopg2.extras import execute_values, Json
import queries
import vars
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
WEATHER_TICK_GRACE_SECONDS = 5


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



def pg_insert(table, insert_query, rows, operation_date=None, can_be_many_per_day=False):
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
            if not existing or can_be_many_per_day:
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


def retrieve_import_many(oracle_query, table, insert_query, operation_date=None):
    start = time.perf_counter()
    result = None
    rows, success, message = oracle_select(oracle_query)
    if success:
        result, success, message = pg_insert(table, insert_query, rows, operation_date, can_be_many_per_day=True)
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_task_many(source_name, oracle_query, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_import_many(oracle_query, table, insert_query, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def get_timescale_connection():
    try:
        conn = psycopg2.connect(**vars.TIMESCALE_PARAMS)
        return conn, 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)


def timescale_select_chunks(query, keys, chunk_size=1000):
    conn, success, message = get_timescale_connection()
    if not success:
        return None, 0, message
    try:
        rows = []
        with conn.cursor() as cur:
            for i in range(0, len(keys), chunk_size):
                cur.execute(query, (keys[i:i + chunk_size],))
                rows.extend(cur.fetchall())
        return rows, 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, _error(e)
    finally:
        conn.close()


def retrieve_meter_load_profile(meters_query, source_query, table, insert_query, operation_date=None):
    start = time.perf_counter()
    result = None
    meters, success, message = pg_select(meters_query)
    if success:
        meter_list = list(dict.fromkeys(row[0] for row in meters))
        rows, success, message = timescale_select_chunks(source_query, meter_list)
        if success:
            rows = list({(row[0], row[1]): row for row in rows}.values())
            result, success, message = pg_insert(table, insert_query, rows, operation_date, can_be_many_per_day=True)
            message = f'meters: {len(meter_list)}, {message}'
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_meter_load_profile_task(source_name, meters_query, source_query, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_meter_load_profile(meters_query, source_query, table, insert_query, operation_date)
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


def _unix_time(value):
    return datetime.fromtimestamp(value, tz=timezone.utc) if value is not None else None


def fetch_current_weather(url, lat, lon):
    try:
        response = requests.get(
            url,
            params={'lat': lat, 'lon': lon, 'units': 'metric', 'lang': 'ru', 'appid': vars.OPENWEATHER_API_KEY},
            timeout=30,
        )
    except Exception as e:
        return (None, None), 0, _error(e)
    if response.status_code != 200:
        return (response.status_code, None), 0, f'error: openweather {response.status_code} {response.text[:300]}'
    try:
        return (response.status_code, response.json()), 1, SUCCESS_MESSAGE
    except Exception as e:
        return (response.status_code, None), 0, _error(e)


def weather_history_row(area_id, city_name, lat, lon, payload):
    if isinstance(payload.get('data'), list):
        data = payload.get('data') or []
        if not data:
            return None
        current = data[0]
        main, sun, wind = current, current, current
        clouds = current.get('clouds')
        wind_speed, wind_deg, wind_gust = current.get('wind_speed'), current.get('wind_deg'), current.get('wind_gust')
        dew_point, uvi, alerts = current.get('dew_point'), current.get('uvi'), current.get('alerts')
    elif isinstance(payload.get('main'), dict):
        current = payload
        main, sun, wind = payload['main'], payload.get('sys') or {}, payload.get('wind') or {}
        clouds = (payload.get('clouds') or {}).get('all')
        wind_speed, wind_deg, wind_gust = wind.get('speed'), wind.get('deg'), wind.get('gust')
        dew_point, uvi, alerts = None, None, None
    else:
        return None
    condition = (current.get('weather') or [{}])[0]
    now = datetime.now().astimezone()
    return (
        area_id, city_name or None, lat, lon,
        _unix_time(current.get('dt')), _unix_time(sun.get('sunrise')), _unix_time(sun.get('sunset')),
        main.get('temp'), main.get('feels_like'), main.get('pressure'), main.get('humidity'),
        dew_point, uvi, clouds, current.get('visibility'),
        wind_speed, wind_deg, wind_gust,
        (current.get('rain') or {}).get('1h'), (current.get('snow') or {}).get('1h'),
        condition.get('id'), condition.get('main'), condition.get('description'), condition.get('icon'),
        Json(alerts) if alerts is not None else None, Json(payload),
        now, now,
    )


def weather_available(daily_limit, leftover, last_run_date, today):
    return leftover if last_run_date == today and leftover is not None else daily_limit


def weather_threshold(interval_minutes):
    return datetime.now().astimezone() - timedelta(minutes=interval_minutes, seconds=-WEATHER_TICK_GRACE_SECONDS)


def send_weather_request(cur, config, area_id, city_name, lat, lon, insert_query):
    config_id, url, daily_limit = config[0], config[1], config[2]
    now_local = datetime.now().astimezone()
    available = weather_available(daily_limit, config[6], config[7], now_local.date())
    if available <= 0:
        return None, 0, 'error: daily limit reached, leftover: 0', None
    (status_code, payload), success, message = fetch_current_weather(url, lat, lon)
    cur.execute(
        queries.PG_WEATHER_API_CONFIG_UPDATE,
        (available - 1, now_local.date(), now_local.time().replace(microsecond=0, tzinfo=None), status_code, config_id),
    )
    cur.execute(queries.PG_WEATHER_API_CONFIG_HISTORY_INSERT, (config_id,))
    row = weather_history_row(area_id, city_name, lat, lon, payload) if success else None
    if success and row is None:
        success, message = 0, 'error: openweather response has no data'
    if row is None:
        return None, 0, f'{message} | leftover: {available - 1}', available - 1
    cur.execute(insert_query, row)
    return cur.rowcount, 1, f'inserted: {cur.rowcount}, temp: {row[7]}, status: {status_code}, leftover: {available - 1}', available - 1


def retrieve_weather(config_query, table, insert_query):
    start = time.perf_counter()
    result, success, message, skipped = None, 0, None, False
    conn, conn_success, conn_message = get_pg_connection()
    if not conn_success:
        message = conn_message
    else:
        try:
            with conn, conn.cursor() as cur:
                cur.execute(config_query)
                config = cur.fetchone()
                if config is None:
                    message = 'error: active weather api config not found'
                else:
                    lat, lon, city_name, interval_minutes = config[3], config[4], config[5], config[8]
                    cur.execute(queries.PG_WEATHER_LATEST_POINT, (lat, lon))
                    latest = cur.fetchone()
                    if latest and latest[0] and latest[0] > weather_threshold(interval_minutes):
                        success, skipped = 1, True
                        message = f'skipped: last weather {latest[0].astimezone():%H:%M} is newer than {interval_minutes} min'
                    elif not vars.OPENWEATHER_API_KEY:
                        message = 'error: OPENWEATHER_API_KEY is empty'
                    else:
                        result, success, message, _ = send_weather_request(cur, config, None, city_name, lat, lon, insert_query)
        except Exception as e:
            result, success, message = None, 0, _error(e)
        finally:
            conn.close()
    minutes = round((time.perf_counter() - start) / 60, 2)
    if not skipped:
        write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message, skipped


def retrieve_area_weather(config_query, points_query, table, insert_query):
    start = time.perf_counter()
    result, success, message, skipped = None, 0, None, False
    configs, config_success, config_message = pg_select(config_query)
    points, points_success, points_message = pg_select(points_query)
    latest_rows, latest_success, latest_message = pg_select(queries.PG_WEATHER_AREAS_LATEST)
    if not (config_success and points_success and latest_success):
        message = config_message if not config_success else points_message if not points_success else latest_message
    elif not configs:
        message = 'error: active weather api config not found'
    else:
        latest = {int(area_id): update_time for area_id, update_time in latest_rows}
        threshold = weather_threshold(configs[0][8])
        stale = [(area_id, lat, lon) for area_id, lat, lon in points if latest.get(int(area_id)) is None or latest[int(area_id)] <= threshold]
        stale.sort(key=lambda p: latest.get(int(p[0])) or datetime.min.replace(tzinfo=timezone.utc))
        if not stale:
            success, skipped = 1, True
            message = f'skipped: all {len(points)} areas are fresh'
        elif not vars.OPENWEATHER_API_KEY:
            message = 'error: OPENWEATHER_API_KEY is empty'
        else:
            sent, inserted, failed, leftover, stop = 0, 0, [], None, None
            conn, conn_success, conn_message = get_pg_connection()
            if not conn_success:
                message = conn_message
            else:
                try:
                    for area_id, lat, lon in stale:
                        if sent:
                            time.sleep(vars.OPENWEATHER_REQUEST_DELAY_SECONDS)
                        with conn, conn.cursor() as cur:
                            cur.execute(config_query)
                            config = cur.fetchone()
                            if config is None:
                                stop = 'error: active weather api config not found'
                                break
                            cur.execute(queries.PG_WEATHER_AREA_LATEST, (area_id,))
                            area_latest = cur.fetchone()
                            if area_latest and area_latest[0] and area_latest[0] > weather_threshold(config[8]):
                                continue
                            row_result, row_success, row_message, row_leftover = send_weather_request(cur, config, area_id, None, lat, lon, insert_query)
                        if row_leftover is None:
                            stop = row_message
                            break
                        sent += 1
                        leftover = row_leftover
                        if row_success:
                            inserted += row_result
                        else:
                            failed.append(f'{area_id}: {row_message}')
                            write_log(table, f'{area_id}: {row_message}', 'ERROR')
                except Exception as e:
                    stop = _error(e)
                finally:
                    conn.close()
                result = inserted
                success = 1 if inserted or (not failed and not stop) else 0
                message = f'total: {len(points)}, stale: {len(stale)}, sent: {sent}, inserted: {inserted}, failed: {len(failed)}, leftover: {leftover}'
                if stop:
                    message = f'{message} | {stop}'
                if failed:
                    message = f'{message} | {"; ".join(failed)[:500]}'
    minutes = round((time.perf_counter() - start) / 60, 2)
    if not skipped:
        write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message, skipped


def run_weather_task(source_name, config_query, table, insert_query):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message, _ = retrieve_weather(config_query, table, insert_query)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def tick_weather_task(source_name, config_query, table, insert_query):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message, skipped = retrieve_weather(config_query, table, insert_query)
    if skipped:
        return result, success, message
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def run_area_weather_task(source_name, config_query, points_query, table, insert_query):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message, _ = retrieve_area_weather(config_query, points_query, table, insert_query)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def tick_area_weather_task(source_name, config_query, points_query, table, insert_query):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message, skipped = retrieve_area_weather(config_query, points_query, table, insert_query)
    if skipped:
        return result, success, message
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def radiomer_get(params):
    try:
        response = requests.get(
            vars.RADIOMER_URL,
            params=params,
            auth=(vars.RADIOMER_USER, vars.RADIOMER_PASSWORD),
            timeout=60,
        )
        response.raise_for_status()
        return (response.json() or {}).get('elect') or [], 1, SUCCESS_MESSAGE
    except Exception as e:
        return None, 0, f'{params}: {_error(e)}'


def radiomer_name(item):
    return item.get('regionName') or item.get('name')


def radiomer_row(level, parent, item):
    return (
        level,
        parent.get('id'), radiomer_name(parent),
        item.get('id'), radiomer_name(item),
        item.get('meterTotal'), item.get('dayActiveTotal'), item.get('monthActiveTotal'),
        item.get('status'), item.get('online'), item.get('modems'), item.get('size'),
    )


def radiomer_collect():
    rows = []
    countries, success, message = radiomer_get({'Region': 'null', 'parentId': 0})
    if not success:
        return None, 0, message
    for country in countries:
        regions, success, message = radiomer_get({'Region': 'null', 'parentId': country.get('id')})
        if not success:
            return None, 0, message
        for region in regions:
            rows.append(radiomer_row('REGION', country, region))
            districts, success, message = radiomer_get({'Region': 'null', 'parentId': region.get('id')})
            if not success:
                return None, 0, message
            for district in districts:
                rows.append(radiomer_row('DISTRICT', region, district))
                objects, success, message = radiomer_get({'District': 'null', 'parentId': district.get('id')})
                if not success:
                    return None, 0, message
                for obj in objects:
                    rows.append(radiomer_row('OBJECT', district, obj))
    return rows, 1, SUCCESS_MESSAGE


def retrieve_radiomer_tree(table, insert_query, operation_date=None, can_be_many_per_day=False):
    start = time.perf_counter()
    result = None
    rows, success, message = radiomer_collect()
    if success:
        result, success, message = pg_insert(table, insert_query, rows, operation_date, can_be_many_per_day)
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_radiomer_tree_task(source_name, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_radiomer_tree(table, insert_query, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def run_radiomer_tree_task_many(source_name, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_radiomer_tree(table, insert_query, operation_date, can_be_many_per_day=True)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


RADIOMER_INFO_WORKERS = 10


def radiomer_time(value):
    try:
        return datetime.strptime(str(value), '%Y%m%d%H%M%S') if value else None
    except ValueError:
        return None


def radiomer_meters():
    meters = {}
    countries, success, message = radiomer_get({'Region': 'null', 'parentId': 0})
    if not success:
        return None, 0, message
    for country in countries:
        regions, success, message = radiomer_get({'Region': 'null', 'parentId': country.get('id')})
        if not success:
            return None, 0, message
        for region in regions:
            districts, success, message = radiomer_get({'Region': 'null', 'parentId': region.get('id')})
            if not success:
                return None, 0, message
            for district in districts:
                objects, success, message = radiomer_get({'District': 'null', 'parentId': district.get('id')})
                if not success:
                    return None, 0, message
                for obj in objects:
                    for meter in obj.get('meterItems') or []:
                        if meter.get('id') is not None and meter['id'] not in meters:
                            meters[meter['id']] = obj
    return meters, 1, SUCCESS_MESSAGE


def radiomer_meter_info_row(parent, info):
    meter_type = info.get('type') or {}
    type_text = meter_type.get('text')
    tarifs = info.get('tarifs')
    return (
        parent.get('id'), radiomer_name(parent),
        info.get('id'), str(info['number']) if info.get('number') is not None else None, info.get('name'), info.get('description'), info.get('key'),
        meter_type.get('id'), type_text.strip() if isinstance(type_text, str) else type_text,
        info.get('uG'), info.get('iG'),
        info.get('aAmper'), info.get('bAmper'), info.get('cAmper'),
        info.get('aVolt'), info.get('bVolt'), info.get('cVolt'),
        info.get('frequency'),
        info.get('a_uu'), info.get('b_uu'), info.get('c_uu'),
        info.get('a_ui'), info.get('b_ui'), info.get('c_ui'),
        info.get('a_apower'), info.get('b_apower'), info.get('c_apower'),
        info.get('a_rpower'), info.get('b_rpower'), info.get('c_rpower'),
        info.get('a_spower'), info.get('b_spower'), info.get('c_spower'),
        info.get('aPowerTotal'), info.get('rPowerTotal'),
        info.get('wtotal'), info.get('qtotal'), info.get('nwtotal'), info.get('nqtotal'),
        info.get('prevHalfW'),
        info.get('firstWtotal'), info.get('firstQtotal'), info.get('firstNWtotal'), info.get('firstNQtotal'),
        info.get('yesterdayWtotal'), info.get('yesterdayQtotal'), info.get('yesterdayNWtotal'), info.get('yesterdayNQtotal'),
        info.get('onTimeCount'), info.get('sorting'), info.get('currentLimit'), info.get('temperature'), info.get('oilLevel'),
        info.get('addStatus'), info.get('neatralStatus'), info.get('consumer'), info.get('visible'),
        info.get('status'), info.get('alarm'), info.get('alarmText'),
        radiomer_time(info.get('firstDayInt')), radiomer_time(info.get('yesterdayInt')),
        radiomer_time(info.get('startTime')), radiomer_time(info.get('lastTime')),
        Json(tarifs) if tarifs is not None else None,
    )


def radiomer_meter_info(meter_id):
    items, success, message = radiomer_get({'Info': 'null', 'Id': meter_id})
    if not success:
        return None, 0, message
    if not items:
        return None, 0, f'{meter_id}: empty'
    return items[0], 1, SUCCESS_MESSAGE


def radiomer_meter_info_collect():
    meters, success, message = radiomer_meters()
    if not success:
        return None, 0, message, None
    rows, failed = [], []
    with ThreadPoolExecutor(max_workers=RADIOMER_INFO_WORKERS) as executor:
        results = executor.map(radiomer_meter_info, list(meters))
        for (meter_id, parent), (info, info_success, info_message) in zip(meters.items(), results):
            if info_success:
                rows.append(radiomer_meter_info_row(parent, info))
            else:
                failed.append(info_message)
    note = f'meters: {len(meters)}, failed: {len(failed)}'
    if failed:
        note = f'{note} | {"; ".join(failed)[:500]}'
    return rows, 1, SUCCESS_MESSAGE, note


def retrieve_radiomer_meter_info(table, insert_query, operation_date=None, can_be_many_per_day=False):
    start = time.perf_counter()
    result = None
    rows, success, message, note = radiomer_meter_info_collect()
    if success:
        result, success, message = pg_insert(table, insert_query, rows, operation_date, can_be_many_per_day)
        message = f'{note}, {message}'
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_radiomer_meter_info_task(source_name, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_radiomer_meter_info(table, insert_query, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def run_radiomer_meter_info_task_many(source_name, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_radiomer_meter_info(table, insert_query, operation_date, can_be_many_per_day=True)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message


def retrieve_import_pg_many(pg_query, table, insert_query, operation_date=None):
    start = time.perf_counter()
    result = None
    rows, success, message = pg_select(pg_query)
    if success:
        result, success, message = pg_insert(table, insert_query, rows, operation_date, can_be_many_per_day=True)
    minutes = round((time.perf_counter() - start) / 60, 2)
    write_log(table, f'{message} | {minutes} min', 'INFO' if success else 'ERROR')
    return result, success, message


def run_task_pg_many(source_name, pg_query, table, insert_query, operation_date=None):
    started_at = datetime.now().astimezone()
    start = time.perf_counter()
    result, success, message = retrieve_import_pg_many(pg_query, table, insert_query, operation_date)
    minutes = round((time.perf_counter() - start) / 60, 2)

    _, history_success, history_message = write_history(source_name, success, f'{message} | {minutes} min', started_at)
    if not history_success:
        write_log(table, f'history: {history_message}', 'ERROR')

    return result, success, message
