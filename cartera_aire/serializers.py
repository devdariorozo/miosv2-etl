from rest_framework import serializers
from cartera_aire.models import Clients

class AsignacionModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clients
        fields = '__all__'