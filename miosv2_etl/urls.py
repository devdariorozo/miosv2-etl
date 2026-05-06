from django.contrib import admin
from django.urls import path,include

urlpatterns = [
    path('cartera_aire/', include(('cartera_aire.urls', 'cartera_aire'), namespace='cartera_aire')),
    path('cartera_wom/', include(('cartera_wom.urls', 'cartera_wom'), namespace='cartera_wom')),
    path('cartera_aaa/', include(('cartera_aaa.urls', 'cartera_aaa'), namespace='cartera_aaa')),
    path('cartera_propia/', include(('cartera_propia.urls', 'cartera_propia'), namespace='cartera_propia')),
    path('cartera_natura/', include(('cartera_natura.urls', 'cartera_natura'), namespace='cartera_natura')),
    path('cartera_entreamigos/', include(('cartera_entreamigos.urls', 'cartera_entreamigos'), namespace='cartera_entreamigos')),
    path('cartera_directv/', include(('cartera_directv.urls', 'cartera_directv'), namespace='cartera_directv')),
    path('cartera_movistar/', include(('cartera_movistar.urls', 'cartera_movistar'), namespace='cartera_movistar')),
    path('cartera_movistarpremiun/', include(('cartera_movistarpremiun.urls', 'cartera_movistarpremiun'), namespace='cartera_movistarpremiun')),
    path('cartera_directv_cobranza/', include(('cartera_directv_cobranza.urls', 'cartera_directv_cobranza'), namespace='cartera_directv_cobranza')),
    path('cartera_fidupopular/', include(('cartera_fidupopular.urls', 'cartera_fidupopular'), namespace='cartera_fidupopular')),
    path('cartera_popular_castigo/', include(('cartera_popular_castigo.urls', 'cartera_popular_castigo'), namespace='cartera_popular_castigo')),
    path('cartera_sudameris/', include(('cartera_sudameris.urls', 'cartera_sudameris'), namespace='cartera_sudameris')),
    path('cartera_alobien/', include(('cartera_alobien.urls', 'cartera_alobien'), namespace='cartera_alobien')),
    path('cartera_publicar/', include(('cartera_publicar.urls', 'cartera_publicar'), namespace='cartera_publicar')),
    path('cartera_experiam/', include(('cartera_experiam.urls', 'cartera_experiam'), namespace='cartera_experiam')),
]
