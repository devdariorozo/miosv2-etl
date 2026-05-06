
from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients,GeneralParameters,Dues,Phones
from django.db import connection
import json


import environ

env = environ.Env()
environ.Env.read_env()

class LoadClients(Load):
    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.updated_at = timezone.now()
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()



    def process(self):
        df = pd.read_excel( self.upload.file )
        df = df.rename(columns=lambda x: x.strip())
        df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)


        #Check required fields
        req_columns = ['SK','Nombres','Mora Inicio','Nit','Oblig','Telefono 1','Telefono 2','Telefono 3','Producto1','Fecha Traslado Para Cobro',"Saldo Total con Honorarios"]

        diff_req = set(req_columns) - set(df.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        df = df[req_columns]

        #Clean data
        for c in df.columns:
            if c != 'Fecha Traslado Para Cobro':
                df[c] = df[c].astype("string")

        df['Fecha Traslado Para Cobro'] = pd.to_datetime(df['Fecha Traslado Para Cobro'], errors='coerce')
        if df['Fecha Traslado Para Cobro'].isnull().sum() > 0:
            raise Exception("Hay valores en el campo Fecha Traslado Para Cobro no validos")




        #Create clients if not exists
        clients_qry = Clients.objects.all()
        clients = pd.DataFrame(clients_qry.values("identification")) if clients_qry.count() > 0 else pd.DataFrame(columns = ["identification"])
        df = df.merge( clients , how="left"  , left_on="Nit", right_on="identification")


        df_clients = df[df["identification"].isnull()][["Nombres","Nit"]].rename(columns={
            "Nombres":"completed_name",
            "Nit":"identification",
        })
        other_information                 = {
                                            "age"                                 : 0,
                                            "email"                               : None,
                                            "city_address"                        : None,
                                            "date_of_birth"                       : None,
                                            "city_issuance_identification"        : None,
                                            "social_security_affiliation_type"    : None
                                            }
        df_clients["other_information"]   = pd.Series([other_information] * len(df_clients))
        df_clients["campaign_id"]         = 1
        df_clients["document_type_id"]    = 1
        df_clients["clasification_id"]    = 8
        df_clients["grace_days"]          = 0
        df_clients["num_managements"]     = 0
        df_clients["created_at"]          = timezone.now()
        df_clients["updated_at"]          = timezone.now()
        df_clients = df_clients.drop_duplicates(subset=["identification"])
        df.drop(columns=["identification"] , inplace=True)
        self.bulk_create(df_clients,Clients,df_clients.columns)

        #Create dues if not eixsts
        clients_qry = Clients.objects.all()
        clients = pd.DataFrame(clients_qry.values("identification","id")) \
                .rename(columns={"id":"client_id"})
        df = df.merge( clients , how="left"  , left_on="Nit", right_on="identification")


        dues_qry = Dues.objects.order_by("id").all()
        dues = pd.DataFrame(dues_qry.values("obligation")) if dues_qry.count() > 0 else pd.DataFrame(columns = ["obligation"])
        dues["dues_model"] = dues_qry
        df = df.merge(dues , how="left" , left_on = "Oblig" , right_on="obligation" )
        df_dues = df[df["obligation"].isnull() ] \
                [['SK','Mora Inicio','Oblig','Producto1','Fecha Traslado Para Cobro','client_id',"Saldo Total con Honorarios"]].rename(
                    columns = {
                        'SK':"capital_balance",
                        'Mora Inicio':"days_overdue",
                        'Oblig':"obligation",
                        'Producto1':"product",
                        'Fecha Traslado Para Cobro':"punishment_date",
                        "Saldo Total con Honorarios":"total_balance"
                    }
                )
        df_dues["campaign_id"]                = 1
        df_dues["current_capital_balance"]    = df_dues["capital_balance"]
        df_dues["state"]                      = GeneralParameters.objects.get(id = 186)
        df_dues["created_at"]                 = timezone.now()
        df_dues["updated_at"]                 = timezone.now()

        df_dues.drop_duplicates(subset=["obligation"],inplace=True)
        self.bulk_create(df_dues,Dues,df_dues.columns)

        #phones
        df_phones = df[["client_id","Telefono 1"]].rename(columns={"Telefono 1":"telephone"})
        df_phones = pd.concat([df_phones,df[["client_id","Telefono 2"]].rename(columns={"Telefono 2":"telephone"}) ])
        df_phones = pd.concat([df_phones,df[["client_id","Telefono 3"]].rename(columns={"Telefono 3":"telephone"}) ])
        df_phones = df_phones.drop_duplicates()
        df_phones = df_phones[df_phones["telephone"].str.len() > 5]

        phones = Phones.objects.values("client_id","telephone")
        ph = pd.DataFrame(phones) if phones.count() > 0 else pd.DataFrame(columns = ["client_id","telephone"])
        df_phones = df_phones.merge(ph , how="left" , on=["client_id","telephone"] , indicator=True)
        df_phones = df_phones[df_phones["_merge"] == "left_only" ].drop(columns = ["_merge"])
        df_phones["user_id"] = 1
        df_phones["campaign_id"] = 1
        df_phones["telephone_type_id"] = 57
        df_phones["place_id"] = 1
        df_phones["is_active"] = 1
        df_phones["bloque_busqueda"] = 0
        df_phones["created_at"] = timezone.now()
        df_phones["updated_at"] = timezone.now()


        self.bulk_create(df_phones,Phones,df_phones.columns)
