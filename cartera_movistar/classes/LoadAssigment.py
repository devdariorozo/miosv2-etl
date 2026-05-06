from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistar.models import Clients,Dues,AccountStatements,Phones,TempMasterDeuda,Discounts
import numpy as np
import pandas as pd
import sys
import os
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadAssigment(Load):

  def __init__(self, *args):
    super().__init__(*args)
    self.errors = pd.DataFrame(columns = ["identificacion","error"])

  def load(self):
    try:
      self.process()
      self.upload.state = "finalizado"
      self.upload.updated_at = timezone.now()
      self.upload.save()
    except Exception as e:
      exc_type, exc_obj, exc_tb = sys.exc_info()
      fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
      self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e))[0:240]
      print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e)))
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()

  def process(self):

    #Check required params
    if "fecha_vigencia" not in self.request.POST or "definitive" not in self.request.POST:
      raise Exception( "Missing {} or {}".format("fecha_vigencia","definitive") )


    #Check required file columns
    req_columns = ['CLIENTE','CUENTA','COD_LUNA','AGENCIA_LUNA','TRAMO_GESTION','MIN_VTO',
                   'TELEF_REFERENCIA_1','TELEF_REFERENCIA_2','TELEF_REFERENCIA_3','CAMPANIA',
                   'DNI','ESTADO_PC','TIPO_LINEA','COD_SISTEMA','TIPO_ALTA']
    definitive = self.request.POST.get("definitive")

    #df = pd.read_csv( self.upload.file , sep="|" , dtype=str )

    try:
        df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='utf-8' , on_bad_lines="skip")
    except UnicodeDecodeError:
        try:
            df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='latin1' , on_bad_lines="skip")
        except UnicodeDecodeError:
            df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='ISO-8859-1' , on_bad_lines="skip")

    if 'TIPO_ALTA' not in df.columns :
      df['TIPO_ALTA'] = None
    if 'TELEFONO' not in df.columns :
      df['TELEFONO'] = None


    diff_req              = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

    self.upload.definitive = definitive
    if definitive == "1":
      # If is completed disable all dues
      Dues.objects.exclude(account_code__in = df["CUENTA"].to_list()).update(deleted_at = timezone.now())

    self.upload.fecha_vigencia = self.request.POST.get("fecha_vigencia")

    self.insert_clients(df)
    self.insert_phones(df)
    self.insert_dues(df)
    self.insert_discounts(df)

    self.save_error_log(self.errors)


  def get_clients_df(self , df):
    """Return dataframe of clients of db

    Args:
        clients_list dataframe with loaded file
    """
    clients_query = Clients.objects.filter(identification__in = df["DNI"].to_list()).order_by('identification')
    df_clients = pd.DataFrame(clients_query.values("id","identification","cod_luna"))
    df_clients =  pd.DataFrame(columns = ["id","identification","model","cod_luna"]) if df_clients.empty else df_clients
    df_clients = df_clients.sort_values(by="identification").rename(columns = {"id":"client_id","cod_luna":"codigo_luna"})
    df_clients["model"] = clients_query
    return df_clients

  def get_dues_df(self , df):
    """Return dataframe of clients of db

    Args:
        clients_list (_type_): _description_
    """
    #Load dies if exists
    dues_qry = Dues.objects.filter(account_code__in = df["CUENTA"].to_list()).order_by("account_code")
    df_dues = pd.DataFrame(dues_qry.values("account_code"))
    df_dues = pd.DataFrame(columns = ["account_code","model"]) if df_dues.empty else df_dues
    df_dues["model"]  = dues_qry
    df_dues["account_code"]  = df_dues["account_code"].astype(str)
    return df_dues

  def insert_clients(self,df):
    """Insert clients if not exists

    Args:
        df (_type_): _description_
    """
    clients = self.get_clients_df(df)
    df_clients = df.merge(clients, left_on="DNI", right_on="identification" , how="left")
    df_clients.loc[ df_clients["identification"].isnull() ,"identification"]
    df_clients["identification"] = df_clients["DNI"]

    #cod_luna than not match
    cod_luna_df                 = pd.DataFrame(list(
                                     Clients.objects.filter(cod_luna__in   = df_clients["COD_LUNA"].to_list()).values("identification","cod_luna") ))
    cod_luna_df                 = pd.DataFrame(columns = ["identification","cod_luna"]) if cod_luna_df.empty else cod_luna_df
    cod_luna_df.rename(columns  = {"identification":"identification_cl","cod_luna":"cod_luna_cl"} , inplace=True)
    cod_luna_df["cod_luna_cl"]  = cod_luna_df["cod_luna_cl"].astype(str)
    df_clients                  = df_clients.merge(cod_luna_df, left_on = "COD_LUNA" , right_on = "cod_luna_cl" , how="left", indicator=True)
    filter_cl_not_match         = (df_clients["identification_cl"] != df_clients["DNI"]) & (df_clients["_merge"] == "both")
    cl_error                    = df_clients[filter_cl_not_match][["DNI"]].rename(columns = {"DNI":"identificacion"})
    cl_error["error"]           = "Codigo luna asignado a otro cliente"
    self.errors                 = pd.concat([self.errors, cl_error])
    df_clients                  = df_clients[~filter_cl_not_match].drop(columns = ["identification_cl","cod_luna_cl","_merge"])

    df_clients = df_clients.drop_duplicates( subset=["COD_LUNA","DNI"] , keep="last" )

    df_clients = df_clients[["identification","COD_LUNA","CLIENTE","AGENCIA_LUNA","model"]].rename(columns={
      "COD_LUNA":"cod_luna",
      "CLIENTE":"cod_client",
      "AGENCIA_LUNA":"agency_luna"
    })

    df_clients = df_clients[df_clients["model"].isnull()]
    df_clients["created_at"] = timezone.now()
    df_clients["updated_at"] = timezone.now()

    #COMPLETE WITH MASTER INFORMATION
    master_deuda_qry = TempMasterDeuda.objects \
                .filter(nro_identificacion__in=df_clients["identification"].to_list()) \
                .values("nombre","apellido_paterno","apellido_materno","nro_identificacion")

    master_deuda = pd.DataFrame(master_deuda_qry) if len(master_deuda_qry) > 0  \
                      else pd.DataFrame(columns = ["nombre","apellido_paterno","apellido_materno","nro_identificacion"])

    master_deuda = master_deuda.rename(columns ={
      "nombre": "name",
      "apellido_paterno": "surname",
      "apellido_materno": "second_surname",
      "nro_identificacion": "identification",
    })

    df_clients = df_clients.merge(master_deuda , how="left" , on="identification")
    df_clients.fillna('', inplace=True)
    df_clients['completed_name'] = df_clients['name'] + ' ' + df_clients['surname']+ ' ' + df_clients['second_surname']

    df_clients.drop_duplicates(subset =["identification"] ,keep="last", inplace=True)
    self.bulk_create(df_clients.drop(columns=["model"]) ,
                    Clients,
                    df_clients.drop(columns=["model"]).columns)

    #Update type_cartera and upload_date

    Clients.objects.filter(identification__in =df["DNI"].to_list()).update(
      type_cartera = self.request.FILES["file"],
      upload_date = timezone.now()
    )

  def insert_dues(self,df):
    """Insert clients if not exists

    Args:
        df (_type_): _description_
    """

    df_dues = self.get_dues_df(df)
    df_clients = self.get_clients_df(df).drop(columns=["model"])
    account_statemens = pd.DataFrame(list(AccountStatements.objects.values("cod_state","name"))) \
            .rename(columns={"cod_state":"account_statements_id"})

    account_statemens["account_statements_id"] = account_statemens["account_statements_id"].astype(str)


    #Create unexistent dues
    df_dues = df.merge(df_dues, left_on="CUENTA", right_on="account_code" , how="left")
    df_dues = df_dues.merge(account_statemens , left_on="ESTADO_PC",right_on="name" , how="left" ).drop(columns = "name")
    df_dues["account_code"] = df_dues["CUENTA"]

    #merge with dues
    df_dues = df_dues.merge(df_clients, left_on = "DNI", right_on = "identification" ).drop(columns = "identification")


    phone_due_qry = Phones.objects \
          .filter( phone__in = df["TELEFONO"].dropna().unique() ) \
          .order_by("id")
    phone_due = pd.DataFrame(phone_due_qry.values("id","client_id","phone")) if len(phone_due_qry) > 0 else pd.DataFrame(columns = ["id","client_id","phone"])
    phone_due.rename(columns={"id":"phone_id"} ,inplace=True)

    df_dues = df_dues.merge(phone_due , left_on=["client_id","TELEFONO"] , right_on = ["client_id","phone"] , how="left")
    #COMPLETE WITH MASTER INFORMATION <--

    #Insert
    df_dues = df_dues[["account_code","account_statements_id","TRAMO_GESTION","COD_SISTEMA",
                       "TIPO_LINEA","MIN_VTO","TIPO_ALTA","CAMPANIA","model","client_id","phone_id"]].rename(columns={
                          "TRAMO_GESTION":"management_section",
                          "MIN_VTO":"account_date",
                          "COD_SISTEMA":"cod_system_id",
                          "TIPO_LINEA":"type_line",
                          "TIPO_ALTA":"discharge_type",
                          "CAMPANIA":"campaign"
                        })

    df_dues.drop_duplicates(subset=["account_code"] , keep="last" , inplace=True)
    df_dues["effective_date"] = self.request.POST.get("fecha_vigencia")
    df_dues["created_at"] = timezone.now()
    df_dues["updated_at"] = timezone.now()

    df_dues_upd = df_dues[df_dues["model"].notnull()]
    for idx,d in df_dues_upd.iterrows():
      d.model.management_section= d["management_section"]
      d.model.account_date= d["account_date"]
      d.model.cod_system_id= d["cod_system_id"]
      d.model.type_line= d["type_line"]
      d.model.discharge_type= d["discharge_type"]
      d.model.campaign= d["campaign"]
      d.model.phone_id= d["phone_id"] if not pd.isna(d["phone_id"] ) else d.model.phone_id
      d.model.updated_at= timezone.now()




    self.bulk_update(df_dues_upd,Dues,["management_section","account_date","cod_system_id","type_line","discharge_type","campaign","phone_id","updated_at"],"model")


    df_dues = df_dues.replace({np.nan: None})
    self.bulk_create(df_dues[df_dues["model"].isnull()].drop(columns=["model"]),
                    Dues,
                    df_dues[df_dues["model"].isnull()].drop(columns=["model"]).columns)

  def insert_phones(self,df):
    """Insert phones if not exist

    Args:
        df dataframe
    """
    clients = self.get_clients_df(df).drop(columns = ["model","codigo_luna"])
    phones = pd.DataFrame(Phones.objects.filter(client_id__in = clients["client_id"].to_list()) \
                .values("phone","client_id") )
    phones = pd.DataFrame(columns = ["phone","client_id"]) if phones.empty else phones

    df_phones = df.melt(
        id_vars=['DNI'],
        value_vars=['TELEFONO','TELEF_REFERENCIA_1', 'TELEF_REFERENCIA_2', 'TELEF_REFERENCIA_3'],
        var_name='phone_column',
        value_name='phone_file') \
          .drop(columns = ["phone_column"]) \
          .merge(clients, left_on = "DNI" , right_on = "identification" ) \
          .drop(columns = ["identification","DNI"])


    df_phones = df_phones[~df_phones["phone_file"].isnull()].drop_duplicates(keep="last",subset=["phone_file","client_id"])



    df_phones = df_phones.merge(
                phones ,
                left_on = ["client_id","phone_file"],
                right_on = ["client_id","phone"] ,
                how="left" ,
                indicator=True  )
    df_phones = df_phones[df_phones["_merge"] == "left_only"] \
                .drop(columns=["phone","_merge"]) \
                .rename(columns = {"phone_file":"phone"})

    df_phones["created_at"] = timezone.now()
    df_phones["updated_at"] = timezone.now()

    self.bulk_create(df_phones,Phones,df_phones.columns)

  def insert_discounts(self,df:pd.DataFrame):
    """Insert discounts from CAMPANIA dataframe column

    Args:
        df (pd.DataFrame): Dataframe
    """

    fraccionamiento = df[df['CAMPANIA'].str.contains("FRACCIONAMIENTO")][["CAMPANIA","CUENTA"]]
    dscto = df[df['CAMPANIA'].str.contains("DSCTO")][["CAMPANIA","CUENTA"]]

    fraccionamiento["type_discount"] = "Fraccionamiento"
    fraccionamiento["discount"] = df['CAMPANIA'].str.extract(r'(\d+)')

    dscto["type_discount"] = "Descuento"
    dscto["discount"] = df['CAMPANIA'].str.extract(r'(\d+)')

    dues = self.get_dues_df(df)

    #Load existing discounts
    disccounts_qry = Discounts.objects \
        .filter(
            due__account_code__in = fraccionamiento["CUENTA"].to_list() + dscto["CUENTA"].to_list(),
            deleted_at__isnull=True) \
        .order_by("due__account_code")


    disccounts = pd.DataFrame(disccounts_qry.values("due__account_code","type_discount"))
    disccounts = pd.DataFrame(columns =["due__account_code","type_discount"]) \
                    if disccounts.empty else disccounts

    disccounts["discount_model"] = disccounts_qry


    disccounts = pd.concat([fraccionamiento , dscto]).merge(
            disccounts ,
            how="left",
            right_on=["due__account_code","type_discount"],
            left_on=["CUENTA","type_discount"]
            )

    #Disable existing active related discounts
    for idx,row in disccounts[disccounts["discount_model"].notnull()].iterrows():
      row.discount_model.deleted_at = timezone.now()

    self.bulk_update(
      disccounts[disccounts["discount_model"].notnull()],
      Discounts,
      ["deleted_at"],
      "discount_model"
    )

    disccounts = disccounts.merge(dues, left_on="CUENTA", right_on="account_code" )
    disccounts["due_id"] = [ r.model.id for i,r in  disccounts.iterrows()]

    disccounts["discount"] = disccounts["discount"].fillna(0)
    disccounts = disccounts[["type_discount","discount","due_id"]]
    disccounts["created_at"] = timezone.now()
    disccounts["updated_at"] = timezone.now()
    self.bulk_create(
      disccounts,
      Discounts,
      disccounts.columns)




