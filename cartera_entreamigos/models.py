# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Addresses(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING, blank=True, null=True)
    place = models.ForeignKey('GeneralParameters', models.DO_NOTHING, blank=True, null=True)
    entidad = models.CharField(max_length=20, blank=True, null=True)
    direccion = models.CharField(max_length=200)
    secuencia = models.IntegerField(blank=True, null=True)
    zona = models.CharField(max_length=60, blank=True, null=True)
    ciudad = models.CharField(max_length=60)
    departamento = models.CharField(max_length=60)
    tipo_direccion = models.CharField(max_length=10)
    estrato = models.IntegerField(blank=True, null=True)
    pais = models.CharField(max_length=30)
    codigo_postal = models.CharField(max_length=30, blank=True, null=True)
    estado = models.CharField(max_length=10)
    datos_demograficos = models.CharField(max_length=15, blank=True, null=True)
    direcciones_correspondencia = models.CharField(max_length=1, blank=True, null=True)
    calificacion_positiva = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'addresses'


class Agreements(models.Model):
    id = models.BigAutoField(primary_key=True)
    due = models.ForeignKey('Dues', models.DO_NOTHING, blank=True, null=True)
    plazos_ids = models.CharField(max_length=191)
    tipo_acuerdo = models.CharField(max_length=191)
    valor_acuerdo = models.FloatField()
    valor_cuota = models.FloatField()
    numero_cuotas = models.IntegerField()
    fecha_pago = models.DateField()
    current_valor_cuota = models.FloatField()
    estado = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'agreements'


class AssigmentClients(models.Model):
    id = models.BigAutoField(primary_key=True)
    client_id = models.PositiveBigIntegerField()
    user_id = models.IntegerField()
    temporary = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'assigment_clients'


class Assignments(models.Model):
    id = models.BigAutoField(primary_key=True)
    obligation = models.CharField(max_length=191, blank=True, null=True)
    strategy = models.ForeignKey('Strategies', models.DO_NOTHING)
    client = models.ForeignKey('Clients', models.DO_NOTHING, blank=True, null=True)
    state = models.ForeignKey('GeneralParameters', models.DO_NOTHING, blank=True, null=True)
    user_id = models.BigIntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'assignments'


class CampaignUsers(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING, blank=True, null=True)
    user_id = models.PositiveIntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'campaign_users'


