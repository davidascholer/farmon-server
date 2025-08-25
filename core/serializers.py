from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserMFAKey, CustomUser
from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer, UserSerializer as BaseUserSerializer
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer as BaseTokenObtainPairSerializer
from django.contrib.auth.hashers import check_password
from utils import get_username
from rest_framework.exceptions import APIException
from rest_framework import status

class UserSerializer(BaseUserSerializer):
    class Meta(BaseUserSerializer.Meta):
        fields = ['id','email','first_name','last_name','phone','address','birth_date','profile_picture_url','last_visit','date_joined','settings','notifications','saved_items']
        read_only_fields = (['id','email', 'last_visit','date_joined'])
    

class UserCreateSerializer(BaseUserCreateSerializer):
    password2 = serializers.CharField(style={'input_type': 'password'}, write_only=True)

    class Meta(BaseUserCreateSerializer.Meta):
        fields = ['email','domain','password','password2']
        extra_kwargs = {
            'password': {'write_only': True}
        }
    
    def validate(self, attrs):

        # Add username to attrs
        email=attrs.get('email')
        domain=attrs.get('domain')
        attrs['username'] = get_username(email,domain)

        # Check if passwords match
        password=attrs.get('password')
        password2=attrs.pop('password2')
        if password != password2:
            raise serializers.ValidationError({"error":"Passwords do not match."})
        
        # Check if user already exists
        user_exists = CustomUser.objects.filter(username=attrs['username']).exists()

        # Throw and error if the user does not exist
        if user_exists:
            raise serializers.ValidationError(
                    f"A user with the username '{attrs['username']}' already exist."
                )

        return super().validate(attrs)
    
    # def save(self, *args, **kwargs):
    #         self.username = self.validated_data.get('username')
    #         self.is_active = False
    #         super().save(*args, **kwargs)
    
class UserUpdateSerializer(BaseUserSerializer):
    class Meta:
        model = get_user_model()
        fields = ['first_name','last_name','phone','address','birth_date','profile_picture_url','settings']

class ValidationError403(APIException):
    status_code = status.HTTP_403_FORBIDDEN

class TokenObtainPairSerializer(BaseTokenObtainPairSerializer):
    email = serializers.EmailField(max_length=100)
    domain = serializers.CharField(max_length=30)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Remove the 'username' field from the serializer
        self.fields.pop('username')

    class Meta:
        fields = ('email', 'domain', 'password')

    def validate(self, attrs):
        try:
            username = get_username(attrs['email'],attrs['domain'])
            attrs['username'] = username
            model = get_user_model()
            if not model:
                # Returns a 400 response.
                raise serializers.ValidationError({"error":"Invalid user."})
            user = model.objects.get(username=username)
            password_valid = check_password(attrs.get('password'), user.password)
            if not password_valid:
                # Returns a 400 response.
                raise serializers.ValidationError({"error":"Incorrect password."})
            if not user.is_active:
                raise ValidationError403({"error":"User is not active."})
        except model.DoesNotExist:
            raise serializers.ValidationError({"error":"User does not exist."})

        return super().validate(attrs)

class UserActivateSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ['email','password','domain']

class UserActivateWhitelistSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ['email','domain']

class UserDeactivateSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ['password']

class MFACreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserMFAKey
        fields = ('key','code','username','created_at')
        read_only_fields = (['key','code','created_at'])

class MFASerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=100)
    domain = serializers.CharField(max_length=30)

    class Meta:
        fields = ('email', 'domain')

class EmailSerializer(serializers.Serializer):
    msg = serializers.CharField(max_length=2000)

    class Meta:
        fields = ('msg')

class MFAActivateSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=30)

    class Meta:
        fields = ('token')

class MFAResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=100)
    domain = serializers.CharField(max_length=30)
    code = serializers.CharField(min_length=6, max_length=6)
    password = serializers.CharField(style={'input_type': 'password'}, write_only=True)

    class Meta:
        fields = ('email', 'domain', 'code', 'password')
