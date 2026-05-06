from pyspark.sql import DataFrame
from pyspark.sql import SQLContext, SparkSession, Row, Window
from pyspark.sql.types import StructType, StructField, IntegerType, StringType
from pyspark.sql.functions import datediff, to_date, lit, when, concat, expr, array, struct, avg, first, monotonically_increasing_id, col, explode, regexp_replace, count, row_number, sum, current_timestamp, to_timestamp,round, ceil
from pyspark.sql import functions

from miosv2_etl.Load import Load
from cartera_wom.models import Clients, Dues, DueTerms, Agreements
import os
import sys
import pandas as pd
from django.utils import timezone
import urllib.parse
import environ

env = environ.Env()
environ.Env.read_env()

class LoadPayments(Load):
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
        sparkSession    = SparkSession.builder.config("spark.driver.extraClassPath", "mysql-connector-j-8.0.31.jar").config("spark.driver.memory", "10g").appName("wom_cartera").getOrCreate()
        dataFrameReader = sparkSession.read
        sqlContext      = SQLContext(sparkSession)
        hostname        = env("DB_WOM_HOST")
        jdbcPort        = 3306
        username        = env("DB_WOM_USER")
        password        = urllib.parse.quote_plus(env("DB_WOM_PASSWORD"))

        base            = env("DB_WOM_NAME")
        ur1             = "jdbc:mysql://{0}:{1}/{2}?user={3}&password={4}".format(hostname,jdbcPort,base,username,password)
        name_archive    = str(sys.argv[1])

        #df
        consult_dues    = "(SELECT * from dues)df"
        consult_dues    = sqlContext.read.format('jdbc').options(url=ur1, dbtable=consult_dues).load()
        df_pagos        = dataFrameReader.option("delimiter", ';').option("header", "true").csv(self.upload.file)
        df_pagos        = df_pagos.withColumn('Valor Liquidado', when(col('Valor Liquidado').like('%,%'), regexp_replace(col('Valor Liquidado'), ',', '.')).otherwise(col('Valor Liquidado')) )
        df_pagos        = df_pagos.withColumn('Valor Liquidado', col('Valor Liquidado').cast('float'))
        df_pagos        = df_pagos.withColumn('Valor Liquidado', ceil(col('Valor Liquidado'))).withColumn('Valor Liquidado', col('Valor Liquidado').cast('int')).withColumn("file", lit(name_archive))

        window          = Window.orderBy(col('Cuenta'))
        df_pagos        = df_pagos.withColumn('row_number', row_number().over(window))
        asignacion      = df_pagos.withColumn('Fecha_Maxima_de_Pago',  to_date(col('Fecha Maxima de Pago'),"dd-MM-yy"))
        #asignacion      = asignacion.withColumn("llave_cruce_2",expr("substr(Fecha_Maxima_de_Pago, 2, length(Fecha_Maxima_de_Pago))"))
        #asignacion      = asignacion.withColumn('Fecha_Maxima_de_Pago', concat(lit(2), col('llave_cruce_2')))
        consult_dues    = consult_dues.withColumn('llave_duplicados', concat(col('id'), lit('-'), col('state'), lit('-'), col('obligacion')))
        join_dues_pagos = consult_dues.join(asignacion, consult_dues["obligacion"]  == asignacion["Cuenta"])
        join_dues_pagos = join_dues_pagos.dropDuplicates(["llave_duplicados"])
        drop_id         = join_dues_pagos.filter(col("Fecha_Maxima_de_Pago") >= col("assignment_date")).filter((col("state") != "cancelada") ).filter(((col("Fecha_Maxima_de_Pago").isNotNull()) & (col("Valor Liquidado").isNotNull())) & (col("deleted_at").isNull()))
        #drop_id         = drop_id.dropDuplicates(["Cuenta"])
        #df_pagos


        log_error = df_pagos.join(drop_id, df_pagos['Cuenta']==drop_id['Cuenta'], how='leftanti')
        log_error = log_error.withColumn('Fecha_Maxima_de_Pago',  to_date(col('Fecha Maxima de Pago'),"dd-MM-yy"))
        #log_error = log_error.withColumn("llave_cruce_2",expr("substr(Fecha_Maxima_de_Pago, 2, length(Fecha_Maxima_de_Pago))"))
        #log_error = log_error.withColumn('Fecha_Maxima_de_Pago', concat(lit(2), col('llave_cruce_2')))


        #log cruce 2
        log = df_pagos.join(consult_dues, df_pagos["Cuenta"] == consult_dues["obligacion"], how='leftanti')
        log = log.withColumn("observacion_log", lit("No existe la cuenta")).dropDuplicates(['Cuenta'])
        log = log.select(col("Cuenta").alias('obligacion'), "observacion_log")


        #log 1
        log3 = log_error.join(consult_dues, df_pagos["Cuenta"] == consult_dues["obligacion"]).filter((col("Fecha_Maxima_de_Pago") < col("assignment_date")) & (col("deleted_at").isNull()) )
        log3 = log3.withColumn("observacion_log", lit("fecha de asignacion mayor a fecha maxima de pago")).dropDuplicates(['Cuenta'])
        log3 = log3.select("obligacion", "observacion_log")


        union1 = log.union(log3)
        log4   = log_error.join(union1, log_error['Cuenta'] == union1['obligacion'], how='leftanti')
        log4   = log4.join(consult_dues, df_pagos["Cuenta"] == consult_dues["obligacion"]).filter(((col("Fecha_Maxima_de_Pago").isNull()) | (col("Valor Liquidado").isNull())) & (col("deleted_at").isNull()))
        log4   = log4.withColumn("observacion_log", lit("fecha maxima de pago o valor liquidado sin informacion")).dropDuplicates(['Cuenta'])
        log4   = log4.select("obligacion", "observacion_log")
        union2 = union1.union(log4)

        #log cancelada 2
        log2   = log_error.join(union2, log_error['Cuenta'] == union2['obligacion'], how='leftanti')
        log2   = log2.withColumn('observacion_log', lit('Cuenta cancelada'))
        log2   = log2.select("Cuenta", "observacion_log")

        union3 = union2.union(log2)
        drop_id = drop_id.withColumn('id', col('id').cast('int'))
        drop_id = drop_id.withColumn('obligacion', col('obligacion').cast('long'))
        drop_id = drop_id.sort('obligacion', 'id', ascending=True)

        data = drop_id.select("id", "obligacion", "saldo", "Valor Liquidado").collect()

        if len(data) < 1:
            self.save_error_log(union3.toPandas())
            return

        matriz = []

        for i in range(0, len(data)):
            matriz.append(list(data[i]))

        anterior = matriz[0][1]
        token = matriz[0][3]
        sald_fin = int(matriz[0][2]) - int(token)

        for i in range(0,len(matriz)):
            if  matriz[i][1] == anterior:
                token = token
            else:
                token = matriz[i][3]

            sald_fin = int(matriz[i][2]) - int(token)
            if i < (len(data)-1):
                if sald_fin < 0 and matriz[i][1] == anterior:
                    matriz[i][2] = 0
                    token = -sald_fin

                elif sald_fin < 0 and matriz[i][1] != anterior:
                    matriz[i][2] = 0
                    token = -sald_fin

                elif sald_fin >= 0 and matriz[i][1] == anterior:
                    matriz[i][2] = sald_fin
                    token = 0


                elif sald_fin >= 0 and matriz[i][1] != anterior:
                    matriz[i][2] = sald_fin
                    token = 0

                anterior = matriz[i][1]

            else:

                if sald_fin < 0:
                    matriz[i][2] = 0

                elif sald_fin >= 0:
                    matriz[i][2] = sald_fin

        schema_control = StructType([
            StructField("id_due", StringType(), True),
            StructField("obligacion_op", StringType(), True),
            StructField("saldo_op", StringType(), True),
            StructField("Valor_liquidado_op", StringType(), True)
            ])

        dfcruce = sqlContext.createDataFrame(matriz, schema_control)

        cruce_final = drop_id.join(dfcruce, drop_id['id'] == dfcruce['id_due'], how="left")

        agreements_dues = "(SELECT id as id_agre, due_id as due_id_agre from agreements) df1"
        agreements_dues = sqlContext.read.format('jdbc').options(url=ur1, dbtable=agreements_dues).load()

        join_cruce_df = cruce_final.join(agreements_dues, cruce_final['id']==agreements_dues['due_id_agre'], how='left')
        join_cruce_df = join_cruce_df.withColumn("source", lit("Importado")).withColumn("state", lit("aplicado")).withColumn("created_at1", current_timestamp() ).withColumn("updated_at1", current_timestamp() ).withColumn("deleted_at1", lit(None).cast("string"))

        select_pays   = join_cruce_df.dropDuplicates(["row_number"])
        select_pays   = select_pays.select("id_agre", "id", "Valor Liquidado", "Fecha_Maxima_de_Pago","Lineas Pagadas","Debitos", "source", "state", "created_at1", "updated_at1", "deleted_at1")
        select_pays   = select_pays.withColumnRenamed("Valor Liquidado", "payment_amount") \
                                    .withColumnRenamed("Fecha_Maxima_de_Pago", "payment_date") \
                                    .withColumnRenamed("created_at1", "created_at") \
                                    .withColumnRenamed("updated_at1", "updated_at") \
                                    .withColumnRenamed("deleted_at1", "deleted_at") \
                                    .withColumnRenamed("id", "due_id") \
                                    .withColumnRenamed("id_agre", "agreement_id") \
                                    .withColumnRenamed("Lineas Pagadas", "paid_lines") \
                                    .withColumnRenamed("Debitos", "debits")
        table = 'pays'
        select_pays.write.format('jdbc').options(url=ur1, dbtable=table).option("numPartitions", 40).mode('append').save()


        join_cruce_up = join_cruce_df.select('id', 'saldo_op')
        table2 = 'saldo_up_temp'
        #join_cruce_up.write.format('jdbc').options(url=ur1, dbtable=table2).option("numPartitions", 40).mode('overwrite').save()

        now = timezone.now()
        nombre_archivo = str(now.date())+str(now.second)+'_logs_errors.xlsx'

        validacion = union3.count()
        print(validacion)
        if validacion > 0:
            table3 = "uploads_temp"
            count_pays = select_pays.count()
            cons_uplo = "(SELECT id, state, upload_type_id from uploads where state = 'en_proceso' and upload_type_id = 2) df1"
            cons_uplo = sqlContext.read.format('jdbc').options(url=ur1, dbtable=cons_uplo).load().collect()[0][0]
            consult_uploads = join_cruce_df.select(lit(cons_uplo).alias('id_uploads1'), lit(count_pays).alias("reg_act"), lit(nombre_archivo).alias("file_errors"), lit(1).alias('visibility_error') )
            consult_uploads = consult_uploads.limit(1)
            #consult_uploads.write.format('jdbc').options(url=ur1, dbtable=table3).option("numPartitions", 40).mode('overwrite').save()
            #union3.repartition(1).write.format("com.crealytics.spark.excel").option('header', 'true').save("file:///mnt/wom_cartera/logs/"+nombre_archivo)
            self.save_error_log(union3.toPandas())
        else:
            table3 = "uploads_temp"
            count_pays = select_pays.count()
            cons_uplo = "(SELECT id, state from uploads where state = 'en_proceso') df1"
            cons_uplo = sqlContext.read.format('jdbc').options(url=ur1, dbtable=cons_uplo).load().collect()[0][0]
            consult_uploads = join_cruce_df.select(lit(cons_uplo).alias('id_uploads1'), lit(count_pays).alias("reg_act"), lit(None).cast('string').alias("file_errors"), lit(0).alias('visibility_error') )
            consult_uploads = consult_uploads.limit(1)
            #consult_uploads.write.format('jdbc').options(url=ur1, dbtable=table3).option("numPartitions", 40).mode('overwrite').save()


        #print(consult_uploads["reg_act"])
        self.upload.reg_act = consult_uploads.first()["reg_act"]
        join_cruce_up = join_cruce_up.toPandas()
        sparkSession.stop()


        self.update_dues(join_cruce_up)
        self.update_agrements(join_cruce_up)
        self.update_due_terms(join_cruce_up)
        Agreements.objects.filter( current_valor_cuota = 0 ).update(estado = 'cancelado')

    def update_dues(self , saldo_up_temp: DataFrame):
        """Update dues and states

        Args:
            saldo_up_temp (DataFrame): dataframe of match
        """
        dues_qry                                 = Dues.objects.filter(id__in = saldo_up_temp["id"].to_numpy() ).order_by('id')
        dues                                     = pd.DataFrame( list(dues_qry.order_by('id').values() ) )
        if len(dues) < 1:
            return
        dues["dues_model"]                       = list(dues_qry)
        dues.merge( saldo_up_temp).apply(lambda row: self.change_dues(row) ,axis=1 )
        self.bulk_update( dues,Dues , ["saldo" , "state"] , "dues_model" )

    def update_agrements(self , saldo_up_temp: DataFrame):
        """Update agremetns values

        Args:
            saldo_up_temp (DataFrame): dataframe of match
        """
        agrements_qry                            = Agreements.objects.filter(due_id__in = saldo_up_temp["id"].to_numpy() ).order_by('id')
        agrements                                = pd.DataFrame( list(agrements_qry.order_by('id').values() ) )
        if len(agrements) < 1:
            return
        agrements["agrements_model"]             = list(agrements_qry)
        agrements.merge( saldo_up_temp , left_on = "due_id" , right_on = "id").apply(lambda row: self.change_agrement(row) ,axis=1 )
        self.bulk_update( agrements, Agreements , ["current_valor_cuota"] , "agrements_model" )

    def update_due_terms(self , saldo_up_temp: DataFrame):
        """Update terms

        """
        due_terms_qry                            = DueTerms.objects.filter(due_id__in = saldo_up_temp["id"].to_numpy() ).order_by('id')
        due_terms                                = pd.DataFrame( list(due_terms_qry.order_by('id').values() ) )
        if len(due_terms) < 1:
            return
        due_terms["due_terms_model"]             = list(due_terms_qry)
        due_terms.merge( saldo_up_temp , left_on = "due_id" , right_on = "id").apply(lambda row: self.change_due_term(row) ,axis=1 )
        self.bulk_update( due_terms, DueTerms , ["value"] ,"due_terms_model" )

    def change_dues(self , x):
        x.dues_model.saldo = int(x.saldo_op)
        x.dues_model.state = "cancelada" if x.dues_model.saldo < 1 else x.dues_model.state
        return x

    def change_agrement(self,x):
        x.agrements_model.current_valor_cuota = x.saldo_op
        return x

    def change_due_term(self ,x):
        x.due_terms_model.value = x.saldo_op
        return x
