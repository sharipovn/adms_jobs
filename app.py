from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, jsonify

import vars
from runner import process_run_requests, process_schedule_tick, process_weather_tick, process_weather_areas_tick

RUN_POLL_SECONDS = 10
SCHEDULE_TICK_SECONDS = 60
WEATHER_TICK_SECONDS = 60

app = Flask(__name__)


@app.get('/health')
def health():
    return jsonify({'status': 'ok'})


def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        process_run_requests,
        'interval',
        seconds=RUN_POLL_SECONDS,
        id='process_run_requests',
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        process_schedule_tick,
        'interval',
        seconds=SCHEDULE_TICK_SECONDS,
        id='process_schedule_tick',
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        process_weather_tick,
        'interval',
        seconds=WEATHER_TICK_SECONDS,
        next_run_time=datetime.now(),
        id='process_weather_tick',
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        process_weather_areas_tick,
        'interval',
        seconds=WEATHER_TICK_SECONDS,
        id='process_weather_areas_tick',
        max_instances=1,
        coalesce=True,
        next_run_time=datetime.now(),
    )
    scheduler.start()
    return scheduler


if __name__ == '__main__':
    start_scheduler()
    app.run(host='127.0.0.1', port=vars.APP_PORT, use_reloader=False)
