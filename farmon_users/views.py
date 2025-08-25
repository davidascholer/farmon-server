from rest_framework import status
from rest_framework.routers import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.serializers import ValidationError

from .serializers import FarmonUsersSerializer, FarmonUsersReviewsSerializer, FarmonUsersSavedFarmsSerializer, FarmonUsersMessagesSerializer, FarmonUsersNotificationsSerializer, FarmoUsersTestSerializer
from .models import FarmonUsersModel
from farmon_farms.models import FarmonFarmsModel

import json
from django.utils import timezone

class FarmonUsersViewSet(ModelViewSet):

    serializer_class = FarmonUsersSerializer
    http_method_names = ['get','post', 'patch', 'delete']
    permission_classes = [IsAuthenticated]
    queryset = FarmonUsersModel.objects.all()

    def get_serializer_context(self):
        return {'request': self.request}
    

    @action(detail=False, methods=['get'], serializer_class=FarmonUsersSerializer)
    def get_user_profile(self, request):
        user= self.request.user
        try:
            # If no farm profile for the user is found, create one.
            farm_user, created = FarmonUsersModel.objects.get_or_create(user=user)
            serializer = FarmonUsersSerializer(farm_user)
            
            response_profile = {}
            response_profile['id'] = serializer.data['id']
            response_profile['is_farmer'] = serializer.data['is_farmer']
            response_profile['reviews'] = json.loads(serializer.data['reviews'])
            response_profile['saved_farms'] = serializer.data['saved_farms']
            response_profile['messages'] = json.loads(serializer.data['messages'])
            response_profile['notifications'] = json.loads(serializer.data['notifications'])

            return Response({"message":"Farm user fetched successfully.","profile":response_profile}, status=status.HTTP_200_OK)
        except FarmonUsersModel.DoesNotExist:
            raise ValidationError({"error":'Could not get or create a farmuser.'})


    # reviews type: { "farm_id": "", "review": "": stars: 1 | 2 | 3 | 4 | 5 }
    @action(detail=False, methods=['get','post'], serializer_class=FarmonUsersReviewsSerializer)
    def reviews(self, request):
        # Todo: feature not yet implemented
        pass


    # saved_farmes type: int[]
    @action(detail=False, methods=['get','post', 'delete'], serializer_class=FarmonUsersSavedFarmsSerializer)
    def saved_farms(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
        # Get the farm user object (the 'created' variable needs to be imported for tuple destructuring)
            farm_user, _created = FarmonUsersModel.objects.get_or_create(user=user)
        except:
            return Response({"error": "Farm user not found."}, status=status.HTTP_400_BAD_REQUEST)
                

        if self.request.method == 'GET':
            try:
                # serializer = FarmonUsersSavedFarmsSerializer(farm_user)
                return Response({"saved_farms":farm_user.saved_farms}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not get the notification.'})
        

        if self.request.method == 'POST':
            try:
                # Gather the neccessary variables
                request_farm_id = self.request.data.get('farm_id', None)

                # Validate the request variables
                if request_farm_id is None :
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # # Filter through the saved farms and remove the one with the matching farm id
                farm_user_saved_farms = farm_user.saved_farms
                farm_user_saved_farms.append(request_farm_id)

                # Make sure farm_user_notifications is of type list
                if not isinstance(farm_user_saved_farms, list):
                    raise ValidationError({'error':"Saved farms is not a list."})
                
                farm_user.saved_farms = list(set(farm_user_saved_farms))
                farm_user.save()
                return Response({"saved_farms":farm_user_saved_farms}, status=status.HTTP_201_CREATED)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not add the notification.'})

        if self.request.method == 'DELETE':
            try:
                # Gather the neccessary variables
                request_farm_id = self.request.data.get('farm_id', None)

                # Validate the request variables
                if request_farm_id is None :
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # # Filter through the saved farms and remove the one with the matching farm id
                farm_user_saved_farms = farm_user.saved_farms
                farm_user_saved_farms = list(filter(lambda x: x != request_farm_id, farm_user_saved_farms))

                # Make sure farm_user_notifications is of type list
                if not isinstance(farm_user_saved_farms, list):
                    raise ValidationError({'error':"Saved farms is not a list."})
                
                farm_user.saved_farms = farm_user_saved_farms
                farm_user.save()
                return Response({"saved_farms":farm_user_saved_farms}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the saved farm.'})

        else:
            raise ValidationError({"error":'Method not allowed.'})


    # This action should be preformed by admins and farmers only.
    # notifications type: { "farm_id": "", "message": "", is_read: bolean, creation_date: string }
    @action(detail=False, methods=['get','patch','post','delete'], serializer_class=FarmonUsersNotificationsSerializer)
    def notifications(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
        # Get the farm user object (the 'created' variable needs to be imported for tuple destructuring)
            farm_user, _created = FarmonUsersModel.objects.get_or_create(user=user)
        except:
            return Response({"error": "Farm user not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        
        # Deserialize the notifications
        try:
            farm_user_notifications = json.loads(farm_user.notifications)
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"Farm products JSON is invalid."})
        
        if self.request.method == 'GET':
            try:
                # serializer = FarmonUsersSerializer(farm_user)
                return Response({"notifications":farm_user_notifications}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not get the notification.'})
        
        
        elif self.request.method == 'POST':
            try:
                # Gather the neccessary variables
                request_farm_id = self.request.data.get('farm_id', None)
                request_message = self.request.data.get('message', None)
                request_is_read = self.request.data.get('is_read', None)
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_farm_id is None or request_message is None or request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)


                # Create the notification object
                notification_to_save = {}
                notification_to_save['farm_id'] = request_farm_id
                notification_to_save['message'] = request_message
                notification_to_save['is_read'] = False
                notification_to_save['creation_date'] = request_creation_date

                farm_user_notifications.append(notification_to_save)
                farm_user.notifications = json.dumps(farm_user_notifications)
                farm_user.save()

                return Response({"notifications":farm_user_notifications}, status=status.HTTP_201_CREATED)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not send a message.'})
        
        elif self.request.method == 'PATCH':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the notifications and change the is_read value
                farm_user_notifications = list(map(lambda x: {**x, 'is_read': True} if x['creation_date'] == request_creation_date else x, farm_user_notifications))      

                farm_user.notifications = json.dumps(farm_user_notifications)
                farm_user.save()
                return Response({"notifications":farm_user_notifications}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the notification.'})

        elif self.request.method == 'DELETE':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the notifications and remove the one with the matching creation date
                farm_user_notifications = list(filter(lambda x: x['creation_date'] != request_creation_date, farm_user_notifications))
            
                farm_user.notifications = json.dumps(farm_user_notifications)
                farm_user.save()
                return Response({"notifications":farm_user_notifications}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the notification.'})

        else:
            raise ValidationError({"error":'Method not allowed.'})


    # request type: { "farm_id": number, "message": "" }
    # message type: { "to_id": number, "from_id": number, "message": "": is_read: bolean, "creation_date": "string" }
    # messages can only be sent from users to farms, farms to users
    @action(detail=False, methods=['get', 'post','patch', 'delete'], serializer_class=FarmonUsersMessagesSerializer)
    def messages(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
        # Get the farm user object (the 'created' variable needs to be imported for tuple destructuring)
            farm_user, _created = FarmonUsersModel.objects.get_or_create(user=user)
        except:
            return Response({"error": "Farm user not found."}, status=status.HTTP_400_BAD_REQUEST)
                
        # Deserialize the user messages
        try:
            farm_user_messages = json.loads(farm_user.messages)
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"User Farms JSON is invalid."})
        
        # Make sure farm messages are of type list
        if not isinstance(farm_user_messages, list):
            raise ValidationError({'error':"Farm user messages is not a list."})

        if self.request.method == 'GET':
            try:
                # serializer = FarmonUsersSerializer(farm_user)
                return Response({"messages":farm_user_messages}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not get the user messages.'})
        

        if self.request.method == 'POST':
            try:
                # Gather the neccessary variables
                request_farm_id = self.request.data.get('farm_id', None)
                request_message = self.request.data.get('message', None)

                # Validate the request variables
                if request_farm_id is None or request_message is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                try:
                # Get the farm object
                    farm = FarmonFarmsModel.objects.get(id=request_farm_id)
                except:
                    return Response({"error": "Farm not found."}, status=status.HTTP_400_BAD_REQUEST)

                # Deserialize the farm messages
                try:
                    farm_messages = json.loads(farm.messages)
                except json.JSONDecodeError:
                    # Handle the case where the JSON is invalid
                    raise ValidationError({'error':"Farms JSON is invalid."})
        
                # Make sure farm messages are of type list
                if not isinstance(farm_messages, list):
                    raise ValidationError({'error':"Farm messages is not a list."})

                # # Filter through the notifications to see if the notification already exists
                # for notification in notifications:
                #     if notification['sender_id'] == request_sender_id and notification['message'] == request_message:
                #         return Response({"error": "Notification already exists."}, status=status.HTTP_400_BAD_REQUEST)

                # Create the notification object
                message_to_send = {}
                message_to_send['to_id'] = request_farm_id
                message_to_send['from_id'] = farm_user.id
                message_to_send['message'] = request_message
                message_to_send['is_read'] = False
                message_to_send['creation_date'] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")

                # Add the messages to the user and the farms
                try:
                    farm_messages.append(message_to_send)
                    farm.messages = json.dumps(farm_messages)
                    farm.save()
                except Exception as e:
                    raise ValidationError({'error':"Could not add the message to the farm."})
                try:
                    farm_user_messages.append(message_to_send)
                    farm_user.messages = json.dumps(farm_user_messages)
                    farm_user.save()
                except Exception as e:
                    raise ValidationError({'error':"Could not add the message to the user."})
                
                return Response({"messages":farm_user_messages}, status=status.HTTP_201_CREATED)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not send a message.'})

        if self.request.method == 'PATCH':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the notifications and change the is_read value
                farm_user_messages = list(map(lambda x: {**x, 'is_read': True} if x['creation_date'] == request_creation_date else x, farm_user_messages))      
                    
                farm_user.messages = json.dumps(farm_user_messages)
                farm_user.save()
                return Response({"messages":farm_user_messages}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the message.'})
        
        if self.request.method == 'DELETE':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)

                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the messages and remove the one with the matching creation date
                farm_user_messages = list(filter(lambda x: x['creation_date'] != request_creation_date, farm_user_messages))
                    
                farm_user.messages = json.dumps(farm_user_messages)
                farm_user.save()
                return Response({"messages":farm_user_messages}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the message.'})

        else:
            raise ValidationError({"error":'Method not allowed.'})
    
    
    @action(detail=False, methods=['post'], serializer_class=FarmonUsersMessagesSerializer)
    def clear_messages(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
        # Get the farm user object (the 'created' variable needs to be imported for tuple destructuring)
            farm_user, _created = FarmonUsersModel.objects.get_or_create(user=user)
        except:
            return Response({"error": "Farm user not found."}, status=status.HTTP_400_BAD_REQUEST)
                        
        # Save the farm messages to an empty array
        try:
            farm_user.messages = json.dumps([])
            farm_user.save()
            return Response({"messages":[]},status=status.HTTP_200_OK)
        except Exception as e:
            print("error",e)
            raise ValidationError({'error':"Could not emptry the messages to the farm."})

    
    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def test(self, request):
        return Response(status=status.HTTP_200_OK)

