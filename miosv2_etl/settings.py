
from pathlib import Path
import environ

env = environ.Env()
environ.Env.read_env()


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-lsvh4pazmnw-@b%+_ph$j%$vqoflvqlmkn$po!)m)*h#jmzx%*'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = env("ALLOWED_HOST").split(",")


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_extensions',
    'cartera_wom',
    'cartera_aire',
    'cartera_aaa',
    'cartera_propia',
    'cartera_natura',
    'cartera_directv_cobranza',
    'cartera_fidupopular',
    'cartera_entreamigos',
    'cartera_directv',
    'cartera_movistar',
    'cartera_movistarpremiun',
    'cartera_popular_castigo',
    'cartera_sudameris',
    'cartera_alobien',
    'cartera_publicar',
    'cartera_experiam',
    'rrhh'
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'cartera_propia.db_selector_middleware.DatabaseSelectorMiddleware',
]

ROOT_URLCONF = 'miosv2_etl.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'miosv2_etl.wsgi.application'


DATABASE_ROUTERS = ['database_routers.router.Router']


# Database
# https://docs.djangoproject.com/en/4.1/ref/settings/#databases

DATABASES = {
    'default':{},
    'cartera_wom': { #wom
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_WOM_NAME"),
        'USER': env("DB_WOM_USER"),
        'PASSWORD': env("DB_WOM_PASSWORD"),
        'HOST': env("DB_WOM_HOST"),
        'PORT': '3306',
    },
    'cartera_aire': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_AIRE_NAME"),
        'USER': env("DB_AIRE_USER"),
        'PASSWORD': env("DB_AIRE_PASSWORD"),
        'HOST': env("DB_AIRE_HOST"),
        'PORT': '3306',
    },
    'cartera_aaa': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_AAA_NAME"),
        'USER': env("DB_AAA_USER"),
        'PASSWORD': env("DB_AAA_PASSWORD"),
        'HOST': env("DB_AAA_HOST"),
        'PORT': '3306',
    },
    'cartera_movistar': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_MOVISTAR_NAME"),
        'USER': env("DB_MOVISTAR_USER"),
        'PASSWORD': env("DB_MOVISTAR_PASSWORD"),
        'HOST': env("DB_MOVISTAR_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera_movistarpremiun': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_MOVISTARPREMIUN_NAME"),
        'USER': env("DB_MOVISTARPREMIUN_USER"),
        'PASSWORD': env("DB_MOVISTARPREMIUN_PASSWORD"),
        'HOST': env("DB_MOVISTARPREMIUN_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera_popular_castigo': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_POPULAR_CASTIGO_NAME"),
        'USER': env("DB_POPULAR_CASTIGO_USER"),
        'PASSWORD': env("DB_POPULAR_CASTIGO_PASSWORD"),
        'HOST': env("DB_POPULAR_CASTIGO_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera_sudameris': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_SUDAMERIS_NAME"),
        'USER': env("DB_SUDAMERIS_USER"),
        'PASSWORD': env("DB_SUDAMERIS_PASSWORD"),
        'HOST': env("DB_SUDAMERIS_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera_alobien': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_ALOBIEN_NAME"),
        'USER': env("DB_ALOBIEN_USER"),
        'PASSWORD': env("DB_ALOBIEN_PASSWORD"),
        'HOST': env("DB_ALOBIEN_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera_publicar': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_PUBLICAR_NAME"),
        'USER': env("DB_PUBLICAR_USER"),
        'PASSWORD': env("DB_PUBLICAR_PASSWORD"),
        'HOST': env("DB_PUBLICAR_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera_experiam': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_EXPERIAM_NAME"),
        'USER': env("DB_EXPERIAM_USER"),
        'PASSWORD': env("DB_EXPERIAM_PASSWORD"),
        'HOST': env("DB_EXPERIAM_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'cartera': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_PROPIA_NAME"),
        'USER': env("DB_PROPIA_USER"),
        'PASSWORD': env("DB_PROPIA_PASSWORD"),
        'HOST': env("DB_PROPIA_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera_natura': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_NATURA_NAME"),
        'USER': env("DB_NATURA_USER"),
        'PASSWORD': env("DB_NATURA_PASSWORD"),
        'HOST': env("DB_NATURA_HOST"),
        'PORT': '3306',
    },
    'cartera_directv_cobranza': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_DIRECTV_COBRANZA_NAME"),
        'USER': env("DB_DIRECTV_COBRANZA_USER"),
        'PASSWORD': env("DB_DIRECTV_COBRANZA_PASSWORD"),
        'HOST': env("DB_DIRECTV_COBRANZA_HOST"),
        'PORT': '3306',
    },
    'cartera_fidupopular': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_FIDUPOPULAR_NAME"),
        'USER': env("DB_FIDUPOPULAR_USER"),
        'PASSWORD': env("DB_FIDUPOPULAR_PASSWORD"),
        'HOST': env("DB_FIDUPOPULAR_HOST"),
        'PORT': '3306',
    },
    'cartera_entreamigos': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_ENTREAMIGOS_NAME"),
        'USER': env("DB_ENTREAMIGOS_USER"),
        'PASSWORD': env("DB_ENTREAMIGOS_PASSWORD"),
        'HOST': env("DB_ENTREAMIGOS_HOST"),
        'PORT': '3306',
    },
    'cartera_directv': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_DIRECTV_NAME"),
        'USER': env("DB_DIRECTV_USER"),
        'PASSWORD': env("DB_DIRECTV_PASSWORD"),
        'HOST': env("DB_DIRECTV_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4'
        }
    },
    'rrhh': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_RRHH_NAME"),
        'USER': env("DB_RRHH_USER"),
        'PASSWORD': env("DB_RRHH_PASSWORD"),
        'HOST': env("DB_RRHH_HOST"),
        'PORT': '3306',
    },

    'cartera-propia-tuya-comercial-agosto-2022': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYA_AGOSTO_2022_NAME"),
        'USER': env("DB_TUYA_AGOSTO_2022_USER"),
        'PASSWORD': env("DB_TUYA_AGOSTO_2022_PASSWORD"),
        'HOST': env("DB_TUYA_AGOSTO_2022_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },

    'cartera-propia-tuya-comercial-junio-2022': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYA_2022_NAME"),
        'USER': env("DB_TUYA_2022_USER"),
        'PASSWORD': env("DB_TUYA_2022_PASSWORD"),
        'HOST': env("DB_TUYA_2022_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-serfinanza-bogota': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYA_SERFINANZA_2022_NAME"),
        'USER': env("DB_TUYA_SERFINANZA_2022_USER"),
        'PASSWORD': env("DB_TUYA_SERFINANZA_2022_PASSWORD"),
        'HOST': env("DB_TUYA_SERFINANZA_2022_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-propia-tuya-comercial-2021': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYA_MEDELLIN_2021_NAME"),
        'USER': env("DB_TUYA_MEDELLIN_2021_USER"),
        'PASSWORD': env("DB_TUYA_MEDELLIN_2021_PASSWORD"),
        'HOST': env("DB_TUYA_MEDELLIN_2021_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-propia-banco-popular-2021': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_POPULAR_2021_NAME"),
        'USER': env("DB_POPULAR_2021_USER"),
        'PASSWORD': env("DB_POPULAR_2021_PASSWORD"),
        'HOST': env("DB_POPULAR_2021_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-falabella-2021': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_FALABELLA_2021_NAME"),
        'USER': env("DB_FALABELLA_2021_USER"),
        'PASSWORD': env("DB_FALABELLA_2021_PASSWORD"),
        'HOST': env("DB_FALABELLA_2021_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-falabella-2020': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_FALABELLA_2020_NAME"),
        'USER': env("DB_FALABELLA_2020_USER"),
        'PASSWORD': env("DB_FALABELLA_2020_PASSWORD"),
        'HOST': env("DB_FALABELLA_2020_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-propia-banco-popular-2020': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_POPULAR_2020_NAME"),
        'USER': env("DB_POPULAR_2020_N_USER"),
        'PASSWORD': env("DB_POPULAR_2020_N_PASSWORD"),
        'HOST': env("DB_POPULAR_2020_N_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-propia-tuya-judicializada-2021': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYA_JUD_2021_NAME"),
        'USER': env("DB_TUYA_JUD_2021_USER"),
        'PASSWORD': env("DB_TUYA_JUD_2021_PASSWORD"),
        'HOST': env("DB_TUYA_JUD_2021_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-propia-tuya-judicializada-2022': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYA_MEDELLIN_JUD_2022_NAME"),
        'USER': env("DB_TUYA_MEDELLIN_USER"),
        'PASSWORD': env("DB_TUYA_MEDELLIN_PASSWORD"),
        'HOST': env("DB_TUYA_MEDELLIN_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-popular-2023': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_CARTERA_POPULAR_NAME"),
        'USER': env("DB_CARTERA_POPULA_USER"),
        'PASSWORD': env("DB_CARTERA_POPULA_PASSWORD"),
        'HOST': env("DB_CARTERA_POPULA_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-serfinanza-2023': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_SERFINANZA_2023_NAME"),
        'USER': env("DB_SERFINANZA_202_USER"),
        'PASSWORD': env("DB_SERFINANZA_202_PASSWORD"),
        'HOST': env("DB_SERFINANZA_202_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-propia-banco-falabella-2024': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_FALABELLA2024_NAME"),
        'USER': env("DB_FALABELLA2024_USER"),
        'PASSWORD': env("DB_FALABELLA2024_PASSWORD"),
        'HOST': env("DB_FALABELLA2024_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'tuya_demo': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_TUYADEMO_NAME"),
        'USER': env("DB_TUYADEMO_USER"),
        'PASSWORD': env("DB_TUYADEMO_PASSWORD"),
        'HOST': env("DB_TUYADEMO_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'banco-bogota-2024': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_BOGOTA_2024_NAME"),
        'USER': env("DB_BOGOTA_2024_USER"),
        'PASSWORD': env("DB_BOGOTA_2024_PASSWORD"),
        'HOST': env("DB_BOGOTA_2024_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-serfinanza-2024': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_SERFINANZA_2024_NAME"),
        'USER': env("DB_SERFINANZA_2024_USER"),
        'PASSWORD': env("DB_SERFINANZA_2024_PASSWORD"),
        'HOST': env("DB_SERFINANZA_2024_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'banco-nu': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_NU_NAME"),
        'USER': env("DB_NU_USER"),
        'PASSWORD': env("DB_NU_PASSWORD"),
        'HOST': env("DB_NU_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-serfinanza-2025': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_SERFINANZA2025_NAME"),
        'USER': env("DB_SERFINANZA2025_USER"),
        'PASSWORD': env("DB_SERFINANZA2025_PASSWORD"),
        'HOST': env("DB_SERFINANZA2025_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera-v2-serfinanza2025': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_SERFINANZA_2025_2_NAME"),
        'USER': env("DB_SERFINANZA_2025_2_USER"),
        'PASSWORD': env("DB_SERFINANZA_2025_2_PASSWORD"),
        'HOST': env("DB_SERFINANZA_2025_2_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'banco-bogota-2025': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_BOGOTA_2025_NAME"),
        'USER': env("DB_BOGOTA_2025_USER"),
        'PASSWORD': env("DB_BOGOTA_2025_PASSWORD"),
        'HOST': env("DB_BOGOTA_2025_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
    'cartera_banco_bbva': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': env("DB_BBVA_NAME"),
        'USER': env("DB_BBVA_USER"),
        'PASSWORD': env("DB_BBVA_PASSWORD"),
        'HOST': env("DB_BBVA_HOST"),
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    },
}


# Password validation
# https://docs.djangoproject.com/en/4.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/4.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'America/Bogota'

USE_I18N = True

USE_TZ = False


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.1/howto/static-files/

STATIC_URL = 'static/'

# Default primary key field type
# https://docs.djangoproject.com/en/4.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


#LOGGING = {
#    'version': 1,
#    'filters': {
#        'require_debug_true': {
#            '()': 'django.utils.log.RequireDebugTrue',
#        }
#    },
#    'handlers': {
#        'console': {
#            'level': 'DEBUG',
#            'filters': ['require_debug_true'],
#            'class': 'logging.StreamHandler',
#        }
#    },
#    'loggers': {
#        'django.db.backends': {
#            'level': 'DEBUG',
#            'handlers': ['console'],
#        }
#    }
#}
