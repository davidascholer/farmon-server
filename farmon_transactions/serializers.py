from rest_framework import serializers
from .models import FarmonTransactionsModel

class FarmonTransactionsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonTransactionsModel
        fields = ['id', 'farmon_farm_id', 'farmon_farm_name', 'farmon_client_id', 'farmon_client_email', 'products', 'discount', 'message', 'payment_method', 'date', 'total']


class FarmonTransactionsCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonTransactionsModel
        fields = ['farmon_farm', 'farmon_farm_name', 'farmon_client', 'farmon_client_email', 'products', 'discount', 'message', 'payment_method', 'total']


class FarmonTransactionsTestSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonTransactionsModel
        fields = ['total']
