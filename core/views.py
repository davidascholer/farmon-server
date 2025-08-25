# These views are in addition to the built in Djosr views.
import json
import os
import sys
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail

from rest_framework.routers import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated, AllowAny
from rest_framework import status
from rest_framework.serializers import ValidationError

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password

from .models import CustomUser, UserMFAKey
from .utils import send_email, create_mfa
from utils import get_username
from .serializers import EmailSerializer, UserActivateWhitelistSerializer, UserUpdateSerializer, MFASerializer, MFAActivateSerializer, MFAResetPasswordSerializer, UserSerializer, UserDeactivateSerializer

class ProfileViewSet(ModelViewSet):

    serializer_class = UserSerializer
    http_method_names = ['get', 'post', 'patch']
    permission_classes = [IsAdminUser]
    queryset = CustomUser.objects.all()
        
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], serializer_class=MFAActivateSerializer)
    def activate_user(self, request):
        
        # Test the signature to make sure it is valid
        interface_set = set(['token'])
        data_set = set(request.data.keys())
        if not interface_set <= data_set:
            raise ValidationError('Invalid request signature.')
        
        key = request.data.get('token')
        
        # Find the object from the given key
        mfa_model = UserMFAKey
        try:
            mfa = mfa_model.objects.get(key=key)
        except mfa_model.DoesNotExist:
            raise ValidationError('Token does not exist.')
        
        # If the object is more than 15 minutes old, return an error
        if mfa.created_at < timezone.now() - timedelta(minutes=15):
            raise ValidationError('Token is expired.')

        # If key exists and is valid, get the user model from the username
        user_model = get_user_model()
        try:
            username = mfa.username
            user = user_model.objects.get(username=username)
        except user_model.DoesNotExist:
            raise ValidationError('User does not exist.')
        
        # If it matches, set the user to active for the user model
        user.is_active = True
        user.save()

        return Response({"message":"User is now active."}, status=status.HTTP_200_OK)

    @action(methods=["post"], detail=False, permission_classes=[AllowAny], serializer_class=UserActivateWhitelistSerializer)
    def activate_user_whitelist(self, request):

        source_domain = request.data.get('domain')
        email= request.data.get('email')
        username = get_username(email, source_domain)
        activation_whitelist = os.environ.get('ACTIVATION_WHITELIST')
        if not source_domain in activation_whitelist:
            return Response({"message":"Source domain not accepted."}, status=status.HTTP_400_BAD_REQUEST)
        model = get_user_model()
        try:
            user = model.objects.get(username=username)
        except model.DoesNotExist:
            return Response({"message":"User does not exist."}, status=status.HTTP_404_NOT_FOUND)
        user.is_active = True
        user.save()
        return Response({"message":"User has been activated."}, status=status.HTTP_200_OK) 

    @action(methods=["post"], detail=False, permission_classes=[IsAuthenticated], serializer_class=UserDeactivateSerializer)
    def deactivate_user(self, request):
        user_id= request.user.id
        model = get_user_model()
        user = model.objects.get(id=user_id)
        user_password = user.password
        request_password = request.data.get('password')
        if not check_password(request_password, user_password):
            return Response({"message":"Password is incorrect"}, status=status.HTTP_400_BAD_REQUEST)  
        user.is_active = False
        user.save()
        return Response({"message":"User has been deactivated."}, status=status.HTTP_200_OK) 
    

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated], serializer_class=UserSerializer)
    def get_user(self, request):
        try:
            user_id= request.user.id
            model = get_user_model()
            user = model.objects.get(id=user_id)
            user.last_visit = timezone.now()
            user.save()
            
            serializer = UserSerializer(user)
            return_user = {}
            return_user['id'] = serializer.data.get('id')
            return_user['email'] = serializer.data.get('email')
            return_user['first_name'] = serializer.data.get('first_name') or ""
            return_user['last_name'] = serializer.data.get('last_name') or ""
            return_user['phone'] = serializer.data.get('phone') or ""
            return_user['address'] = serializer.data.get('address') or ""
            return_user['birth_date'] = serializer.data.get('birth_date') or ""
            return_user['profile_picture_url'] = serializer.data.get('profile_picture_url') or ""
            return_user['last_visit'] = serializer.data.get('last_visit') or ""
            return_user['date_joined'] = serializer.data.get('date_joined') or ""
            return_user['saved_items'] = serializer.data.get('saved_items') or []
            try:
                return_user['settings'] = json.loads(serializer.data.get('settings')) or {}
                return_user['notifications'] = json.loads(serializer.data.get('notifications')) or []
            except json.JSONDecodeError as e:
                print(f"Error decoding JSON: {e}")


            return Response({"message":"User information success.","user":return_user}, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({"message":f"Bad Request: {e}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated], serializer_class=UserUpdateSerializer)
    def update_user(self, request):
        user_id= request.user.id
        model = get_user_model()
        user = model.objects.get(id=user_id)
        if(request.data.get('first_name')):
            user.first_name = request.data.get('first_name')
        if(request.data.get('last_name')):
            user.last_name = request.data.get('last_name')
        if(request.data.get('phone')):
            user.phone = request.data.get('phone')
        if(request.data.get('address')):
            user.address = request.data.get('address')
        if(request.data.get('birth_date')):
            user.birth_date = request.data.get('birth_date')
        if(request.data.get('profile_picture_url')):
            user.profile_picture_url = request.data.get('profile_picture_url')
        user.save()
        serializer = UserSerializer(user)
        return Response({"message":"User has been updated.","user":serializer.data}, status=status.HTTP_200_OK)


    @action(detail=False, methods=['post'], permission_classes=[AllowAny], serializer_class=MFAResetPasswordSerializer)
    def reset_password(self, request):
        
        # Test the signature to make sure it is valid
        interface_set = set(['code', 'email', 'domain', 'password'])
        data_set = set(request.data.keys())
        if data_set != interface_set:
            raise ValidationError('Invalid request signature.')

        code = request.data.get('code')
        email = request.data.get('email')
        domain = request.data.get('domain')
        username = get_username(email,domain)
        password = request.data.get('password')
        
        # Find the object from the given key
        mfa_model = UserMFAKey
        try:
            mfa = mfa_model.objects.get(username=username)
        except mfa_model.DoesNotExist:
            raise ValidationError('User does not exist.')

        # Return an error if the code and email don't match
        if mfa.username != username or mfa.code != code:
            raise ValidationError('Code does not match email.')

        # If the object is more than 15 minutes old, return an error
        if mfa.created_at < timezone.now() - timedelta(minutes=15):
            raise ValidationError('Key is expired.')

        # If it exists, get the user model from the email
        user_model = get_user_model()
        try:
            user = user_model.objects.get(username=mfa.username)
        except user_model.DoesNotExist:
            raise ValidationError('User does not exist.')

        # Set the password for the user model
        user.set_password(password)
        user.save()

        return Response({"message":"Password reset successfully."}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated], serializer_class=UserSerializer)
    def user_settings(self, request):
        user_id= request.user.id
        model = get_user_model()
        user = model.objects.get(id=user_id)

        if request.method == 'POST':
            user = self.request.user

            request_theme = self.request.data.get('theme', None)
            # validate the settings
            if request_theme is None:
                raise ValidationError({"error":'Settings is required.'})

            # Create a new farm for the user
            return_settings = {}
            return_settings['theme'] = request_theme

            user.settings = json.dumps(return_settings)
            user.save()
            return Response({"message":"User settings updated successfully.","settings":return_settings}, status=status.HTTP_200_OK)

        else:
            # return the settings object from the user
            raise ValidationError({"error",'Invalid request signature.'})
        

    @action(detail=False, methods=['get','patch','post','delete'],permission_classes=[IsAuthenticated])
    def notifications(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get the current user notifications
        try:
            user_notifications = json.loads(user.notifications)
        except json.JSONDecodeError:
            raise ValidationError({'error':"User notification JSON is invalid."})
        
        if not isinstance(user_notifications, list):
            raise ValidationError({'error':"Farm notifications are not a list."})
        
        
        if self.request.method == 'GET':
            return Response({"notifications":user_notifications}, status=status.HTTP_200_OK)
        
        elif self.request.method == 'POST':
            try:
                # Gather the neccessary variables
                request_message = self.request.data.get('message', None)

                # Validate the request variables
                if request_message is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)


                # Create the notification object
                notification_to_save = {}
                notification_to_save['message'] = request_message
                notification_to_save['is_read'] = False
                notification_to_save['creation_date'] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")


                user_notifications.append(notification_to_save)
                user.notifications = json.dumps(user_notifications)
                user.save()

                return Response({"notifications":user_notifications}, status=status.HTTP_201_CREATED)
            except Exception as e:
                raise ValidationError({"error":'Could not save the notification.'})
        
        elif self.request.method == 'PATCH':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the notifications and change the is_read value to true
                user_notifications = list(map(lambda x: {**x, 'is_read': True} if x['creation_date'] == request_creation_date else x, user_notifications))      

                user.notifications = json.dumps(user_notifications)
                user.save()
                return Response({"notifications":user_notifications}, status=status.HTTP_200_OK)
            
            except Exception as e:
                raise ValidationError({"error":'Could not update the notification.'})

        elif self.request.method == 'DELETE':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the notifications and remove the one with the matching creation date
                user_notifications = list(filter(lambda x: x['creation_date'] != request_creation_date, user_notifications))
            
                user.notifications = json.dumps(user_notifications)
                user.save()
                return Response({"notifications":user_notifications}, status=status.HTTP_200_OK)
            
            except Exception as e:
                raise ValidationError({"error":'Could not delete the notification.'})

        else:
            raise ValidationError({"error":'Method not allowed.'})


    @action(detail=False, methods=['get','post'], permission_classes=[IsAuthenticated])
    def saved_items(self, request):

        # Get the farm from the user
        user = self.request.user
        
        if request.method == 'GET':
            return Response({"payment_methods":user.saved_items}, status=status.HTTP_200_OK)

        elif request.method == 'POST':

            # Gather the neccessary variables and validate
            saved_items = self.request.data.get('saved_items', None)
            if saved_items is None:
                raise ValidationError({"error":'saved_items is required.'})
            if not (isinstance(saved_items, list)):
                raise ValidationError({"error":'saved_items must be a list of strings'})
            
            # Update the products
            user.saved_items = saved_items
            user.save()
            return Response({"message":"Saved items updated successfully.","saved_items":saved_items}, status=status.HTTP_200_OK)
        
        else:
            raise ValidationError({"error":'Method not allowed.'})


class MFAViewSet(ModelViewSet):

    serializer_class = MFASerializer
    http_method_names = ['post']
    permission_classes = [IsAdminUser]
    queryset = UserMFAKey.objects.all()

    
    def get_serializer_context(self):
        return {'request': self.request}
    

    @action(detail=False, methods=['post'], permission_classes=[AllowAny])
    def send_mfa_code(self, request, *args, **kwargs):
        
        try:
            # Get the data from the request
            request_data=request.data
            serializer = MFASerializer(data=request_data)
            serializer.is_valid(raise_exception=True)
            serializer.validated_data
            email = request_data.get('email')
            domain_name = request_data.get('domain')
            username = get_username(email, domain_name)
            
            # Create the MFA 
            mfa_response = create_mfa(self, username)
            data = mfa_response.get("data")
            
            # Send the email
            code = data.get('code')
            host_with_protocol = request.build_absolute_uri('/')
            
            send_email(email, domain_name, host_with_protocol, "Your Single Use Code:", f"{code}", "", "")
            
            return Response({"message":"Email sent."}, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({"message":f"Bad Request: {e}"}, status=status.HTTP_400_BAD_REQUEST)
    

    @action(detail=False, methods=['post'], permission_classes=[AllowAny])
    def send_mfa_token(self, request):

        try:
            # Get the data from the request
            request_data=request.data
            serializer = MFASerializer(data=request_data)
            serializer.is_valid(raise_exception=True)
            serializer.validated_data
            email = request_data.get('email')
            domain_name = request_data.get('domain')
            username = get_username(email, domain_name)
            # Create the MFA 
            mfa_response = create_mfa(self, username)
            data = mfa_response.get("data")
            
            # Send the email
            key = data.get('key')
            host_with_protocol = request.build_absolute_uri('/')
            front_end_url = settings.CLIENT_VERIFY_URL
            send_email(email, domain_name, host_with_protocol, "Email Confirmation","", front_end_url+"/"+key+"/", "Click Here To Confirm Your Email")
            return Response({"message":"Email sent."}, status=status.HTTP_200_OK)
        
        except Exception as e:
            print("Error in send_mfa_token:", e, file=sys.stderr)
            return Response({"message":f"Bad Request: {e}"}, status=status.HTTP_400_BAD_REQUEST)

class EmailViewSet(ModelViewSet):

    serializer_class = EmailSerializer
    http_method_names = ['post']
    permission_classes = [IsAdminUser]

    
    def get_serializer_context(self):
        return {'request': self.request}

    @action(detail=False, methods=['post'], permission_classes=[AllowAny])
    def email_me(self, request):
        
        request_data=request.data
        serializer = EmailSerializer(data=request_data)
        if not serializer.is_valid():
            print("Email serializer is not valid:", serializer.errors)
            raise ValidationError(serializer.errors)
        serializer.is_valid(raise_exception=True)
        serializer.validated_data
        msg = request_data.get('msg')
    
        try:
            send_mail(
                "Message From DavidScholer.com",
                msg,
                "mailer_daemon@davidscholer.com",
                ["davidascholer@gmail.com"],
                fail_silently=False,
            )
            return Response({"message":"Email sent."}, status=status.HTTP_200_OK)

        except Exception as e: 
            print(f"Failed to send email: {e}")
            raise ValidationError({"error":"Could not send email"})
