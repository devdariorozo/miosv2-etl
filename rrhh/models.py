from django.db import models

# Create your models here.
class Cities(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    key = models.CharField(unique=True, max_length=255)

    class Meta:
        managed = False
        db_table = 'cities'

