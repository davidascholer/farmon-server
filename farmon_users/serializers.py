from rest_framework import serializers
from .models import FarmonUsersModel

class FarmonUsersSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonUsersModel
        fields = ['id', 'reviews', 'saved_farms', 'messages', 'notifications', 'is_farmer']

class FarmonUsersReviewsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonUsersModel
        fields = ['reviews']

class FarmonUsersSavedFarmsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonUsersModel
        fields = ['saved_farms']

class FarmonUsersMessagesSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonUsersModel
        fields = ['messages']

class FarmonUsersNotificationsSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonUsersModel
        fields = ['notifications']


class FarmoUsersTestSerializer(serializers.ModelSerializer):

    class Meta:
        model = FarmonUsersModel
        fields = ['user']
