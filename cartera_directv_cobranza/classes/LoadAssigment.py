
from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_directv_cobranza.models import Dues,Clients, GeneralParameters,Addresses,Phones,Emails
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar


import environ

env = environ.Env()
environ.Env.read_env()

class LoadAssigment(Load):

    def __init__(self, *args):
        super().__init__(*args)
        try:
            # Save juditial file\
            pass
            # self.jud_file = self.get_jud_file()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.administrative_file  = self.upload.file
            self.upload.state = "finalizado"
            self.upload.save()
            raise Exception( str(e))


    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.updated_at = timezone.now()
            self.upload.administrative_file  = self.upload.file
            self.upload.visibility_error = False
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.administrative_file  = self.upload.file
            self.upload.save()

    def process(self):

        # Read files
        type_columns = {"CODIGO IBS":str,"DATO10":str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        self.check_columns(df_admin)
        errors = pd.DataFrame(columns=["CODIGO IBS","Error"])

        df_admin["load_type"] = GeneralParameters.objects.get(id=236)
        # df_admin["load_type"] = 207
        df = df_admin.copy()

        #Required columns
        req_columns   = ['CODIGO IBS','NOMBRE','INICIO CAMPAÑA','FIN CAMPAÑA','CICLO','MORA','VENCIMIENTO',
                            'DECOS','DESCONEXION','Total PastDue','DATO9','DATO10']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )


        #Check datetime columns
        datetime_columns = ["DESCONEXION","INICIO CAMPAÑA","FIN CAMPAÑA"]

        if any(not np.issubdtype(df[col].dtype, np.datetime64) for col in datetime_columns):
            raise Exception( "Las columnas {} deben ser de tipo fecha".format( ",".join(list(datetime_columns)) ) )


        numerical_columns = ["MORA","CICLO","MES CAMPAÑA","Total PastDue"]
        #Numerical columns
        for c in numerical_columns:
            df[c].fillna(0 , inplace=True)
            df[c]= df[c].astype(float)

        #Not numerical and datetime columns
        for c in df.columns:
            if c not in numerical_columns and c not in datetime_columns:
                df[c].fillna("" , inplace=True)

        df = df.replace({np.nan: None})

        # Clients
        clients = df[["NOMBRE", "DATO10", "DATO3", "DATO4", "DATO9"]].rename(
                    columns={
                        "NOMBRE":"completed_name",
                        "DATO10":"identification",
                        "DATO3":"data3",
                        "DATO4":"data4",
                        "DATO9":"data9"
                    })

        clients['data4'] = clients['data4'].replace({pd.NaT: 0, np.nan: 0, '': 0})
        clients['data4'] = clients['data4'].astype(int)
        client_list           = Clients.objects.all()
        df_clients            = pd.DataFrame(list(client_list.values("identification"))) if len(list(client_list.values())) > 0 \
                                    else pd.DataFrame(columns=["identification","clients_model"])

        df_clients['identification']        = df_clients['identification'].astype(str)
        df_clients = df_clients.sort_values(by="identification")
        df_clients["clients_model"] = client_list.order_by("identification")

        clients = clients.merge( df_clients, on= "identification",how="left" )
        clients["updated_at"] = timezone.now()
        clients["state"] = True
        cliens_insert = clients[clients["clients_model"].isnull() ].drop("clients_model",axis=1)
        cliens_insert["created_at"] = timezone.now()
        cliens_insert = cliens_insert.drop_duplicates(subset="identification")

        self.bulk_create(
            cliens_insert,
            Clients,
            cliens_insert.columns
        )

        clients = pd.DataFrame( columns = ["client_id","identification","clients_model"] )
        clients["clients_model"] = client_list
        clients[["client_id","identification"]] = clients["clients_model"].apply( lambda c:  pd.Series({"client_id" : c.id ,  "identification":c.identification }) )


        #Inactivate  unexistent dues
        Dues.objects.exclude(code__in = df["CODIGO IBS"].to_list() ).update(
            deleted_at = timezone.now()
        )

        # Activate existent dues
        Dues.objects.filter(code__in = df["CODIGO IBS"].to_list() ).update(
            deleted_at = None
        )


        # merge with dues models
        dues_list             = Dues.objects.all()
        df_dues               = pd.DataFrame(columns=["code","dues_model"])
        df_dues["dues_model"] = dues_list
        df_dues["code"] = df_dues["dues_model"].apply( lambda d: str(d.code) )
        df = df.merge(df_dues  ,how="left", left_on="CODIGO IBS", right_on="code" ).drop("code",axis=1)
        df = df.merge(clients , left_on = "DATO10", right_on = "identification")
        df["state"] = "activa"
        df["created_at"] = timezone.now()
        df["updated_at"] = timezone.now()
        df['FECHA MAXIMA CONVENIO'] = pd.to_datetime(df['FECHA MAXIMA CONVENIO'])
        df['FECHA MAXIMA CONVENIO'] = df['FECHA MAXIMA CONVENIO'].replace({pd.NaT: None, np.nan: None, '': None})

        dues_columns = {
            'CODIGO IBS':'code',
            'DATO2':'commercial_model_description',
            'SCORE':'risk',
            'MORA':'current_order_value',
            'VENCIMIENTO':'expiration_date',
            'MOP':'payment_method',
            'CICLO':'cycle',
            'CICLO / BASE':'base_cycle',
            'BASE':'base',
            'PRIORIDAD':'priority',
            'CAMPAÑA':'campaign',
            'Total PastDue':'mora_days',
            'DEPOT':'depot',
            'TEC':'tec',
            'DECOS':'decos',
            'DESCONEXION':'order_invoicing_cycle',
            'MES CAMPAÑA':'month_campaign',
            'FECHA MAXIMA CONVENIO':'pay_date',
            'INICIO CAMPAÑA':'start_date',
            'FIN CAMPAÑA':'end_date',
            'DATO1':'business_situation',
            'TECNOLOGIA':'structure',
            'DATO1':'business_situation',
            'DATO2':'commercial_model_description',
            'DATO5':'data5',
            'DATO6':'data6',
            'DATO7':'data7',
            'DATO8':'data8',
            "state":"state",
            "load_type":"load_type",
            "client_id":"client_id",
            "created_at":"created_at",
            "updated_at":"updated_at",
            "dues_model":"dues_model",
        }

        df_new_dues = df[df["dues_model"].isnull()] \
                        .rename(columns = dues_columns)[list(dues_columns.values())] \
                        .drop("dues_model",axis=1)

        df_exist_dues = df[df["dues_model"].notnull()] \
                        .rename(columns = dues_columns)[list(dues_columns.values())] \
                        .drop("created_at",axis=1)


        self.bulk_create(df_new_dues,Dues,df_new_dues.columns)

        df_exist_dues.apply(lambda r : [setattr(r.dues_model, k, v) for k,v in r.items()] , axis=1)
        self.bulk_update(
            df_exist_dues,
            Dues,
            list(df_exist_dues.drop("dues_model",axis=1).columns),
            "dues_model"
            )


        # DEMOGRAPHICS
        # Address
        address = pd.DataFrame(columns=["departament"])
        address["departament"] = df["DEPARTAMENTO"].astype("str")
        address["address"] = df["DEPARTAMENTO"]
        address["client_id"] = df["client_id"]
        address["created_at"] = timezone.now()
        address["updated_at"] = timezone.now()
        address = address[(address['departament'] != '') & (address['departament'].notna())]
        address.drop_duplicates(subset=["client_id","departament"] , inplace=True )
        address_db = pd.DataFrame(Addresses.objects.values("client_id","departament"))
        address_db = pd.DataFrame(columns=["client_id","departament"]) if address_db.empty else address_db

        #Non-existent address
        address =  address.merge(address_db , on=["client_id","departament"],how="outer", indicator=True )
        address = address[address["_merge"] =="left_only"].drop(columns=["_merge"])
        self.bulk_create(address,Addresses,address.columns)


        # Phones
        phones = pd.DataFrame({'client_id' : [] , 'phone' : []})
        for col,data in df.iloc[:, 9:17].items():
            temp = df[["client_id",col]]
            temp = temp.loc[:, ~temp.columns.duplicated()]
            temp.columns = ["client_id","phone"]
            phones = pd.concat([phones, temp], ignore_index=True)

        phones            = phones[phones["phone"].notnull()]
        phones            = phones[phones["phone"] != '']
        phones['phone']   = phones['phone'].astype(str).str.strip().str[:10]
        phones["telephone_type_id"] = 57

        phones.drop_duplicates(subset=["client_id","phone"] , inplace=True )
        phones = phones[phones["phone"].str.contains("\d{4,}")]

        phones_db = pd.DataFrame(Phones.objects.values("client_id","phone"))
        phones_db = pd.DataFrame(columns=["client_id","phone"]) if phones_db.empty else phones_db

        #Non-existent phones
        phones =  phones.merge(phones_db , on=["client_id","phone"],how="outer", indicator=True )
        phones = phones[phones["_merge"] =="left_only"].drop(columns=["_merge"])
        phones["created_at"] = timezone.now()
        phones["updated_at"] = timezone.now()
        self.bulk_create(phones,Phones,phones.columns)



    def check_columns(self ,  df:pd.DataFrame) ->bool:
        """Check required columns

        Args:
            df (pd.DataFrame): dataframe wtich columns will to  check

        Raises:
            Exception: exception if some dataframe columns doesn't exist in required columns

        Returns:
            bool: true if columns match
        """


        required_columns = ['CODIGO IBS','NOMBRE','INICIO CAMPAÑA','FIN CAMPAÑA','CICLO','MORA','VENCIMIENTO',
                            'DECOS','DESCONEXION','Total PastDue','DATO9','DATO10']


        diff_req = set(required_columns) - set(df.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        return True

    def get_jud_file(self) -> str:
        """Read and save in storage prejuridical file

        Returns:
            str: file name
        """
        fs = FileSystemStorage()
        file_name = "{}/{}_{}".format( self.input_folder, self.upload.id , self.request.FILES["legal_file"].name )
        filename = fs.save(file_name , self.request.FILES["legal_file"])
        self.upload.prelegal_file  = filename
        self.upload.administrative_file  = self.upload.file
        return filename


