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
    address = models.CharField(max_length=1024, blank=True, null=True)
    city = models.CharField(max_length=191, blank=True, null=True)
    departament = models.CharField(max_length=191, blank=True, null=True)
    place = models.ForeignKey('GeneralParameters', models.DO_NOTHING, blank=True, null=True)
    neighborhood = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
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
    tipo_acuerdo = models.PositiveBigIntegerField()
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
    completed_name = models.CharField(max_length=191, blank=True, null=True)
    identification = models.CharField(max_length=191, blank=True, null=True)
    data3 = models.CharField(max_length=191, blank=True, null=True)
    data4 = models.CharField(max_length=191, blank=True, null=True)
    data9 = models.CharField(max_length=191, blank=True, null=True)
    data10 = models.CharField(max_length=191, blank=True, null=True)
    load_type = models.ForeignKey('GeneralParameters', models.DO_NOTHING, db_column='load_type', blank=True, null=True)
    state = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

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
    code = models.CharField(max_length=191)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    user_creation = models.CharField(max_length=191, blank=True, null=True)
    start_date = models.DateField()
    end_date = models.DateField()
    priority = models.CharField(max_length=191)
    cycle = models.IntegerField()
    base_cycle = models.CharField(max_length=191, blank=True, null=True)
    base = models.CharField(max_length=191, blank=True, null=True)
    campaign = models.CharField(max_length=191, blank=True, null=True)
    current_order_value = models.FloatField()
    expiration_date = models.DateField()
    payment_method = models.CharField(max_length=191, blank=True, null=True)
    structure = models.CharField(max_length=191, blank=True, null=True)
    decos = models.CharField(max_length=191, blank=True, null=True)
    order_invoicing_cycle = models.DateField()
    month_campaign = models.IntegerField(blank=True, null=True)
    pay_date = models.DateField(blank=True, null=True)
    risk = models.CharField(max_length=191, blank=True, null=True)
    mora_days = models.IntegerField()
    depot = models.CharField(max_length=191, blank=True, null=True)
    tec = models.CharField(max_length=191, blank=True, null=True)
    business_situation = models.CharField(max_length=191, blank=True, null=True)
    commercial_model_description = models.CharField(max_length=191, blank=True, null=True)
    data5 = models.CharField(max_length=191, blank=True, null=True)
    data6 = models.CharField(max_length=191, blank=True, null=True)
    data7 = models.CharField(max_length=191, blank=True, null=True)
    data8 = models.CharField(max_length=191, blank=True, null=True)
    load_type = models.ForeignKey('GeneralParameters', models.DO_NOTHING, db_column='load_type', blank=True, null=True)
    effective_date = models.DateTimeField()
    state = models.CharField(max_length=191)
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
    massive_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='massive_type')
    message = models.CharField(max_length=191, blank=True, null=True)
    file = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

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

    class Meta:
        managed = False
        db_table = 'management'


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
    type_visual_group = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='type_visual_group', blank=True, null=True, related_name='type_visual_group')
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
    agreement = models.ForeignKey(Agreements, models.DO_NOTHING, blank=True, null=True)
    due = models.ForeignKey(Dues, models.DO_NOTHING, blank=True, null=True)
    payment_amount = models.FloatField()
    payment_date = models.DateField()
    managment_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    source = models.CharField(max_length=191)
    state = models.CharField(max_length=191)
    cycle_id = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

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
    phone = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    telephone_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True, related_name='telephone_type')
    city_id = models.IntegerField(blank=True, null=True)
    place = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    due = models.ForeignKey(Dues, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'phones'


class ReasonsNotPays(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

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
    state = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'upload_types'


class Uploads(models.Model):
    id = models.BigAutoField(primary_key=True)
    upload_type = models.ForeignKey(UploadTypes, models.DO_NOTHING, blank=True, null=True)
    user = models.CharField(max_length=191)
    administrative_file = models.CharField(max_length=191)
    prelegal_file = models.CharField(max_length=191)
    observations = models.CharField(max_length=255)
    reg_act = models.IntegerField(blank=True, null=True)
    visibility = models.IntegerField()
    visibility_error = models.IntegerField(blank=True, null=True)
    file_errors = models.CharField(max_length=191, blank=True, null=True)
    state = models.CharField(max_length=10)
    type = models.CharField(max_length=1)
    fecha_vigencia = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'uploads'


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
