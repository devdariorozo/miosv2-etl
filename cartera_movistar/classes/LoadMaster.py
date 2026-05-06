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

class LoadMaster(Load):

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
    #Estos cargues a la fecha no se están usando, se habilita la opción para que la operación maneje la trasa
    # Se almacena el registro de cargue y una copia del archivo
    pass