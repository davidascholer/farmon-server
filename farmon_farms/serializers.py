from rest_framework import serializers
from .models import FarmonFarmsModel

class FarmonFarmsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['id','name', 'farm_type', 'payment_methods', 'products', 'location', 'hours', 'payment_code', 'phone', 'description', 'notifications', 'messages', 'reviews', 'discounts']

class FarmonFarmsClientSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['id','name', 'farm_type', 'products', 'location', 'hours', 'description', 'payment_methods', 'phone']
        read_only_fields = ['id','farm_type', 'products', 'location', 'hours', 'description', 'payment_methods', 'phone']

class FarmonCreateFarmSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['name', 'farm_type', 'phone', 'location', 'hours', 'description', 'products', 'payment_methods', 'payment_code']

class FarmonFarmsNameSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['name']

class FarmonFarmsTypeSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['farm_type']

class FarmonFarmsProductsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['products']

class FarmonFarmsLocationSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['location']

class FarmonFarmsHoursSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['hours']

class FarmonFarmsDescriptionSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['description']

class FarmonFarmsNotificationsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['notifications']

class FarmonMessagesSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['messages']

class FarmonFarmsPaymentMethodsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['payment_methods']

class FarmonFarmsPhoneSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['phone']

class FarmonFarmsDiscountsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['discounts']

class FarmonFarmsPaymentCodeSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['payment_code']

class FarmonFarmsTestSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonFarmsModel
        fields = ['id']
