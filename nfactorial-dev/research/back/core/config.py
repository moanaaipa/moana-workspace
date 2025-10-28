import os
import base64
from dotenv import load_dotenv

load_dotenv()

class Config:
    ENVIRONMENT = os.getenv("ENVIRONMENT")
    APP_MODE = os.getenv("APP_MODE")

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    DB_USERNAME = os.getenv("DB_USERNAME")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME")

    ASYNC_DB_URL = f"postgresql+asyncpg://{DB_USERNAME}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    DB_URL = f"postgresql://{DB_USERNAME}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

    CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL")

    PULL_REQUEST_TOKEN = os.getenv("GITHUB_TOKEN_PULL_REQUEST")
    POSTHOG_API_KEY = os.getenv("POSTHOG_API_KEY")

    ROLLBAR_FASTAPI_TOKEN = os.getenv("ROLLBAR_FASTAPI_TOKEN")
    ROLLBAR_CELERY_TOKEN = os.getenv("ROLLBAR_CELERY_TOKEN")

    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    CLERK_PEM_KEY = os.getenv("CLERK_PEM_KEY")
    CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY")
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")

    AZURE_OPENAI_O1_API_KEY = os.getenv("AZURE_OPENAI_O1_API_KEY")
    AZURE_OPENAI_O1_ENDPOINT = os.getenv("AZURE_OPENAI_O1_ENDPOINT")

    CLERK_WEBHOOK_SECRET = os.getenv("CLERK_WEBHOOK_SECRET")
    GOOGLE_APPLICATION_CREDENTIALS_JSON = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON")
    GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "./google-service-account.json")
    
    FRONTEND_URL=os.getenv("FRONTEND_URL")
    BACKEND_URL=os.getenv("BACKEND_URL")
    STRIPE_SECRET_KEY=os.getenv("STRIPE_SECRET_KEY")
    STRIPE_WEBHOOK_SECRET=os.getenv("STRIPE_WEBHOOK_SECRET")
    
    JINA_API_KEY = os.getenv("JINA_API_KEY")
    
    RAPID_API_KEY = os.getenv("RAPID_API_KEY")
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")

    CLIENT_SECRET_DRIVE = os.getenv("CLIENT_SECRET_DRIVE")
    CLIENT_ID_DRIVE = os.getenv("CLIENT_ID_DRIVE")

    PPLX_API_KEY = os.getenv("PPLX_API_KEY")

    PROXIES = os.getenv("PROXIES").split(',')

    CLOUD_FUNCTION = os.getenv("CLOUD_FUNCTION")
    CLOUD_FUNCTION_KEY = os.getenv("CLOUD_FUNCTION_KEY")

    LMNR_API_KEY = os.getenv("LMNR_API_KEY")

    KAZDEVS_DB_URL = os.getenv("KAZDEVS_DB_URL")

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    BA_AI_DB_URL = os.getenv("BA_AI_DB_URL")
    
    def __init__(self):
        """Initialize the configuration and create the Google service account file."""
        self.create_google_service_account_file()

    def create_google_service_account_file(self):
        """Create the Google service account JSON file from the environment variable."""
        if not self.GOOGLE_APPLICATION_CREDENTIALS_JSON:
            raise ValueError("GOOGLE_APPLICATION_CREDENTIALS_JSON is not set or empty.")

        try:
            service_account_json = base64.b64decode(self.GOOGLE_APPLICATION_CREDENTIALS_JSON).decode('utf-8')

            with open(self.GOOGLE_APPLICATION_CREDENTIALS, 'w') as f:
                f.write(service_account_json)

            # print(f"Service account file created at: {self.GOOGLE_APPLICATION_CREDENTIALS}")

        except Exception as e:
            raise IOError(f"Failed to create service account file: {e}")

config = Config()