
from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_natura.models import Dues,Clients, GeneralParameters,Addresses,Phones,Emails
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
            # Save juditial file
            self.jud_file = self.get_jud_file()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()
            raise Exception( str(e))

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

        # Read files
        type_columns = {"CODIGO_PEDIDO":str,"CEDULA":str,"CELULAR":str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_jud = pd.read_excel(self.jud_file , dtype = type_columns)
        self.check_columns(df_admin)
        errors = pd.DataFrame(columns=["CODIGO_PEDIDO","Error"])



        #Check duplicates clients
        duplicates = df_admin.merge(df_jud , on = ["CEDULA","CODIGO_PEDIDO"])

        if(len(duplicates) > 0):
            duplicates = duplicates[["CODIGO_PEDIDO"]]
            duplicates["Error"] = "Cuenta repetida en asignación juridica y administrativa"
            errors = pd.concat([duplicates,errors])
            df_admin = df_admin[~df_admin["CODIGO_PEDIDO"].isin(errors["CODIGO_PEDIDO"].to_list()) ]
            df_jud = df_jud[~df_jud["CODIGO_PEDIDO"].isin(errors["CODIGO_PEDIDO"].to_list()) ]

        df_jud["load_type"] = GeneralParameters.objects.get(id=237)
        df_admin["load_type"] = GeneralParameters.objects.get(id=236)
        df = pd.concat([df_admin , df_jud])

        #Required columns
        req_columns   = ['PRIMER_PEDIDO','FECHA_PRIMER_PEDIDO','CODIGO_PEDIDO','FACTURA','PERFIL_CONSULTOR_CARTERA','CODIGO','NOMBRE_PERSONA',
                         'CEDULA','PUNTAJE_CREDITO','VALOR_ORIGINAL','INTERESES','CUOTA_ADMINISTRATIVA','ABONO_PAGO','VALOR_ACTUALIZADO_DEL_PEDIDO',
                         'VALOR_ACTUALIZADO_TOTAL','SITUACION_COMERCIAL','FECHA_AUT_FACTURACION','FECHA_ENTREGA','FECHA_VENCIMIENTO','DIA_MORA',
                         'RANGO_MORA','FECHA_PAGO','ENTIDAD_DE_PAGO','CICLO','CICLO_IND_','CICLO_DE_FACTURACION_DEL_PEDIDO_','PLAN_PAGO','VIA_PRINCIPAL',
                         'COMPLEMENTO','BARRIO','MUNICIPIO','DEPARTAMIENTO','TELEFONO_RESIDENCIAL','CELULAR','DESCRIPCION_MODELO_COMERCIAL',
                         'ESTRUCTURA_PADRE','ESTRUCTURA','USUARIO_DE_CREACION','USUARIO_DE_FINALIZACION','NUMERO_DIAS','CAPTACION_RESTRITA',
                         'CORREO_ELECTRONICO','REFERENCIAS_PERSONALES_1','REFERENCIA_TELEFONO_1','REFERENCIAS_PERSONALES_2','REFERENCIA_TELEFONO_2',
                         'CD_RESPONSAVEL_CN','CD_GRUPO_CN','COD_SEC','RIESGO']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )


        #Check datetime columns
        datetime_columns = ["FECHA_AUT_FACTURACION","FECHA_ENTREGA","FECHA_VENCIMIENTO","FECHA_PRIMER_PEDIDO","FECHA_PAGO","CICLO","CICLO_IND_"
                            ,"CICLO_DE_FACTURACION_DEL_PEDIDO_"]

        if any(not np.issubdtype(df[col].dtype, np.datetime64) for col in datetime_columns):
            raise Exception( "Las columnas {} deben ser de tipo fecha".format( ",".join(list(datetime_columns)) ) )


        numerical_columns = ["CUOTA_ADMINISTRATIVA","VALOR_ACTUALIZADO_DEL_PEDIDO","INTERESES","VALOR_ORIGINAL","ABONO_PAGO","VALOR_ACTUALIZADO_TOTAL","NUMERO_DIAS"]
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
        clients = df[["NOMBRE_PERSONA" ,"CEDULA"]].rename( columns=
                        {"NOMBRE_PERSONA":"completed_name","CEDULA":"identification"})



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
        Dues.objects.exclude(order_code__in = df["CODIGO_PEDIDO"].to_list() ).update(
            deleted_at = timezone.now()
        )

        # Activate existent dues
        Dues.objects.filter(order_code__in = df["CODIGO_PEDIDO"].to_list() ).update(
            deleted_at = None
        )


        # merge with dues models
        dues_list             = Dues.objects.all()
        df_dues               = pd.DataFrame(columns=["order_code","dues_model"])
        df_dues["dues_model"] = dues_list
        df_dues["order_code"] = df_dues["dues_model"].apply( lambda d: str(d.order_code) )
        df = df.merge(df_dues  ,how="left", left_on="CODIGO_PEDIDO", right_on="order_code" ).drop("order_code",axis=1)
        df = df.merge(clients , left_on = "CEDULA", right_on = "identification")
        df["state"] = "activa"
        df["created_at"] = timezone.now()
        df["updated_at"] = timezone.now()
        df["start_date"] = timezone.now()
        current_date = date.today()
        last_day = calendar.monthrange(current_date.year, current_date.month)[1]
        df["end_date"] = date(current_date.year, current_date.month, last_day)

        dues_columns = {
            'CUOTA_ADMINISTRATIVA':'administrative_quota',
            'FACTURA':'bill',
            'SITUACION_COMERCIAL':'business_situation',
            'CODIGO':'code',
            'PERFIL_CONSULTOR_CARTERA':'consultant_portfolio_profile',
            'PUNTAJE_CREDITO':'credit_score',
            'VALOR_ACTUALIZADO_DEL_PEDIDO':'current_order_value',
            'CICLO':'cycle',
            'CICLO_IND_':'cycle_ind',
            'FECHA_AUT_FACTURACION':'date_aut_billing',
            'RANGO_MORA':'default_range',
            'FECHA_ENTREGA':'delivery_date',
            'FECHA_VENCIMIENTO':'expiration_date',
            'PRIMER_PEDIDO':'first_order',
            'FECHA_PRIMER_PEDIDO':'first_order_date',
            'INTERESES':'interests',
            'DIA_MORA':'mora_days',
            'CODIGO_PEDIDO':'order_code',
            'CICLO_DE_FACTURACION_DEL_PEDIDO_':'order_invoicing_cycle',
            'VALOR_ORIGINAL':'original_value',
            'FECHA_PAGO':'pay_date',
            'ABONO_PAGO':'payment',
            'ENTIDAD_DE_PAGO':'payment_entity',
            'PLAN_PAGO':'payment_plan',
            'VALOR_ACTUALIZADO_TOTAL':'total_updated_value',
            "NUMERO_DIAS":"number_days",
            'CAPTACION_RESTRITA':'catchment_restrita',
            'CD_GRUPO_CN':'cd_group_cn',
            'CD_RESPONSAVEL_CN':'cd_responsavel_cn',
            'COD_SEC':'cod_sec',
            'DESCRIPCION_MODELO_COMERCIAL':'commercial_model_description',
            'USUARIO_DE_FINALIZACION':'end_user',
            'ESTRUCTURA_PADRE':'parent_structure',
            'RIESGO':'risk',
            'ESTRUCTURA':'structure',
            'USUARIO_DE_CREACION':'user_creation',
            "state":"state",
            "client_id":"client_id",
            "created_at":"created_at",
            "updated_at":"updated_at",
            "load_type":"load_type",
            "dues_model":"dues_model",
            "start_date":"start_date",
            "end_date":"end_date"
        }

        df_new_dues = df[df["dues_model"].isnull()] \
                        .rename(columns = dues_columns)[list(dues_columns.values())] \
                        .drop("dues_model",axis=1)

        df_exist_dues = df[df["dues_model"].notnull()] \
                        .rename(columns = dues_columns)[list(dues_columns.values())] \
                        .drop("updated_at",axis=1)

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
        address = pd.DataFrame(columns=["address","neighborhood","city"])
        address["address"] = df["VIA_PRINCIPAL"].astype("str") + " " + df["COMPLEMENTO"].astype("str")
        address["city"] = df["MUNICIPIO"].astype("str") + " - " + df["DEPARTAMIENTO"].astype("str")
        address["neighborhood"] = df["BARRIO"].astype("str")
        address["client_id"] = df["client_id"]
        address["created_at"] = timezone.now()
        address["updated_at"] = timezone.now()
        address.drop_duplicates(subset=["client_id","address"] , inplace=True )
        address_db = pd.DataFrame(Addresses.objects.values("client_id","address"))
        address_db = pd.DataFrame(columns=["client_id","address"]) if address_db.empty else address_db

        #Non-existent address
        address =  address.merge(address_db , on=["client_id","address"],how="outer", indicator=True )
        address = address[address["_merge"] =="left_only"].drop(columns=["_merge"])
        self.bulk_create(address,Addresses,address.columns)


        # Phones
        phones_res = pd.DataFrame(columns=["phone"])
        phones_res["phone"] = df["TELEFONO_RESIDENCIAL"].astype("str")
        phones_res["client_id"] = df["client_id"]

        phones_mob = pd.DataFrame(columns=["phone"])
        phones_mob["phone"] = df["CELULAR"].astype("str")
        phones_mob["client_id"] = df["client_id"]

        phones = pd.concat([phones_res,phones_mob])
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

        #Emails
        emails = pd.DataFrame(columns=["email"])
        emails["email"] = df["CORREO_ELECTRONICO"].astype("str")
        emails["client_id"] = df["client_id"]
        emails.drop_duplicates(subset=["client_id","email"] , inplace=True )
        emails_db = pd.DataFrame(Emails.objects.values("client_id","email"))
        emails_db = pd.DataFrame(columns=["client_id","email"]) if emails_db.empty else emails_db

        #Non-existent emails
        emails =  emails.merge(emails_db , on=["client_id","email"],how="outer", indicator=True )
        emails = emails[emails["_merge"] =="left_only"].drop(columns=["_merge"])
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


        required_columns = ['PRIMER_PEDIDO','FECHA_PRIMER_PEDIDO','CODIGO_PEDIDO','FACTURA','PERFIL_CONSULTOR_CARTERA','CODIGO','NOMBRE_PERSONA','CEDULA','PUNTAJE_CREDITO','VALOR_ORIGINAL','INTERESES',
                         'CUOTA_ADMINISTRATIVA','ABONO_PAGO','VALOR_ACTUALIZADO_DEL_PEDIDO','VALOR_ACTUALIZADO_TOTAL','SITUACION_COMERCIAL','FECHA_AUT_FACTURACION','FECHA_ENTREGA','FECHA_VENCIMIENTO','DIA_MORA',
                         'RANGO_MORA','FECHA_PAGO','ENTIDAD_DE_PAGO','CICLO','CICLO_IND_','CICLO_DE_FACTURACION_DEL_PEDIDO_','PLAN_PAGO','VIA_PRINCIPAL','COMPLEMENTO','BARRIO','MUNICIPIO','DEPARTAMIENTO','TELEFONO_RESIDENCIAL',
                         'CELULAR','DESCRIPCION_MODELO_COMERCIAL','ESTRUCTURA_PADRE','ESTRUCTURA','USUARIO_DE_CREACION','USUARIO_DE_FINALIZACION','NUMERO_DIAS','CAPTACION_RESTRITA','CORREO_ELECTRONICO','REFERENCIAS_PERSONALES_1',
                         'REFERENCIA_TELEFONO_1','REFERENCIAS_PERSONALES_2','REFERENCIA_TELEFONO_2','CD_RESPONSAVEL_CN','CD_GRUPO_CN','COD_SEC','RIESGO']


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


