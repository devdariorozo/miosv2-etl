from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistar.models import Clients,Dues,TempTrandeuda,Invoices,Promises
from django.db.models import F, Subquery
import numpy as np
import pandas as pd
import sys
import os
import math
from urllib.parse import quote_plus
from miosv2_etl import settings
from django.db import connections

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadTranDeuda(Load):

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
    try:
        df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='utf-8' , on_bad_lines="skip" , header=None)
    except UnicodeDecodeError:
        try:
            df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='latin1' , on_bad_lines="skip" , header=None)
        except UnicodeDecodeError:
            df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='ISO-8859-1' , on_bad_lines="skip" , header=None)


    df.columns = ["cod_luna_deuda","cod_luna","cod_sistema","cod_cliente","cod_cuenta","cod_servicio","letra","cuota","cod_tipo_documento","nro_documento",
    "cod_empresa","cod_agrupacion","fecha_emision","fecha_vencimiento","cod_moneda","monto_facturado","monto_ajustado","monto_pagado","monto_reclamado",
    "monto_exigible","ind_campania","ind_penalidad","ind_renta_vencida"]

    df_columns = ["cod_cuenta", "nro_documento","fecha_emision", "fecha_vencimiento", "monto_exigible"]
    df = df[df_columns]
    for c in df.columns:
        df[c] = df[c].str[:190]


    filter_zeros = df.monto_exigible.str.contains(r'^\..*$')
    df.loc[filter_zeros , 'monto_exigible'] = "0" + df[filter_zeros]["monto_exigible"]
    df["monto_exigible"] = pd.to_numeric(df["monto_exigible"])

    df["fecha_emision"] = pd.to_datetime(df["fecha_emision"])
    df["fecha_vencimiento"] = pd.to_datetime(df["fecha_vencimiento"])

    invoices_qry = Invoices.objects \
                  .order_by("id")
    invoices = pd.DataFrame(invoices_qry.values("number_invoice","broadcast_date","due_date","amount_payable"))
    invoices = pd.DataFrame(columns = ["number_invoice","broadcast_date","due_date","amount_payable"]) if invoices.empty else invoices
    invoices["model"] = invoices_qry
    invoices["number_invoice"] = invoices["number_invoice"].astype(str)
    #Disable invoices that do not exist in uploaded file
    del_invoices = invoices.merge(df,how="left",left_on = "number_invoice" , right_on="nro_documento")
    del_invoices = del_invoices[del_invoices["nro_documento"].isnull()]


    if len(del_invoices) > 0:
      del_voice_list = del_invoices["number_invoice"].to_list()
      chunk = math.ceil(len(del_voice_list))
      for x in range(0,chunk , 100000):
        Invoices.objects \
          .filter(number_invoice__in = del_voice_list[x:x+100000]) \
          .update(deleted_at = timezone.now())

    # Merge with dues
    df                    = df.merge(invoices , how="left" , left_on="nro_documento", right_on="number_invoice" )
    dues_qry              = Dues.objects.order_by("account_code")
    dues                  = pd.DataFrame(dues_qry.values("id","account_code")) if dues_qry.count() > 0 else  pd.DataFrame(columns = ["id","account_code"])
    dues.rename(columns   = {"id":"due_id"}  ,inplace=True)
    dues["account_code"]  = dues["account_code"].astype(str)
    dues["model_due"]     = dues_qry
    if dues_qry.count() < 1:
      return

    #mark promises kept
    del_dues = dues.merge(df , how="left",left_on = "account_code" , right_on="cod_cuenta")
    dues["exists"] = del_dues["cod_cuenta"].notnull()
    del_dues = del_dues[del_dues["cod_cuenta"].isnull()]

    if len(del_dues) > 0:
      Dues.objects \
          .filter(id__in = del_dues["due_id"].to_list()) \
          .update(deleted_at = timezone.now())

      Promises.objects \
        .filter(due_id__in = del_dues["due_id"].to_list()) \
        .update(promise_state_id = 23)



    df = df.merge(dues , left_on="cod_cuenta" , right_on="account_code")

    # Create unexisting invoices
    df_insert = df[df["model"].isnull()][df_columns+["due_id"]].rename(columns={
      "nro_documento":"number_invoice",
      "fecha_emision":"broadcast_date",
      "fecha_vencimiento":"due_date",
      "monto_exigible":"amount_payable",
    }).drop(columns = ["cod_cuenta"])

    df_insert["created_at"] = timezone.now()
    df_insert["updated_at"] = timezone.now()

    self.bulk_create(
      df_insert,
      Invoices,
      df_insert.columns
    )

    # Update existing invoices information
    df_update = df[df["model"].notnull()]
    for idx,inv in df_update.iterrows():
      inv.model.number_invoice = inv.nro_documento
      inv.model.broadcast_date = inv.fecha_emision
      inv.model.due_date = inv.fecha_vencimiento
      inv.model.amount_payable = inv.monto_exigible
      inv.model.updated_at = timezone.now()
      inv.model.deleted_at = None

    self.bulk_update(
      df_update,
      Invoices,
      ["number_invoice","broadcast_date","due_date","amount_payable","updated_at","deleted_at"],
      "model"
      )

    #Update due balance
    balance   = df.groupby(['due_id'])["monto_exigible"].sum().reset_index()
    df        = df[["due_id","model_due"]].drop_duplicates(subset=["due_id"] , keep="last")
    balance   = balance.merge(df ,on = "due_id")
    for idx,row in balance.iterrows():
      row.model_due.balance = row.monto_exigible
      row.model_due.deleted_at = None

    self.bulk_update(
      balance,
      Dues,
      ["balance","deleted_at"],
      "model_due"
      )


