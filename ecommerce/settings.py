"""Minimal Django settings for local development scaffold."""
from pathlib import Path
import os
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

IS_VERCEL = os.environ.get('VERCEL') == '1'
if not IS_VERCEL:
    env_path = BASE_DIR / '.env'
    if env_path.exists():
        load_dotenv(env_path)
    local_env_path = BASE_DIR / '.env.local'
    if local_env_path.exists():
        load_dotenv(local_env_path, override=True)

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY') or os.environ.get('SECRET_KEY')
if IS_VERCEL and not SECRET_KEY:
    raise ImproperlyConfigured('Set DJANGO_SECRET_KEY in the Vercel project environment.')
SECRET_KEY = SECRET_KEY or 'replace-this-with-a-secure-key'
DEBUG = os.environ.get('DEBUG', 'False' if IS_VERCEL else 'True').lower() == 'true'
DEFAULT_ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
VERCEL_HOSTS = [
    os.environ[key]
    for key in ('VERCEL_URL', 'VERCEL_BRANCH_URL', 'VERCEL_PROJECT_PRODUCTION_URL')
    if os.environ.get(key)
]
ALLOWED_HOSTS = [
    host.strip()
    for host in ','.join(
        DEFAULT_ALLOWED_HOSTS + VERCEL_HOSTS + [os.environ.get('ALLOWED_HOSTS', '')]
    ).split(',')
    if host.strip()
]
CSRF_TRUSTED_ORIGINS = [
    f'https://{host}'
    for host in VERCEL_HOSTS
]
CSRF_TRUSTED_ORIGINS += [
    origin.strip()
    for origin in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]
if IS_VERCEL:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = not DEBUG
    CSRF_COOKIE_SECURE = not DEBUG
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'products',
    'cart',
    'orders',
    'payments',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'ecommerce.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecommerce.wsgi.application'

# Database configuration: supports MySQL or SQLite (fallback)
DB_ENGINE = os.environ.get(
    'DB_ENGINE',
    'django.db.backends.mysql' if IS_VERCEL else 'django.db.backends.sqlite3',
)
if 'sqlite' in DB_ENGINE.lower():
    if IS_VERCEL:
        raise ImproperlyConfigured('Vercel deployments require a persistent MySQL database.')
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    if IS_VERCEL:
        missing_database_settings = [
            key for key in ('DB_NAME', 'DB_USER', 'DB_PASSWORD', 'DB_HOST')
            if not os.environ.get(key)
        ]
        if missing_database_settings:
            raise ImproperlyConfigured(
                'Set these Vercel database environment variables: '
                + ', '.join(missing_database_settings)
            )
    DATABASES = {
        'default': {
            'ENGINE': DB_ENGINE,
            'NAME': os.environ.get('DB_NAME', 'e-commerce'),
            'USER': os.environ.get('DB_USER', 'root'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
            'PORT': os.environ.get('DB_PORT', '4000' if IS_VERCEL else '3306'),
            'OPTIONS': {
                'charset': 'utf8mb4',
                **(
                    {'ssl_mode': os.environ.get('DB_SSL_MODE', 'VERIFY_IDENTITY')}
                    if IS_VERCEL
                    else {}
                ),
            },
            'CONN_MAX_AGE': 0 if IS_VERCEL else 60,
        }
    }

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
if IS_VERCEL:
    STATICFILES_DIRS.append(('images', BASE_DIR / 'Images'))
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/static/images/' if IS_VERCEL else '/images/'
MEDIA_ROOT = BASE_DIR / 'Images'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Celery / Redis configuration
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TASK_ALWAYS_EAGER = os.environ.get('CELERY_TASK_ALWAYS_EAGER', 'True') == 'True'
