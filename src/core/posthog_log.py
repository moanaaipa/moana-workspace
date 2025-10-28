"""Simplified posthog logging - disabled for bot usage"""

from .config import config


class MockPosthog:
    """Mock Posthog client that does nothing"""

    def capture(self, *args, **kwargs):
        pass

    def identify(self, *args, **kwargs):
        pass


# Check if PostHog is configured
if hasattr(config, 'POSTHOG_API_KEY') and config.POSTHOG_API_KEY:
    try:
        from posthog import Posthog
        posthog_log = Posthog(config.POSTHOG_API_KEY, host='https://us.i.posthog.com', debug=False)
    except Exception:
        posthog_log = MockPosthog()
else:
    posthog_log = MockPosthog()