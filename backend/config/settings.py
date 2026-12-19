"""QuantisLAB initial development settings. Do not use as production settings unchanged."""
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
RUNTIME_ROOT = Path('C:/QuantisLAB_Runtime')
ENV_PATH = RUNTIME_ROOT / 'secrets' / 'backend.env'
if not ENV_PATH.is_file():
    raise RuntimeError('Missing runtime config: ' + str(ENV_PATH))
load_dotenv(ENV_PATH, override=False)
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = os.getenv('DJANGO_DEBUG', '0') == '1'
ALLOWED_HOSTS = [v.strip() for v in os.getenv('DJANGO_ALLOWED_HOSTS','127.0.0.1,localhost').split(',') if v.strip()]
INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
    'rest_framework', 'corsheaders',
    'apps.accounts', 'apps.imports', 'apps.rules', 'apps.engine', 'apps.reporting',
    'apps.samples', 'apps.labconfig', 'apps.retest', 'apps.audit',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [], 'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.debug',
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': os.getenv('DB_NAME', 'quantislab'),
    'USER': os.getenv('DB_USER', 'quantislab_app'),
    'PASSWORD': os.environ['DB_PASSWORD'],
    'HOST': os.getenv('DB_HOST', '127.0.0.1'),
    'PORT': os.getenv('DB_PORT', '5432'),
    'CONN_MAX_AGE': 60,
}}
AUTH_PASSWORD_VALIDATORS = [
    {'NAME':'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
LANGUAGE_CODE = 'fa-ir'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = RUNTIME_ROOT / 'static'
# Raw instrument files and generated reports are private; never mount this as static.
MEDIA_ROOT = RUNTIME_ROOT / 'private-files'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
CORS_ALLOWED_ORIGINS = ['http://127.0.0.1:5173', 'http://localhost:5173'] if DEBUG else []
# The Vite dev proxy keeps the browser Origin on 127.0.0.1:5173 while Django sees
# the backend host, so the loopback dev origins must be trusted for CSRF POSTs.
CSRF_TRUSTED_ORIGINS = [
    v.strip()
    for v in os.getenv(
        'DJANGO_CSRF_TRUSTED_ORIGINS',
        'http://127.0.0.1:5173,http://localhost:5173',
    ).split(',')
    if v.strip()
]
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    # An absent session answers 401 (not 403); see apps/accounts/authentication.py.
    'DEFAULT_AUTHENTICATION_CLASSES': ['apps.accounts.authentication.SessionAuthentication401'],
}
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = not DEBUG
X_FRAME_OPTIONS = 'DENY'

# Rotating, sensitive-data-scrubbed application log (020 FR-006).
import os as _os
_LOG_DIR = RUNTIME_ROOT / 'logs'
try:
    _LOG_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'filters': {
        'sensitive': {'()': 'apps.audit.filters.SensitiveDataFilter'},
    },
    'formatters': {
        'standard': {
            'format': '%(asctime)s %(levelname)s %(name)s %(message)s',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
        'rotating_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': str(_LOG_DIR / 'quantislab.log'),
            'maxBytes': 5 * 1024 * 1024,
            'backupCount': 5,
            'filters': ['sensitive'],
            'formatter': 'standard',
            'encoding': 'utf-8',
        },
    },
    'root': {
        'handlers': ['console', 'rotating_file'],
        'level': 'INFO',
    },
}

# 021: local Persian TTF used by the official PDF. Empty means the bundled Vazirmatn
# file under apps/reporting/assets; a missing file stops the render with a clear error.
REPORT_PDF_FONT_FILE = _os.environ.get('REPORT_PDF_FONT_FILE', '')
