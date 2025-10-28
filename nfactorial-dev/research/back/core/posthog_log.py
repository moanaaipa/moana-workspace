from posthog import Posthog
from .config import config

is_local = config.ENVIRONMENT != "production"

posthog_log = Posthog(config.POSTHOG_API_KEY, host='https://us.i.posthog.com', debug=False)