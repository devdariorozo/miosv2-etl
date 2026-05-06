from cartera_propia.db_selector_middleware import get_current_db_name


class Router:
    def db_for_read(self, model, **hints):
        if model._meta.app_label == 'cartera_wom':
            return 'cartera_wom'
        elif model._meta.app_label == 'cartera_aire':
            return 'cartera_aire'
        elif model._meta.app_label == 'cartera_aaa':
            return 'cartera_aaa'
        elif model._meta.app_label == 'cartera_propia':
            return get_current_db_name()
        elif model._meta.app_label == 'cartera_natura':
            return 'cartera_natura'
        elif model._meta.app_label == 'cartera_directv_cobranza':
            return 'cartera_directv_cobranza'
        elif model._meta.app_label == 'cartera_fidupopular':
            return 'cartera_fidupopular'
        elif model._meta.app_label == 'cartera_entreamigos':
            return 'cartera_entreamigos'
        elif model._meta.app_label == 'cartera_directv':
            return 'cartera_directv'
        elif model._meta.app_label == 'cartera_movistar':
            return 'cartera_movistar'
        elif model._meta.app_label == 'cartera_movistarpremiun':
            return 'cartera_movistarpremiun'
        elif model._meta.app_label == 'cartera_popular_castigo':
            return 'cartera_popular_castigo'
        elif model._meta.app_label == 'cartera_sudameris':
            return 'cartera_sudameris'
        elif model._meta.app_label == 'cartera_alobien':
            return 'cartera_alobien'
        elif model._meta.app_label == 'cartera_publicar':
            return 'cartera_publicar'
        elif model._meta.app_label == 'cartera_experiam':
            return 'cartera_experiam'
        elif model._meta.app_label == 'rrhh':
            return 'rrhh'
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label == 'cartera_wom':
            return 'cartera_wom'
        elif model._meta.app_label == 'cartera_aire':
            return 'cartera_aire'
        elif model._meta.app_label == 'cartera_aaa':
            return 'cartera_aaa'
        elif model._meta.app_label == 'cartera_propia':
            return get_current_db_name()
        elif model._meta.app_label == 'cartera_natura':
            return 'cartera_natura'
        elif model._meta.app_label == 'cartera_directv_cobranza':
            return 'cartera_directv_cobranza'
        elif model._meta.app_label == 'cartera_fidupopular':
            return 'cartera_fidupopular'
        elif model._meta.app_label == 'cartera_entreamigos':
            return 'cartera_entreamigos'
        elif model._meta.app_label == 'cartera_directv':
            return 'cartera_directv'
        elif model._meta.app_label == 'cartera_movistar':
            return 'cartera_movistar'
        elif model._meta.app_label == 'cartera_movistarpremiun':
            return 'cartera_movistarpremiun'
        elif model._meta.app_label == 'cartera_popular_castigo':
            return 'cartera_popular_castigo'
        elif model._meta.app_label == 'cartera_sudameris':
            return 'cartera_sudameris'
        elif model._meta.app_label == 'cartera_alobien':
            return 'cartera_alobien'
        elif model._meta.app_label == 'cartera_publicar':
            return 'cartera_publicar'
        elif model._meta.app_label == 'cartera_experiam':
            return 'cartera_experiam'
        elif model._meta.app_label == 'rrhh':
            return 'rrhh'
        return None

    def allow_relation(self, obj1, obj2, **hints):
        if obj1._meta.app_label == 'cartera_wom' or \
            obj2._meta.app_label == 'cartera_wom':
            return True
        elif obj1._meta.app_label == 'cartera_aire' or \
            obj2._meta.app_label == 'cartera_aire':
            return True
        elif obj1._meta.app_label == 'cartera_aaa' or \
            obj2._meta.app_label == 'cartera_aaa':
            return True
        elif obj1._meta.app_label == 'cartera_propia' or \
            obj2._meta.app_label == 'cartera':
            return True
        elif obj1._meta.app_label == 'cartera_natura' or \
            obj2._meta.app_label == 'cartera_natura':
            return True
        elif obj1._meta.app_label == 'cartera_directv_cobranza' or \
            obj2._meta.app_label == 'cartera_directv_cobranza':
            return True
        elif obj1._meta.app_label == 'cartera_fidupopular' or \
            obj2._meta.app_label == 'cartera_fidupopular':
            return True
        elif obj1._meta.app_label == 'cartera_entreamigos' or \
            obj2._meta.app_label == 'cartera_entreamigos':
            return True
        elif obj1._meta.app_label == 'cartera_directv' or \
            obj2._meta.app_label == 'cartera_directv':
            return True
        elif obj1._meta.app_label == 'cartera_movistar' or \
            obj2._meta.app_label == 'cartera_movistar':
            return True
        elif obj1._meta.app_label == 'cartera_movistarpremiun' or \
            obj2._meta.app_label == 'cartera_movistarpremiun':
            return True
        elif obj1._meta.app_label == 'cartera_popular_castigo' or \
            obj2._meta.app_label == 'cartera_popular_castigo':
            return True
        elif obj1._meta.app_label == 'cartera_sudameris' or \
            obj2._meta.app_label == 'cartera_sudameris':
            return True
        elif obj1._meta.app_label == 'cartera_alobien' or \
            obj2._meta.app_label == 'cartera_alobien':
            return True
        elif obj1._meta.app_label == 'cartera_publicar' or \
            obj2._meta.app_label == 'cartera_publicar':
            return True
        elif obj1._meta.app_label == 'cartera_experiam' or \
            obj2._meta.app_label == 'cartera_experiam':
            return True
        elif obj1._meta.app_label == 'rrhh' or \
            obj2._meta.app_label == 'rrhh':
            return True

        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == 'cartera_wom':
            return db == 'cartera_wom'
        elif app_label == 'cartera_aire':
            return db == 'cartera_aire'
        elif app_label == 'cartera_aaa':
            return db == 'cartera_aaa'
        elif app_label == 'cartera_propia':
            return db == 'cartera'
        elif app_label == 'cartera_natura':
            return db == 'cartera_natura'
        elif app_label == 'cartera_directv_cobranza':
            return db == 'cartera_directv_cobranza'
        elif app_label == 'cartera_fidupopular':
            return db == 'cartera_fidupopular'
        elif app_label == 'cartera_entreamigos':
            return db == 'cartera_entreamigos'
        elif app_label == 'cartera_directv':
            return db == 'cartera_directv'
        elif app_label == 'cartera_movistar':
            return db == 'cartera_movistar'
        elif app_label == 'cartera_movistarpremiun':
            return db == 'cartera_movistarpremiun'
        elif app_label == 'cartera_popular_castigo':
            return db == 'cartera_popular_castigo'
        elif app_label == 'cartera_sudameris':
            return db == 'cartera_sudameris'
        elif app_label == 'cartera_alobien':
            return db == 'cartera_alobien'
        elif app_label == 'cartera_publicar':
            return db == 'cartera_publicar'
        elif app_label == 'cartera_experiam':
            return db == 'cartera_experiam'
        elif app_label == 'rrhh':
            return db == 'rrhh'
        return None
