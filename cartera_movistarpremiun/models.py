# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class AccountStatements(models.Model):
    id = models.BigAutoField(primary_key=True)
    cod_state = models.PositiveBigIntegerField(unique=True)
    name = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'account_statements'


class Addresses(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=191, blank=True, null=True)
    department = models.CharField(max_length=191, blank=True, null=True)
    district = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'addresses'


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
    cod_luna = models.CharField(unique=True, max_length=100)
    # cod_client = models.CharField(max_length=191, blank=True, null=True)
    cod_client_sf = models.CharField(db_column='cod_client_SF', max_length=255)  # Field name made lowercase.
    client = models.CharField(max_length=250)
    type_identification = models.CharField(max_length=255)
    identification = models.CharField(unique=True, max_length=191, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    type_cartera = models.CharField(max_length=191, blank=True, null=True)
    upload_date = models.DateTimeField(blank=True, null=True)
    responsible = models.CharField(max_length=191, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'clients'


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


class DuePromise(models.Model):
    id = models.BigAutoField(primary_key=True)
    due = models.ForeignKey('Dues', models.DO_NOTHING)
    promise = models.ForeignKey('Promises', models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'due_promise'


class DueManagement(models.Model):
    id = models.BigAutoField(primary_key=True)
    due = models.ForeignKey('Dues', models.DO_NOTHING)
    management = models.ForeignKey('Managements', models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'due_management'


class Dues(models.Model):
    id = models.BigAutoField(primary_key=True)
    account_code = models.CharField(unique=True, max_length=191)
    cod_client = models.CharField(max_length=191, blank=True, null=True)
    system = models.CharField(max_length=191)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    type_service = models.CharField(max_length=191)
    service_number = models.CharField(max_length=191)
    service_state = models.CharField(max_length=191)
    service_code = models.CharField(max_length=191)
    balance = models.CharField(max_length=191, blank=True, null=True)
    account_date = models.DateField()
    campaign = models.CharField(max_length=191)
    management_act = models.CharField(max_length=191, blank=True, null=True)
    conca = models.CharField(max_length=191)
    cluster = models.CharField(max_length=191)
    business = models.CharField(max_length=191)
    effective_date = models.DateTimeField(blank=True, null=True)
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


class GeneralParameterTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(unique=True, max_length=10)
    description = models.CharField(max_length=70)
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
    general_parameter_type = models.ForeignKey(GeneralParameterTypes, models.DO_NOTHING, blank=True, null=True)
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


class InvoicePromise(models.Model):
    id = models.BigAutoField(primary_key=True)
    promise = models.ForeignKey('Promises', models.DO_NOTHING)
    invoice = models.ForeignKey('Invoices', models.DO_NOTHING)
    original_value = models.FloatField()
    amount_promise = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'invoice_promise'


class Invoices(models.Model):
    id = models.BigAutoField(primary_key=True)
    due = models.ForeignKey(Dues, models.DO_NOTHING)
    debt_code = models.CharField(unique=True, max_length=191)
    doc_fiscal_id = models.CharField(max_length=191)
    type_doc_fiscal = models.CharField(max_length=191)
    num_doc_fiscal = models.CharField(max_length=191)
    debt_date = models.DateField()
    creation_date = models.DateField()
    broadcast_date = models.DateField()
    due_date = models.DateField()
    currency = models.CharField(max_length=191)
    amount_invoiced = models.FloatField()
    amount_adjusted = models.FloatField()
    amount_paid = models.FloatField()
    amount_reclaimed = models.FloatField()
    amount_balance = models.FloatField()
    amount_required = models.FloatField()
    cargo_group = models.CharField(max_length=191)
    key = models.CharField(max_length=191)
    link = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'invoices'


class ManagementGroups(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True, related_name='type')
    name = models.CharField(max_length=120, blank=True, null=True)
    visible = models.IntegerField(blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    father_id = models.BigIntegerField(blank=True, null=True)
    last_nivel = models.IntegerField(blank=True, null=True)
    fields = models.CharField(max_length=1200, blank=True, null=True)
    table = models.CharField(max_length=120, blank=True, null=True)
    type_fields = models.CharField(max_length=520, blank=True, null=True)
    field_group = models.IntegerField(blank=True, null=True)
    type_visual_group = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='type_visual_group', blank=True, null=True)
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


class Managements(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    user_id = models.IntegerField(blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    account_omnicanalidad = models.CharField(max_length=191, blank=True, null=True)
    user_contact = models.CharField(max_length=191, blank=True, null=True)
    management_date = models.DateTimeField()
    comments = models.TextField(blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    management_next_date = models.DateTimeField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    promise = models.ForeignKey('Promises', models.DO_NOTHING, blank=True, null=True)
    start_hour = models.TimeField()
    end_hour = models.TimeField()

    class Meta:
        managed = False
        db_table = 'managements'


class Migrations(models.Model):
    migration = models.CharField(max_length=191)
    batch = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'migrations'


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
    phone = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    telephone_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True, related_name='telephone_type')
    city_id = models.IntegerField(blank=True, null=True)
    place = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True, related_name='place')
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'phones'


class Promises(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    pay_date = models.DateTimeField(blank=True, null=True)
    amount_promise = models.CharField(max_length=191)
    promise_state = models.ForeignKey(GeneralParameters, models.DO_NOTHING)
    observations = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    user_id = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'promises'


class SystemCodes(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    acronym = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'system_codes'


class TempMasterDelta(models.Model):
    id = models.BigAutoField(primary_key=True)
    cod_sistema = models.CharField(max_length=191)
    cod_cliente = models.CharField(max_length=191)
    cod_cuenta = models.CharField(max_length=191)
    cod_servicio = models.CharField(max_length=191)
    cod_estado = models.CharField(max_length=191)

    class Meta:
        managed = False
        db_table = 'temp_master_delta'


class TempMasterDeuda(models.Model):
    id = models.BigAutoField(primary_key=True)
    cod_luna = models.CharField(max_length=191, blank=True, null=True)
    cod_tipo_identificacion = models.CharField(max_length=191, blank=True, null=True)
    nro_identificacion = models.CharField(max_length=191, blank=True, null=True)
    nombre = models.CharField(max_length=191, blank=True, null=True)
    apellido_paterno = models.CharField(max_length=191, blank=True, null=True)
    apellido_materno = models.CharField(max_length=191, blank=True, null=True)
    cod_score_convergente = models.CharField(max_length=191, blank=True, null=True)
    fecha_registro = models.CharField(max_length=191, blank=True, null=True)
    cod_convergencia = models.CharField(max_length=191, blank=True, null=True)
    cod_agencia_call = models.CharField(max_length=191, blank=True, null=True)
    cod_agencia_avanzada = models.CharField(max_length=191, blank=True, null=True)
    cod_rango_deuda = models.CharField(max_length=191, blank=True, null=True)
    fecha_cambio_gestion = models.CharField(max_length=191, blank=True, null=True)
    cod_segmento = models.CharField(max_length=191, blank=True, null=True)
    cod_zonal = models.CharField(max_length=191, blank=True, null=True)
    cod_estrategia = models.CharField(max_length=191, blank=True, null=True)
    add1 = models.CharField(max_length=191, blank=True, null=True)
    add2 = models.CharField(max_length=191, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'temp_master_deuda'


class TypificationActions(models.Model):
    id = models.BigAutoField(primary_key=True)
    actions = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_actions'


class TypificationConsequences(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    typification_contact = models.ForeignKey('TypificationContacts', models.DO_NOTHING)
    weight = models.IntegerField(blank=True, null=True)
    cod_rpta = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_consequences'


class TypificationContacts(models.Model):
    id = models.BigAutoField(primary_key=True)
    contacts = models.CharField(max_length=191, blank=True, null=True)
    typification_action = models.ForeignKey(TypificationActions, models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_contacts'


class TypificationNoPayments(models.Model):
    id = models.BigAutoField(primary_key=True)
    no_payment = models.CharField(max_length=191, blank=True, null=True)
    typification_consequence = models.ForeignKey(TypificationConsequences, models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_no_payments'


class UploadTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    rols = models.CharField(max_length=191)
    order = models.PositiveIntegerField()
    state = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'upload_types'


class Uploads(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.CharField(max_length=191)
    upload_type = models.ForeignKey(UploadTypes, models.DO_NOTHING)
    definitive = models.CharField(max_length=191, blank=True, null=True)
    administrative_file = models.CharField(max_length=191)
    observations = models.CharField(max_length=255)
    reg_act = models.IntegerField(blank=True, null=True)
    visibility = models.IntegerField()
    visibility_error = models.IntegerField(blank=True, null=True)
    file_errors = models.CharField(max_length=191, blank=True, null=True)
    state = models.CharField(max_length=10)
    type = models.CharField(max_length=1)
    fecha_vigencia = models.DateTimeField(blank=True, null=True)
    # active = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    file = models.CharField(max_length=191, blank=True, null=True)
    user_id = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'uploads'
