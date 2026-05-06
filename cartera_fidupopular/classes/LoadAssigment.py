
from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_fidupopular.models import Dues,Clients, GeneralParameters,Addresses,Phones,Emails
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
        type_columns = {"ITEM":str,"IDENTIFICACION":str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        self.check_columns(df_admin)
        errors = pd.DataFrame(columns=["ITEM","Error"])

        df_admin["load_type"] = GeneralParameters.objects.get(id=236)
        # df_admin["load_type"] = 207
        df = df_admin.copy()

        #Required columns
        req_columns   = ['ITEM','IDENTIFICACION','TIPO DE FIDUCIA','NOMBRE DEL TERCERO','Estado del negocio','saldo total calculado',
                        'DIAS DE MORA MAXIMA','Estado de la cartera','FACTURAS VIGENTES','ESTA EN LA BASE DE CASTIGO DE CARTERA',
                        'ID', 'NOMBRE', 'DIRECCION', 'TELEFONO', 'CORREO']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        # Tomar los registros que no tengan la identificacion o ITEM vacia
        df_errors = df[df[['IDENTIFICACION', 'ITEM', 'TIPO DE FIDUCIA', 'NOMBRE DEL TERCERO', 'NOMBRE DEL NEGOCIO',
                            'Estado del negocio', 'saldo total calculado', 'DIAS DE MORA MAXIMA', 'Estado de la cartera',
                            'FACTURAS VIGENTES', 'ESTA EN LA BASE DE CASTIGO DE CARTERA']].isna().any(axis=1)]
        df = df.dropna(subset=['IDENTIFICACION', 'ITEM', 'TIPO DE FIDUCIA', 'NOMBRE DEL TERCERO', 'NOMBRE DEL NEGOCIO',
                            'Estado del negocio', 'saldo total calculado', 'DIAS DE MORA MAXIMA', 'Estado de la cartera',
                            'FACTURAS VIGENTES', 'ESTA EN LA BASE DE CASTIGO DE CARTERA'])

        df_errors = df_errors[['IDENTIFICACION', 'ITEM']]
        df_errors['error'] = 'Validar campos Obligatorios, si va vacio en IDENTIFICACION,ITEM,TIPO DE FIDUCIA,NOMBRE DEL TERCERO,NOMBRE DEL NEGOCIO, Estado del negocio,saldo total calculado,DIAS DE MORA MAXIMA,Estado de la cartera, FACTURAS VIGENTES,ESTA EN LA BASE DE CASTIGO DE CARTERA'
        self.save_error_log(df_errors)


        numerical_columns = ["saldo total calculado","DIAS DE MORA MAXIMA"]
        #Numerical columns
        for c in numerical_columns:
            df[c].fillna(0 , inplace=True)
            df[c]= df[c].astype(float)

        #Not numerical and datetime columns
        for c in df.columns:
            # if c not in numerical_columns and c not in datetime_columns:
            if c not in numerical_columns:
                df[c].fillna("" , inplace=True)

        df = df.replace({np.nan: None})
        df['IDENTIFICACION'] = df['IDENTIFICACION'].apply(lambda x: x.split('\n')[0])
        df['IDENTIFICACION'] = df['IDENTIFICACION'].str.strip()

        # Clients
        clients = df[["NOMBRE DEL TERCERO", "IDENTIFICACION", "ID", "NOMBRE"]].rename(
                    columns={
                        "NOMBRE DEL TERCERO":"completed_name",
                        "IDENTIFICACION":"identification",
                        "ID":"debt_manager_id",
                        "NOMBRE":"debt_manager_name",
                    })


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
        cliens_insert['completed_name'] = cliens_insert['completed_name'].apply(lambda x: x.split('//')[0])
        cliens_insert['completed_name'] = cliens_insert['completed_name'].str.strip()

        cliens_insert['debt_manager_id'] = cliens_insert['debt_manager_id'].astype(str).str.replace('\n', '|').str.strip()
        cliens_insert['debt_manager_name'] = cliens_insert['debt_manager_name'].astype(str).str.replace('\n', '|').str.strip()

        self.bulk_create(
            cliens_insert,
            Clients,
            cliens_insert.columns
        )

        client_list           = Clients.objects.all()
        clients = pd.DataFrame( columns = ["client_id","identification","clients_model"] )
        clients["clients_model"] = client_list
        clients[["client_id","identification"]] = clients["clients_model"].apply( lambda c:  pd.Series({"client_id" : c.id ,  "identification":c.identification }) )

        
        #Inactivate  unexistent dues
        Dues.objects.exclude(code__in = df["ITEM"].to_list() ).update(
            deleted_at = timezone.now()
        )

        # Activate existent dues
        Dues.objects.filter(code__in = df["ITEM"].to_list() ).update(
            deleted_at = None
        )


        # merge with dues models
        dues_list             = Dues.objects.all()
        df_dues               = pd.DataFrame(columns=["code","dues_model"])
        df_dues["dues_model"] = dues_list
        df_dues["code"] = df_dues["dues_model"].apply( lambda d: str(d.code) )
        df = df.merge(df_dues  ,how="left", left_on="ITEM", right_on="code" ).drop("code",axis=1)
        df = df.merge(clients , left_on = "IDENTIFICACION", right_on = "identification")
        df["state"] = "activa"
        df["created_at"] = timezone.now()
        df["updated_at"] = timezone.now()
        df['FECHA DE ENTREGA'] = pd.to_datetime(df['FECHA DE ENTREGA'])
        df['FECHA DE ENTREGA'] = df['FECHA DE ENTREGA'].replace({pd.NaT: None, np.nan: None, '': None})

        dues_columns = {
            'ITEM':'code',
            'TIPO DE FIDUCIA':'commercial_model_description',
            'FIDEICOMISO':'trustfund_code',
            'NOMBRE DEL NEGOCIO':'campaign',
            'COORDINACION':'coordinator',
            'FECHA DE ENTREGA':'start_date',
            'Estado del negocio':'state_bussines',
            'DIAS DE MORA MAXIMA':'mora_days',
            'saldo total calculado':'current_order_value',
            'Valor_Comisiones Causadas':'data5',
            'Valor_contingentes':'data6',
            'Valor_Dictamen':'data7',
            'Valor total':'data8',
            'Valor entregado a Juridica':'data9',
            'Rango monto':'range_amounts',
            'Estado de la cartera':'business_situation',
            'FACTURAS VIGENTES':'current_invoices',
            'ESTA EN LA BASE DE CASTIGO DE CARTERA':'risk',
            'CASTIGADO':'punishment',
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
        address = pd.DataFrame(columns=["address"])
        address["DIRECCION"] = df["DIRECCION"]
        address["client_id"] = df["client_id"]
        address["created_at"] = timezone.now()
        address["updated_at"] = timezone.now()
        address = address[(address['DIRECCION'] != '') & (address['DIRECCION'].notna())]
        address = address.assign(address=address['DIRECCION'].str.split('//')).explode('address').reset_index(drop=True)
        address.drop_duplicates(subset=["client_id","address"] , inplace=True )
        address_db = pd.DataFrame(Addresses.objects.values("client_id","address"))
        address_db = pd.DataFrame(columns=["client_id","address"]) if address_db.empty else address_db
        address['address'] = address['address'].str.strip()

        #Non-existent address
        address =  address.merge(address_db , on=["client_id","address"],how="outer", indicator=True )
        address = address[address["_merge"] =="left_only"].drop(columns=["_merge", "DIRECCION"])

        self.bulk_create(address,Addresses,address.columns)


        # Phones
        phones = df[['client_id','TELEFONO']].copy()
        phones = phones.assign(phone=phones['TELEFONO'].str.split('//')).explode('phone').reset_index(drop=True)
        phones = phones[phones["phone"] != '']
        phones['phone'] = phones['phone'].astype(str).str.strip().str[:10]

        phones.drop_duplicates(subset=["client_id","phone"] , inplace=True )
        phones = phones[phones["phone"].str.contains("\d{4,}")]

        phones_db = pd.DataFrame(Phones.objects.values("client_id","phone"))
        phones_db = pd.DataFrame(columns=["client_id","phone"]) if phones_db.empty else phones_db

        #Non-existent phones
        phones =  phones.merge(phones_db , on=["client_id","phone"],how="outer", indicator=True )
        phones = phones[phones["_merge"] =="left_only"].drop(columns=["_merge", "TELEFONO"])
        phones = phones[phones["phone"].notnull()]
        phones["telephone_type_id"] = 57
        phones["created_at"] = timezone.now()
        phones["updated_at"] = timezone.now()
        self.bulk_create(phones,Phones,phones.columns)


        #Emails
        emails = df[['client_id','CORREO']].copy()
        emails = emails.assign(email=emails['CORREO'].str.split('//')).explode('email').reset_index(drop=True)
        emails['email'] = emails['email'].str.strip()
        emails.drop_duplicates(subset=["client_id","email"] , inplace=True )
        emails_db = pd.DataFrame(Emails.objects.values("client_id","email"))
        emails_db = pd.DataFrame(columns=["client_id","email"]) if emails_db.empty else emails_db

        #Non-existent emails
        emails =  emails.merge(emails_db , on=["client_id","email"],how="outer", indicator=True )
        emails = emails[emails["_merge"] =="left_only"].drop(columns=["_merge", "CORREO"])
        emails["created_at"] = timezone.now()
        emails["updated_at"] = timezone.now()
        self.bulk_create(emails,Emails,emails.columns)



    def check_columns(self ,  df:pd.DataFrame) ->bool:
        """Check required columns

        Args:
            df (pd.DataFrame): dataframe wtich columns will to  check

        Raises:
            Exception: exception if some dataframe columns doesn't exist in required columns

        Returns:
            bool: true if columns match
        """


        required_columns = ['ITEM','IDENTIFICACION','TIPO DE FIDUCIA','NOMBRE DEL TERCERO','Estado del negocio','saldo total calculado',
                        'DIAS DE MORA MAXIMA','Estado de la cartera','FACTURAS VIGENTES','ESTA EN LA BASE DE CASTIGO DE CARTERA',
                        'ID', 'NOMBRE', 'DIRECCION', 'TELEFONO', 'CORREO']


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


