import ssl
import rollbar
from celery import Celery
from celery.utils.log import get_task_logger
from celery.signals import task_failure
# from lmnr import Laminar

from core.config import config

# Laminar.initialize(project_api_key=config.LMNR_API_KEY)


if config.APP_MODE == 'celery':
    rollbar.init(config.ROLLBAR_CELERY_TOKEN, config.ENVIRONMENT)


    def celery_base_data_hook(request, data):
        data['framework'] = 'celery'


    rollbar.BASE_DATA_HOOK = celery_base_data_hook


if config.ENVIRONMENT == "production" or config.ENVIRONMENT == "development":
    app = Celery(
        'tasks',
        broker=config.CELERY_BROKER_URL,
        backend=config.CELERY_BROKER_URL,
        broker_use_ssl={
            'ssl_cert_reqs': ssl.CERT_REQUIRED
        },
        redis_backend_use_ssl={
            'ssl_cert_reqs': ssl.CERT_REQUIRED
        },
    )
else:
    app = Celery(
        'tasks',
        broker=config.CELERY_BROKER_URL,
        backend=config.CELERY_BROKER_URL,
    )


app.conf.beat_schedule = {
    'clean-budget': {
        'task': 'tasks.agent_tasks.delete_budget_task',
        'schedule': 10800, # every 3 hours
        'args': ()
    },
    'daily-insight-task': {
        'task': 'tasks.agent_tasks.daily_insight_task',
        'schedule': 10800, # every 3 hours
        'args': ()
    },
    'daily-schema-task': {
        'task': 'tasks.agent_tasks.daily_schema_task',
        'schedule': 10800*2,  # every 3 hours
        'args': ()
    },
}

logger = get_task_logger(__name__)


if config.APP_MODE == 'celery':
    @task_failure.connect
    def handle_task_failure(**kw):
        rollbar.report_exc_info(extra_data=kw)

from tasks import tasks
from tasks import agent_tasks

import llms