class Campaigns(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=191, blank=True, null=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'campaigns'


class Clients(models.Model):
    id = models.BigAutoField(primary_key=True)
    identification = models.CharField(max_length=15, blank=True, null=True)
    entidad = models.CharField(db_column='Entidad', max_length=20, blank=True, null=True)  # Field name made lowercase.
    sexo = models.CharField(db_column='Sexo', max_length=1)  # Field name made lowercase.
    estado = models.CharField(db_column='Estado', max_length=25, blank=True, null=True)  # Field name made lowercase.
    primer_apellido = models.CharField(max_length=20)
    segundo_apellido = models.CharField(max_length=20, blank=True, null=True)
    primer_nombre = models.CharField(max_length=20)
    segundo_nombre = models.CharField(max_length=20, blank=True, null=True)
    fecha_proxima_accion = models.DateTimeField(blank=True, null=True)
    empresa = models.CharField(max_length=40, blank=True, null=True)
    estado_civil = models.CharField(max_length=1, blank=True, null=True)
    fecha_nacimiento = models.DateTimeField(blank=True, null=True)
    idioma = models.CharField(max_length=15, blank=True, null=True)
    ultimo_contacto = models.DateTimeField(blank=True, null=True)
    ocupacion = models.CharField(max_length=20, blank=True, null=True)
    profesion = models.CharField(max_length=20, blank=True, null=True)
    ingresos = models.FloatField(blank=True, null=True)
    persona_a_cargo = models.IntegerField(blank=True, null=True)
    definicion_usuario = models.CharField(max_length=15, blank=True, null=True)
    scoring = models.CharField(max_length=20, blank=True, null=True)
    estrategia = models.CharField(max_length=30, blank=True, null=True)
    entra_a_estrategia = models.DateTimeField(blank=True, null=True)
    salida_de_estrategia = models.DateTimeField(blank=True, null=True)
    tipo_asignacion_estrategia = models.CharField(max_length=20, blank=True, null=True)
    fecha_entrada_sistema = models.DateTimeField(blank=True, null=True)
    grupo = models.CharField(max_length=30, blank=True, null=True)
    direcciones = models.IntegerField(blank=True, null=True)
    telefonos = models.IntegerField(blank=True, null=True)
    obligaciones = models.IntegerField(blank=True, null=True)
    lineas_ocupadas = models.IntegerField(blank=True, null=True)
    llamadas_no_contestadas = models.IntegerField(blank=True, null=True)
    pago_remuneracion = models.CharField(max_length=1, blank=True, null=True)
    total_promesas_rotas = models.IntegerField(blank=True, null=True)
    promesas_rotas = models.IntegerField(blank=True, null=True)
    compromisos = models.IntegerField(blank=True, null=True)
    gecha_asignacion_usuario = models.DateField(blank=True, null=True)
    tipo_asignacion = models.CharField(max_length=1, blank=True, null=True)
    fecha_primera_asignacion = models.DateTimeField(blank=True, null=True)
    dia_remuneracion = models.IntegerField(blank=True, null=True)
    ultimo_grupo = models.CharField(max_length=30, blank=True, null=True)
    ultimo_usuario = models.CharField(max_length=20, blank=True, null=True)
    calificacion = models.CharField(max_length=10, blank=True, null=True)
    estado_asignado = models.CharField(max_length=1, blank=True, null=True)
    gestiones_positivas = models.IntegerField(blank=True, null=True)
    gestiones_negativas = models.IntegerField(blank=True, null=True)
    visitas_rotas = models.IntegerField(blank=True, null=True)
    total_visitas_rotas = models.IntegerField(blank=True, null=True)
    gestiones_contacto_directo = models.IntegerField(blank=True, null=True)
    gestiones_contacto_indirecto = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    management_means = models.JSONField(blank=True, null=True)
    next_management_date = models.DateTimeField(blank=True, null=True)
    assigment = models.IntegerField(blank=True, null=True)
    state_gestion = models.IntegerField(blank=True, null=True , default=1)

    class Meta:
        managed = False
        db_table = 'clients'


class ClientsTemp(models.Model):
    documento = models.TextField(db_column='Documento', blank=True, null=True)  # Field name made lowercase.
    nombre = models.TextField(db_column='Nombre', blank=True, null=True)  # Field name made lowercase.
    ciudad = models.TextField(db_column='Ciudad', blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'clients_temp'


class Divipolas(models.Model):
    id = models.BigAutoField(primary_key=True)
    cod_depto = models.CharField(max_length=191)
    cod_mpio = models.CharField(max_length=191)
    dpto = models.CharField(max_length=191)
    nom_mpio = models.CharField(max_length=191)
    tipo_municipio = models.CharField(max_length=191)
    indicativo = models.CharField(max_length=5)

    class Meta:
        managed = False
        db_table = 'divipolas'


class DueTerms(models.Model):
    id = models.BigAutoField(primary_key=True)
    due = models.ForeignKey('Dues', models.DO_NOTHING, blank=True, null=True)
    value = models.FloatField(blank=True, null=True)
    term = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'due_terms'


class Dues(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    sub_entidad = models.CharField(max_length=20, blank=True, null=True)
    producto = models.CharField(max_length=20, blank=True, null=True)
    numero_obligacion = models.CharField(max_length=32)
    fecha_apertura = models.DateField()
    dia_ciclo = models.IntegerField(blank=True, null=True)
    dia_facturacion = models.IntegerField()
    dias_mora = models.IntegerField()
    dias_mora_iniciales = models.IntegerField()
    fecha_pago = models.DateField()
    puntaje_credito = models.IntegerField(blank=True, null=True)
    puntaje_comportamiento = models.IntegerField(blank=True, null=True)
    fecha_vencimiento = models.DateField(blank=True, null=True)
    frecuencia_pago = models.IntegerField(blank=True, null=True)
    fecha_castigo = models.DateField(blank=True, null=True)
    fecha_actualizacion = models.DateField(blank=True, null=True)
    estado = models.CharField(max_length=10, blank=True, null=True)
    estrategia = models.CharField(max_length=15, blank=True, null=True)
    fecha_prescripcion = models.DateField(blank=True, null=True)
    oficina = models.CharField(max_length=15, blank=True, null=True)
    fecha_ingreso = models.DateField(blank=True, null=True)
    saldo_original = models.FloatField(blank=True, null=True)
    saldo_capital = models.FloatField(blank=True, null=True)
    interese_sobre_saldo = models.FloatField(blank=True, null=True)
    saldo_total = models.FloatField(blank=True, null=True)
    limite_credito = models.FloatField(blank=True, null=True)
    sobregiro = models.FloatField(blank=True, null=True)
    capital_mora = models.FloatField(blank=True, null=True)
    intereses_mora = models.FloatField(blank=True, null=True)
    valor_cuota = models.FloatField(blank=True, null=True)
    cantidad_disputada = models.FloatField(blank=True, null=True)
    saldo_mora = models.FloatField(blank=True, null=True)
    mora_inicial = models.FloatField(blank=True, null=True)
    saldo_inicial = models.FloatField(blank=True, null=True)
    tasa_cambio = models.FloatField(blank=True, null=True)
    fecha_tasa_cambio = models.DateField(blank=True, null=True)
    moneda = models.CharField(max_length=3, blank=True, null=True)
    tipo_relacion = models.CharField(max_length=15)
    valor_seguro = models.FloatField(blank=True, null=True)
    tasa_interes = models.FloatField(blank=True, null=True)
    valor_provisionado = models.FloatField(blank=True, null=True)
    fecha_entrada_estado = models.DateTimeField(blank=True, null=True)
    causa_estado = models.CharField(max_length=20, blank=True, null=True)
    fecha_ultima_reestructuracion = models.DateField(blank=True, null=True)
    datos_calificacion = models.CharField(max_length=16, blank=True, null=True)
    calificacion_obligacion = models.CharField(max_length=10, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'dues'


class Emails(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    email = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'emails'


class FilterStrategy(models.Model):
    id = models.BigAutoField(primary_key=True)
    filter = models.ForeignKey('Filters', models.DO_NOTHING)
    strategy = models.ForeignKey('Strategies', models.DO_NOTHING)
    value1 = models.CharField(max_length=191, blank=True, null=True)
    order_filter = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'filter_strategy'


class Filters(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    name = models.CharField(max_length=191)
    rang_date = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'filters'


class GeneralParameterTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(unique=True, max_length=10)
    description = models.CharField(max_length=70)
    is_application_parameter = models.IntegerField()
    is_list_strategy = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'general_parameter_types'


class GeneralParameters(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    name = models.CharField(max_length=191)
    general_parameter_type = models.ForeignKey('self', models.DO_NOTHING, blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    id_validator = models.IntegerField(blank=True, null=True)
    description = models.CharField(max_length=191)
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'general_parameters'


class GenerateMasses(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    send_to_option = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='send_to_option', related_name='send_to_option')
    massive_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='massive_type', related_name='massive_type')
    message = models.TextField(blank=True, null=True)
    campaign_id = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    subject = models.CharField(max_length=100, blank=True, null=True)
    error_file = models.CharField(max_length=250, blank=True, null=True)
    state = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'generate_masses'


class GroupStrategy(models.Model):
    id = models.BigAutoField(primary_key=True)
    group = models.ForeignKey('Groups', models.DO_NOTHING)
    strategy = models.ForeignKey('Strategies', models.DO_NOTHING)
    state = models.ForeignKey(GeneralParameters, models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'group_strategy'


class GroupUsers(models.Model):
    id = models.BigAutoField(primary_key=True)
    user_id = models.BigIntegerField(blank=True, null=True)
    doc_user = models.CharField(max_length=191, blank=True, null=True)
    group = models.ForeignKey('Groups', models.DO_NOTHING)
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'group_users'


class Groups(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING)
    user_id = models.BigIntegerField()
    name = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    is_active = models.IntegerField()
    rol = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'groups'


class HistoricalChurns(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    due = models.ForeignKey(Dues, models.DO_NOTHING, blank=True, null=True)
    identification = models.CharField(max_length=191, blank=True, null=True)
    obligation = models.CharField(max_length=191, blank=True, null=True)
    churn = models.CharField(max_length=191, blank=True, null=True)
    discount_percentage = models.FloatField(blank=True, null=True)
    effective_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'historical_churns'


class Jobs(models.Model):
    id = models.BigAutoField(primary_key=True)
    queue = models.CharField(max_length=191)
    payload = models.TextField()
    attempts = models.PositiveIntegerField()
    reserved_at = models.PositiveIntegerField(blank=True, null=True)
    available_at = models.PositiveIntegerField()
    created_at = models.PositiveIntegerField()

    class Meta:
        managed = False
        db_table = 'jobs'


class Management(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    rrhh_id = models.IntegerField(blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    management_date = models.DateTimeField(blank=True, null=True)
    observations = models.CharField(max_length=1024, blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    status = models.CharField(max_length=191, blank=True, null=True)
    management_next_date = models.DateTimeField(blank=True, null=True)
    obligation = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    duration = models.TimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'management'


class ManagementGroups(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True)
    name = models.CharField(max_length=120, blank=True, null=True)
    visible = models.IntegerField(blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    father_id = models.BigIntegerField(blank=True, null=True)
    last_nivel = models.IntegerField(blank=True, null=True)
    fields = models.CharField(max_length=1200, blank=True, null=True)
    table = models.CharField(max_length=120, blank=True, null=True)
    type_fields = models.CharField(max_length=520, blank=True, null=True)
    field_group = models.IntegerField(blank=True, null=True)
    type_visual_group = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='type_visual_group', related_name='type_visual_group', blank=True, null=True)
    addable = models.IntegerField(blank=True, null=True)
    editable = models.IntegerField(blank=True, null=True)
    deletable = models.IntegerField(blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'management_groups'


class Migrations(models.Model):
    migration = models.CharField(max_length=191)
    batch = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'migrations'


class Pays(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    payment_amount = models.FloatField()
    payment_date = models.DateField()
    account_name = models.CharField(max_length=191, blank=True, null=True)
    channel = models.CharField(max_length=191, blank=True, null=True)
    capital_balance = models.FloatField()
    percentage_gac = models.FloatField()
    value_gac = models.FloatField()
    state = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    franja = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'pays'


class PersonalAccessTokens(models.Model):
    id = models.BigAutoField(primary_key=True)
    tokenable_type = models.CharField(max_length=191)
    tokenable_id = models.PositiveBigIntegerField()
    name = models.CharField(max_length=191)
    token = models.CharField(unique=True, max_length=64)
    abilities = models.TextField(blank=True, null=True)
    last_used_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'personal_access_tokens'


class Phones(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    telephone_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True)
    due = models.ForeignKey(Dues, models.DO_NOTHING, blank=True, null=True)
    entidad = models.CharField(max_length=20, blank=True, null=True)
    telefono = models.CharField(max_length=11)
    extension = models.IntegerField(blank=True, null=True)
    codigo_pais = models.IntegerField()
    indicativo = models.IntegerField()
    estado = models.CharField(max_length=12)
    secuencia = models.IntegerField(blank=True, null=True)
    datos_demograficos = models.CharField(max_length=15, blank=True, null=True)
    tipo_telefono = models.CharField(max_length=7, blank=True, null=True)
    tipo_direccion = models.CharField(max_length=15, blank=True, null=True)
    calificacion_positiva = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'phones'


class ReasonsNotPays(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    tree_tipification_id = models.BigIntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'reasons_not_pays'


class Strategies(models.Model):
    id = models.BigAutoField(primary_key=True)
    fecha_vigencia = models.DateTimeField(blank=True, null=True)
    name = models.CharField(max_length=255)
    user_id = models.BigIntegerField(blank=True, null=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING)
    strategy_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING)
    rol = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'strategies'


class TreeContacts(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tree_contacts'


class TreeSubtipifications(models.Model):
    id = models.BigAutoField(primary_key=True)
    tree_tipification = models.ForeignKey('TreeTipifications', models.DO_NOTHING, blank=True, null=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tree_subtipifications'


class TreeTipifications(models.Model):
    id = models.BigAutoField(primary_key=True)
    tree_contact = models.ForeignKey(TreeContacts, models.DO_NOTHING, blank=True, null=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    tipo = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tree_tipifications'


class UploadTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    rols = models.CharField(max_length=191)
    order = models.PositiveIntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    state = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'upload_types'


class Uploads(models.Model):
    id = models.BigAutoField(primary_key=True)
    upload_type = models.ForeignKey(UploadTypes, models.DO_NOTHING, blank=True, null=True)
    user = models.CharField(max_length=191)
    observations = models.CharField(max_length=255)
    file = models.CharField(max_length=191, blank=True)
    reg_act = models.IntegerField(blank=True, null=True)
    visibility = models.IntegerField()
    visibility_error = models.IntegerField(blank=True, null=True)
    file_errors = models.CharField(max_length=191, blank=True, null=True)
    fecha_vigencia = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    state = models.CharField(max_length=10, blank=True, null=True)
    type = models.CharField(max_length=1, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'uploads'


class UploadsTemp(models.Model):
    id_uploads1 = models.DecimalField(max_digits=2, decimal_places=0)
    reg_act = models.IntegerField()
    file_errors = models.TextField(blank=True, null=True)
    visibility_error = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'uploads_temp'


class VicidialLists(models.Model):
    id = models.BigIntegerField(unique=True)
    name_list = models.CharField(max_length=191)
    date = models.DateField()
    list_id = models.BigAutoField(primary_key=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'vicidial_lists'


class Vicidials(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    user_id = models.BigIntegerField(blank=True, null=True)
    cui = models.CharField(max_length=60, blank=True, null=True)
    lead_id = models.CharField(max_length=60, blank=True, null=True)
    phone_customer = models.CharField(max_length=30, blank=True, null=True)
    uid = models.CharField(max_length=60, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'vicidials'
