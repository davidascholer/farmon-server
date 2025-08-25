from rest_framework import status
from rest_framework.routers import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.serializers import ValidationError

import json
import os
import traceback, sys
from django.utils import timezone

from .serializers import FarmonFarmsSerializer, FarmonFarmsClientSerializer, FarmonCreateFarmSerializer, FarmonMessagesSerializer, FarmonFarmsNameSerializer, FarmonFarmsPaymentMethodsSerializer, FarmonFarmsTestSerializer
from .models import FarmonFarmsModel
from farmon_users.models import FarmonUsersModel
from core.models import CustomUser

class FarmonFarmsViewSet(ModelViewSet):

    serializer_class = FarmonFarmsClientSerializer
    http_method_names = ['get','post', 'patch','delete']
    permission_classes = [IsAuthenticated]
    queryset = FarmonFarmsModel.objects.all()

    def get_serializer_context(self):
        return {'request': self.request}
    
    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def farms(self, request):
        farms = FarmonFarmsModel.objects.all()
        serializer = FarmonFarmsClientSerializer(farms, many=True)

        # Format the response to match the expected output
        formatted_response = []
        for farm in serializer.data:

            formatted_farm = {
                "id":farm["id"],
                "name":farm["name"],
                "farm_type":farm["farm_type"],
                "payment_methods":farm["payment_methods"],
                "products":json.loads(farm["products"]),
                "location":json.loads(farm["location"]),
                "hours":json.loads(farm["hours"]),
                "phone":farm["phone"],
                "description":farm["description"],
            } 

            formatted_response.append(formatted_farm)

        return Response({"farms":formatted_response}, status=status.HTTP_200_OK)

    
    @action(detail=False, methods=['post'], permission_classes=[AllowAny])
    def get_farm_by_id(self, request):
        if self.request.method == 'POST':
            try:
                request_farm_id = self.request.data.get('farm_id', None)
            except Exception as e:
                raise ValidationError({"error":'A farm id is required.'})

            try:
                # Find the farm
                farm = FarmonFarmsModel.objects.get(id=request_farm_id)

                # validate the name
                if request_farm_id is None:
                    raise ValidationError({"error":f'A farm with farm id {request_farm_id} could not be found.'})
                serializer = FarmonFarmsSerializer(farm)
                
                formatted_response = {
                    "id":serializer.data["id"],
                    "name":serializer.data["name"],
                    "farm_type":serializer.data["farm_type"],
                    "payment_methods":serializer.data["payment_methods"],
                    "products":json.loads(serializer.data["products"]),
                    "location":json.loads(serializer.data["location"]),
                    "hours":json.loads(serializer.data["hours"]),
                    "payment_code":serializer.data["payment_code"],
                    "phone":serializer.data["phone"],
                    "description":serializer.data["description"],
                    "notifications":json.loads(serializer.data["notifications"]),
                    "messages":json.loads(serializer.data["messages"]),
                    # "reviews":serializer.data["reviews"], # not implemented yet
                    "discounts":json.loads(serializer.data["discounts"])
                }
                return Response({"farm":formatted_response}, status=status.HTTP_200_OK)
            except Exception as e:
                raise ValidationError({"error":f'An error occurred fetching the data with id {request_farm_id}.'})
        else:
            raise ValidationError({"error":'Method not allowed.'})
        

    @action(detail=False, methods=['get','post'], permission_classes=[IsAuthenticated])
    def farm_user_farm(self, request):
        if self.request.method == 'GET':
            user = self.request.user
            try:
                user_farm = FarmonFarmsModel.objects.get(user=user)
                serializer = FarmonFarmsSerializer(user_farm)
                
                formatted_response = {
                    "id":serializer.data["id"],
                    "name":serializer.data["name"],
                    "farm_type":serializer.data["farm_type"],
                    "payment_methods":serializer.data["payment_methods"],
                    "products":json.loads(serializer.data["products"]),
                    "location":json.loads(serializer.data["location"]),
                    "hours":json.loads(serializer.data["hours"]),
                    "payment_code":serializer.data["payment_code"],
                    "phone":serializer.data["phone"],
                    "description":serializer.data["description"],
                    "notifications":json.loads(serializer.data["notifications"]),
                    "messages":json.loads(serializer.data["messages"]),
                    # "reviews":serializer.data["reviews"], # not implemented yet
                    "discounts":json.loads(serializer.data["discounts"])
                }
                return Response({"farm":formatted_response}, status=status.HTTP_200_OK)
            except FarmonFarmsModel.DoesNotExist:
                return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
            
        elif self.request.method == 'POST':
            try:
                user = self.request.user

                try:
                    farm_user, _created = FarmonUsersModel.objects.get_or_create(user=user)
                except FarmonUsersModel.DoesNotExist:
                    raise ValidationError({"error":'Could not create farmon profile for user.'})

                # Check if the user already has a farm
                user_farm = FarmonFarmsModel.objects.filter(user=user)
                # Check that the user_farm exists, if it does return it instead of creating a new one
                if user_farm.exists():
                    return Response({"message":"User already owns a farm."}, status=status.HTTP_400_BAD_REQUEST)
                
                # Make sure the input objects match the expected signatures
                ## Gather the neccessary variables
                request_name = self.request.data.get('name', None)
                request_farm_type = self.request.data.get('farm_type', None)
                request_phone = self.request.data.get('phone', None)
                request_location = self.request.data.get('location', None)
                request_hours = self.request.data.get('hours', '')
                request_description = self.request.data.get('description', None)
                request_products = self.request.data.get('products', None)
                request_payment_methods = self.request.data.get('payment_methods', None)
                request_payment_code = self.request.data.get('payment_code', None)

                # validate the name
                if request_name is None:
                    raise ValidationError({"error":'Farm name is required.'})
                if not isinstance(request_name, str):
                    raise ValidationError({"error":'Farm name must be a string.'})
                if len(request_name) > 100:
                    raise ValidationError({"error":'Farm name must be less than 100 characters.'})
                # validate the farm_type
                if request_farm_type is None:
                    raise ValidationError({"error":'Farm type is required.'})
                if not isinstance(request_farm_type, int):
                    raise ValidationError({"error":'Farm type must be an integer.'})
                if request_farm_type < -1 or request_farm_type > 3:
                    raise ValidationError({"error":'Farm type must be between -1 and 3.'})
                # validate the phone
                if request_phone is None:
                    request_phone = ''
                # validate the location
                if request_location is None:
                    raise ValidationError({"error":'Location is required.'})
                if not isinstance(request_location, dict):
                    raise ValidationError({"error":'Location must be a dictionary.'})
                if len(request_location) == 0:
                    raise ValidationError({"error":'Location must not be empty.'})
                ## verify the location matches the expected signature { address: string, coordinates: { lat: number, lng: number } }
                if 'address' not in request_location:
                    raise ValidationError({"error":'Location must contain an address.'})
                if 'coordinates' not in request_location:
                    raise ValidationError({"error":'Location must contain coordinates.'})
                if 'lat' not in request_location['coordinates']:
                    raise ValidationError({"error":'Location coordinates must contain a latitude.'})
                if 'lng' not in request_location['coordinates']:
                    raise ValidationError({"error":'Location coordinates must contain a longitude.'})
                if not isinstance(request_location['coordinates']['lat'], float):
                    raise ValidationError({"error":'Location latitude must be a float.'})
                if not isinstance(request_location['coordinates']['lng'], float):
                    raise ValidationError({"error":'Location longitude must be a float.'})
                # validate the hours
                if request_hours is None:
                    request_hours = {}
                if not isinstance(request_hours, dict):
                    raise ValidationError({"error":'Hours must be a dictionary.'})
                if len(request_hours) == 0:
                    raise ValidationError({"error":'Hours must not be empty.'})
                 ## verify the hours matches the expected signature { monday: { open: string; close: string; } tuesday: { open: string; close: string; } wednesday: { open: string; close: string; } thursday: { open: string; close: string; } friday: { open: string; close: string; } saturday: { open: string; close: string; } sunday: { open: string; close: string; } }
                if 'monday' in request_hours:
                    if 'open' not in request_hours['monday']:
                        raise ValidationError({"error":'Monday hours must contain an open time.'})
                    if 'close' not in request_hours['monday']:
                        raise ValidationError({"error":'Monday hours must contain a close time.'})
                if 'tuesday' in request_hours:
                    if 'open' not in request_hours['tuesday']:
                        raise ValidationError({"error":'Tuesday hours must contain an open time.'})
                    if 'close' not in request_hours['tuesday']:
                        raise ValidationError({"error":'Tuesday hours must contain a close time.'})
                if 'wednesday' in request_hours:
                    if 'open' not in request_hours['wednesday']:
                        raise ValidationError({"error":'Wednesday hours must contain an open time.'})
                    if 'close' not in request_hours['wednesday']:
                        raise ValidationError({"error":'Wednesday hours must contain a close time.'})
                if 'thursday' in request_hours:
                    if 'open' not in request_hours['thursday']:
                        raise ValidationError({"error":'Thursday hours must contain an open time.'})
                    if 'close' not in request_hours['thursday']:
                        raise ValidationError({"error":'Thursday hours must contain a close time.'})
                if 'friday' in request_hours:
                    if 'open' not in request_hours['friday']:
                        raise ValidationError({"error":'Friday hours must contain an open time.'})
                    if 'close' not in request_hours['friday']:
                        raise ValidationError({"error":'Friday hours must contain a close time.'})
                if 'saturday' in request_hours:
                    if 'open' not in request_hours['saturday']:
                        raise ValidationError({"error":'Saturday hours must contain an open time.'})
                    if 'close' not in request_hours['saturday']:
                        raise ValidationError({"error":'Saturday hours must contain a close time.'})
                if 'sunday' in request_hours:
                    if 'open' not in request_hours['sunday']:
                        raise ValidationError({"error":'Sunday hours must contain an open time.'})
                    if 'close' not in request_hours['sunday']:
                        raise ValidationError({"error":'Sunday hours must contain a close time.'})
                if request_description is None:
                    request_description = ''
                if not isinstance(request_description, str):
                    raise ValidationError({"error":'Description must be a string.'})
                if len(request_description) > 500:
                    raise ValidationError({"error":'Description must be less than 500 characters.'})
                # validate the products
                if request_products is None:
                    raise ValidationError({"error":'Products are required.'})
                if not isinstance(request_products, list):
                    raise ValidationError({"error":'Products must be a list.'})
                ## verify the products match the expected signature { product_name: string; price_per_unit: number; quantity_in_stock: number; unit: string;  }
                for product in request_products:
                    if not isinstance(product, dict):
                        raise ValidationError({"error":'Product must be a dictionary.'})
                    if 'product_name' not in product:
                        raise ValidationError({"error":'Product must contain a product_name.'})
                    if 'price_per_unit' not in product:
                        raise ValidationError({"error":'Product must contain a price_per_unit.'})
                    if 'quantity_in_stock' not in product:
                        raise ValidationError({"error":'Product must contain a quantity_in_stock.'})
                    if 'unit' not in product:
                        raise ValidationError({"error":'Product must contain a unit.'})
                # validate the payment_methods
                if not isinstance(request_payment_methods, list):
                    raise ValidationError({"error":'Payment methods must be a list.'})
                # validate the payment_code
                if request_payment_code is None:
                    raise ValidationError({"error":'Payment code is required.'})
                if not isinstance(request_payment_code, str):
                    raise ValidationError({"error":'Payment code must be a string.'})
                if len(request_payment_code) > 20:
                    raise ValidationError({"error":'Payment code must be less than 20 characters.'})

                # Create a new farm for the user
                new_farm = {}
                new_farm['name'] = request_name
                new_farm['farm_type'] = request_farm_type
                new_farm['phone'] = request_phone
                new_farm['location'] = json.dumps(request_location)
                new_farm['hours'] = json.dumps(request_hours)
                new_farm['description'] = request_description
                new_farm['products'] = json.dumps(request_products)
                new_farm['payment_methods'] = request_payment_methods
                new_farm['payment_code'] = request_payment_code
                serializer = FarmonFarmsSerializer(data=new_farm, context={'request': request})
                serializer.is_valid(raise_exception=True)
                serializer.save(user=request.user)

                # Update the user's profile to set is_farmer to true
                farm_user.is_farmer = True
                farm_user.save()
                
                return Response({"farms":serializer.data}, status=status.HTTP_201_CREATED)
            except Exception as e:
                # Print the full traceback for more details
                traceback.print_exc()
                raise ValidationError({"error":str(e)})
        else:
            raise ValidationError({"error":'Method not allowed.'})

    
    ''' Name '''

    # expects { name: string } in the request body
    @action(detail=False, methods=['get','post'], permission_classes=[IsAuthenticated])
    def farm_name(self, request):

        # Get the farm from the user
        farm_user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=farm_user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        if request.method == 'GET':
            # serializer = FarmonFarmsNameSerializer(user_farm)
            return Response({"name":user_farm.name}, status=status.HTTP_200_OK)

        elif request.method == 'POST':

            # Gather the neccessary variables and validate
            request_name = self.request.data.get('name', None)
            if request_name is None:
                raise ValidationError({"error":'Discount code is required.'})
            if not isinstance(request_name, str):
                raise ValidationError({"error":'name must be a string.'})
            
            # Update the farm name
            user_farm.name = request_name
            user_farm.save()
            return Response({"message":"Farm name updated successfully.","name":request_name}, status=status.HTTP_200_OK)
        
        else:
            raise ValidationError({"error":'Method not allowed.'})


    # expects { farm_id: number } in the request body
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], serializer_class=FarmonFarmsNameSerializer)
    def farm_get_farm_name_by_id(self, request):

        # Gather the neccessary variables and validate
        request_farm_id = self.request.data.get('farm_id', None)
        if request_farm_id is None:
            raise ValidationError({"error":'farm_id is required.'})
        if not isinstance(request_farm_id, int):
            raise ValidationError({"error":'farm_id must be an integer.'})

        # Get the farm
        try:
            farm = FarmonFarmsModel.objects.get(id=request_farm_id)
            return Response({"name":farm.name}, status=status.HTTP_200_OK)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"Farm with provided id not found."}, status=status.HTTP_400_BAD_REQUEST)
        

    ''' Farm Type '''

    # expects { farm_type: 0 | 1 | 2 } in the request body
    @action(detail=False, methods=['get','post'], permission_classes=[IsAuthenticated], serializer_class=FarmonFarmsNameSerializer)
    def farm_type(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        if request.method == 'GET':
            return Response({"farm_type":user_farm.farm_type}, status=status.HTTP_200_OK)

        elif request.method == 'POST':

            # Gather the neccessary variables and validate
            request_farm_type = self.request.data.get('farm_type', None)
            if request_farm_type is None:
                raise ValidationError({"error":'farm_type is required.'})
            if not (isinstance(request_farm_type, int) and request_farm_type in [-1, 0, 1, 2]):
                raise ValidationError({"error":'farm_type must be an int of type -1 | 0 | 1 | 2.'})
            
            # Update the farm name
            user_farm.farm_type = request_farm_type
            user_farm.save()
            return Response({"message":"Farm type updated successfully.","farm_type":request_farm_type}, status=status.HTTP_200_OK)
        
        else:
            raise ValidationError({"error":'Method not allowed.'})


    # expects { farm_id: number } in the request body
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], serializer_class=FarmonFarmsNameSerializer)
    def farm_get_farm_type_by_id(self, request):

        # Gather the neccessary variables and validate
        request_farm_id = self.request.data.get('farm_id', None)
        if request_farm_id is None:
            raise ValidationError({"error":'farm_id is required.'})
        if not isinstance(request_farm_id, int):
            raise ValidationError({"error":'farm_id must be an integer.'})

        # Get the farm
        try:
            farm = FarmonFarmsModel.objects.get(id=request_farm_id)
            farm_type_dict = {-1: "INACTIVE", 0: "OTHER", 1: "STORE", 2: "STAND"}
            return Response({"farm_type":farm.farm_type, "message": farm_type_dict[farm.farm_type]}, status=status.HTTP_200_OK)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"Farm with provided id not found."}, status=status.HTTP_400_BAD_REQUEST)
    

    ''' Payment Methods '''

    # expects { payment_methods: [CASH, VENMO, ZELLE, OTHER] } in the request body
    @action(detail=False, methods=['get','post'], permission_classes=[IsAuthenticated], serializer_class=FarmonFarmsPaymentMethodsSerializer)
    def farm_payment_methods(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        if request.method == 'GET':
            return Response({"payment_methods":user_farm.payment_methods}, status=status.HTTP_200_OK)

        elif request.method == 'POST':

            # Gather the neccessary variables and validate
            request_payment_methods = self.request.data.get('payment_methods', None)
            if request_payment_methods is None:
                raise ValidationError({"error":'payment_methods is required.'})
            if not (isinstance(request_payment_methods, list)):
                raise ValidationError({"error":'payment_methods must be a list of payment types'})
            
            # Update the products
            user_farm.payment_methods = request_payment_methods
            user_farm.save()
            return Response({"message":"Payment methods updated successfully.","payment_methods":request_payment_methods}, status=status.HTTP_200_OK)
        
        else:
            raise ValidationError({"error":'Method not allowed.'})


    # expects { farm_id: number } in the request body
    @action(detail=False, methods=['post'], permission_classes=[AllowAny], serializer_class=FarmonFarmsNameSerializer)
    def farm_get_payment_methods_by_id(self, request):

        # Gather the neccessary variables and validate
        request_farm_id = self.request.data.get('farm_id', None)
        if request_farm_id is None:
            raise ValidationError({"error":'farm_id is required.'})
        if not isinstance(request_farm_id, int):
            raise ValidationError({"error":'farm_id must be an integer.'})

        # Get the farm
        try:
            farm = FarmonFarmsModel.objects.get(id=request_farm_id)
            return Response({"payment_methods":farm.payment_methods}, status=status.HTTP_200_OK)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"Farm with provided id not found."}, status=status.HTTP_400_BAD_REQUEST)


    ''' Products '''

    # expects for post: { product_name: string, price_per_unit: number, quantity_in_stock: number, unit: string } in the request body
    # expects for patch: { product_name: string, price_per_unit: number, quantity_in_stock: number, unit: string } in the request body
    # expects for delete: { product_name: string } in the request body
    @action(detail=False, methods=['get', 'post', 'patch', 'delete'], permission_classes=[IsAuthenticated])
    def farm_product(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)

        try: 
            user_farm_products = json.loads(user_farm.products)
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"Farm products JSON is invalid."})

        if request.method == 'GET':
            return Response({"products":user_farm_products}, status=status.HTTP_200_OK)

        elif request.method == 'PATCH':

            # Gather the request data
            request_product_name = self.request.data.get('product_name', None)
            request_quantity_in_stock = self.request.data.get('quantity_in_stock', None)
            request_price_per_unit = float(self.request.data.get('price_per_unit', None))
            request_unit = self.request.data.get('unit', None)
            # Feature not yet implemented
            # request_image_url = self.request.data.get('image_url', None)

            # Validate the request data
            if request_product_name is None:
                raise ValidationError({"error":'Product name is required.'})
            if request_quantity_in_stock is None:
                raise ValidationError({"error":'Product quantity is required.'})
            if request_price_per_unit is None:
                raise ValidationError({"error":'Product price is required.'})
            if request_unit is None:    
                raise ValidationError({"error":'Product unit is required.'})
                        

            ## Find the farm product that matches the request product product_name
            try:
                matching_farm_product = next(filter(lambda x: x['product_name'] == request_product_name, user_farm_products))
                if not matching_farm_product:
                    raise ValidationError({"error":f"Product '{request_product_name}' not found in the farm's products."})
            except Exception as e:
                raise ValidationError({"error":f"Product '{request_product_name}' not found in the farm's products."})
            
            # Remove the product from the farm
            updated_products =list(filter(lambda x: x['product_name'] != request_product_name, user_farm_products))

            # Add the product to the farm
            new_product = {}
            new_product['product_name'] = matching_farm_product['product_name']
            new_product['quantity_in_stock'] = request_quantity_in_stock
            new_product['price_per_unit'] = request_price_per_unit
            new_product['unit'] = request_unit
            updated_products.append(new_product)

            # Save the updated products back to the farm
            user_farm.products = json.dumps(updated_products)
            user_farm.save()
            return Response({"message":"Product " + request_product_name + " replaced successfully.","products":updated_products}, status=status.HTTP_200_OK)
        
        elif request.method == 'POST':
            # Gather the request data
            request_product_name = self.request.data.get('product_name', None)
            request_quantity_in_stock = self.request.data.get('quantity_in_stock', None)
            request_price_per_unit = float(self.request.data.get('price_per_unit', None))
            request_unit = self.request.data.get('unit', None)
            # Feature not yet implemented
            # request_image_url = self.request.data.get('image_url', None)

            # Validate the request data
            if request_product_name is None:
                raise ValidationError({"error":'Product name is required.'})
            if request_quantity_in_stock is None:
                raise ValidationError({"error":'Product quantity is required.'})
            if request_price_per_unit is None:
                raise ValidationError({"error":'Product price is required.'})
            if request_unit is None:    
                raise ValidationError({"error":'Product unit is required.'})


            ## Find the farm product that matches the request product product_name
            try:
                matching_farm_product = list(filter(lambda x: x['product_name'] == request_product_name, user_farm_products))
                if len(matching_farm_product) > 0:
                    raise ValidationError({"error":f"Product '{request_product_name}' already found in the farm's products."})
            except Exception as e:
                raise ValidationError({"error":f"Unable to add product '{request_product_name}'."})
            
            # Add the product to the farm
            new_product = {}
            new_product['product_name'] = request_product_name
            new_product['quantity_in_stock'] = request_quantity_in_stock
            new_product['price_per_unit'] = request_price_per_unit
            new_product['unit'] = request_unit
            user_farm_products.append(new_product)

            # Save the updated products back to the farm
            user_farm.products = json.dumps(user_farm_products)
            user_farm.save()
            return Response({"message":"Product " + request_product_name + " added successfully.","products":user_farm_products}, status=status.HTTP_201_CREATED)

        elif request.method == 'DELETE':
            # Gather the request data
            request_product_name = self.request.data.get('product_name', None)

            # Validate the request data
            if request_product_name is None:
                raise ValidationError({"error":'Product name is required.'})

            # Get the farm from the user
            user = self.request.user
            try:
                user_farm = FarmonFarmsModel.objects.get(user=user)
            except FarmonFarmsModel.DoesNotExist:
                return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
            
            # Load the user's farm products
            try: 
                user_farm_products = json.loads(user_farm.products)
            except json.JSONDecodeError:
                # Handle the case where the JSON is invalid
                raise ValidationError({'error':"Farm products JSON is invalid."})
            
            ## Find the farm product that matches the request product product_name
            try:
                matching_farm_product = next(filter(lambda x: x['product_name'] == request_product_name, user_farm_products))
                if not matching_farm_product:
                    raise ValidationError({"error":f"Product '{request_product_name}' not found in the farm's products."})
            except Exception as e:
                raise ValidationError({"error":f"Product '{request_product_name}' not found in the farm's products."})
            
            # Remove the product from the farm
            updated_products =list(filter(lambda x: x['product_name'] != request_product_name, user_farm_products))

            # Save the updated products back to the farm
            user_farm.products = json.dumps(updated_products)
            user_farm.save()
            return Response({"message":"Product " + request_product_name + " removed successfully.","products":updated_products}, status=status.HTTP_200_OK)

        
        else:
            raise ValidationError({"error":'Method not allowed.'})


    @action(detail=False, methods=['patch'], permission_classes=[IsAuthenticated])
    def farm_update_product_inventory(self, request):

        # Gather the request data
        request_product_name = self.request.data.get('product_name', None)
        request_quantity_in_stock = self.request.data.get('quantity_in_stock', None)

        # Validate the request data
        if request_product_name is None:
            raise ValidationError({"error":'Product name is required.'})
        if request_quantity_in_stock is None:
            raise ValidationError({"error":'Product quantity is required.'})

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        try: 
            user_farm_products = json.loads(user_farm.products)
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"Farm products JSON is invalid."})
        

        ## Find the farm product that matches the request product product_name
        try:
            matching_farm_product = next(filter(lambda x: x['product_name'] == request_product_name, user_farm_products))
            if not matching_farm_product:
                raise ValidationError({"error":f"Product '{request_product_name}' not found in the farm's products."})
        except Exception as e:
            raise ValidationError({"error":f"Product '{request_product_name}' not found in the farm's products."})
        
        # Remove the product from the farm
        updated_products =list(filter(lambda x: x['product_name'] != request_product_name, user_farm_products))

        # Add the product to the farm
        new_product = {}
        new_product['product_name'] = matching_farm_product['product_name']
        new_product['quantity_in_stock'] = request_quantity_in_stock
        new_product['price_per_unit'] = matching_farm_product['price_per_unit']
        new_product['unit'] = matching_farm_product['unit']
        updated_products.append(new_product)

        # Save the updated products back to the farm
        user_farm.products = json.dumps(updated_products)
        user_farm.save()
        return Response({"message":"Product " + request_product_name + " replaced successfully.","products":updated_products}, status=status.HTTP_200_OK)
    

    ''' Location '''

    # expects location: { { address: "", coordinates: { lat: float, lng: float } } } in the request body
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def farm_location(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Gather the neccessary variables and validate
        request_location = self.request.data.get('location', None)
        if request_location is None:
            raise ValidationError({"error":'location is required.'})
        if not (isinstance(request_location, dict)):
            raise ValidationError({"error":'location must be a dictionary'})
        
        # verify the location matches the expected signature { address: string, coordinates: { lat: number, lng: number } }

        ## address
        if 'address' not in request_location:
            raise ValidationError({"error":'Location must contain an address.'})\
        ## verify the address is a string
        if not isinstance(request_location['address'], str):
            raise ValidationError({"error":'Location address must be a string.'})
                
        ## coordinates
        if 'coordinates' not in request_location:
            raise ValidationError({"error":'Location must contain coordinates.'})
        
        if 'lat' not in request_location['coordinates']:
            raise ValidationError({"error":'Location coordinates must contain a latitude.'})
        if 'lng' not in request_location['coordinates']:
            raise ValidationError({"error":'Location coordinates must contain a longitude.'})
        if not isinstance(request_location['coordinates']['lat'], float):
            raise ValidationError({"error":'Location latitude must be a float.'})
        if not isinstance(request_location['coordinates']['lng'], float):
            raise ValidationError({"error":'Location longitude must be a float.'})
        
        # Update the location
        user_farm.location = json.dumps(request_location)
        user_farm.save()
        return Response({"location":request_location}, status=status.HTTP_200_OK)


    ''' Hours '''

    # expects { hours: { hours: monday: { open: string, close: string }, tuesday... } } } in the request body
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def farm_hours(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Gather the neccessary variables and validate
        request_hours = self.request.data.get('hours', None)
        if request_hours is None:
            raise ValidationError({"error":'hours is required.'})
        if not (isinstance(request_hours, dict)):
            raise ValidationError({"error":'hours must be a dictionary'})
        
        ## verify the hours matches the expected signature 
        if 'monday' in request_hours:
            if 'open' not in request_hours['monday']:
                raise ValidationError({"error":'Monday hours must contain an open time.'})
            if 'close' not in request_hours['monday']:
                raise ValidationError({"error":'Monday hours must contain a close time.'})
        if 'tuesday' in request_hours:
            if 'open' not in request_hours['tuesday']:
                raise ValidationError({"error":'Tuesday hours must contain an open time.'})
            if 'close' not in request_hours['tuesday']:
                raise ValidationError({"error":'Tuesday hours must contain a close time.'})
        if 'wednesday' in request_hours:
            if 'open' not in request_hours['wednesday']:
                raise ValidationError({"error":'Wednesday hours must contain an open time.'})
            if 'close' not in request_hours['wednesday']:
                raise ValidationError({"error":'Wednesday hours must contain a close time.'})
        if 'thursday' in request_hours:
            if 'open' not in request_hours['thursday']:
                raise ValidationError({"error":'Thursday hours must contain an open time.'})
            if 'close' not in request_hours['thursday']:
                raise ValidationError({"error":'Thursday hours must contain a close time.'})
        if 'friday' in request_hours:
            if 'open' not in request_hours['friday']:
                raise ValidationError({"error":'Friday hours must contain an open time.'})
            if 'close' not in request_hours['friday']:
                raise ValidationError({"error":'Friday hours must contain a close time.'})
        if 'saturday' in request_hours:
            if 'open' not in request_hours['saturday']:
                raise ValidationError({"error":'Saturday hours must contain an open time.'})
            if 'close' not in request_hours['saturday']:
                raise ValidationError({"error":'Saturday hours must contain a close time.'})
        if 'sunday' in request_hours:
            if 'open' not in request_hours['sunday']:
                raise ValidationError({"error":'Sunday hours must contain an open time.'})
            if 'close' not in request_hours['sunday']:
                raise ValidationError({"error":'Sunday hours must contain a close time.'})


        # Update the hours
        user_farm.hours = json.dumps(request_hours)
        user_farm.save()
        return Response({"hours":request_hours}, status=status.HTTP_200_OK)


    ''' Payment Code '''

    # expects { payment_code: string } in the request body
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def farm_payment_code(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Gather the neccessary variables and validate
        request_payment_code = self.request.data.get('payment_code', None)
        if request_payment_code is None:
            raise ValidationError({"error":'Payment code is required.'})
        if not isinstance(request_payment_code, str):
            raise ValidationError({"error":'Payment code must be a string.'})
        if len(request_payment_code) > 20:
            raise ValidationError({"error":'Payment code must be less than 20 characters.'})
        if not request_payment_code.isalnum():
            raise ValidationError({"error":'Payment code must only contain alpha-numeric characters.'})

        # Update the payment code
        user_farm.payment_code = request_payment_code
        user_farm.save()
        return Response({"payment_code":request_payment_code}, status=status.HTTP_200_OK)


    ''' Phone '''

    # expects { phone: string } in the request body
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def farm_phone(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Gather the neccessary variables and validate
        request_phone = self.request.data.get('phone', None)
        if request_phone is None:
            raise ValidationError({"error":'phone is required.'})
        if not (isinstance(request_phone, str)):
            raise ValidationError({"error":'phone must be a string'})
        
        # Update the phone
        user_farm.phone = request_phone
        user_farm.save()
        return Response({"phone":request_phone}, status=status.HTTP_200_OK)


    ''' Description '''

    # expects { description: string } in the request body
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def farm_description(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"error":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Gather the neccessary variables and validate
        request_description= self.request.data.get('description', None)
        if request_description is None:
            raise ValidationError({"error":'description is required.'})
        if not (isinstance(request_description, str)):
            raise ValidationError({"error":'description must be a string'})
        
        # Update the description
        user_farm.description = request_description
        user_farm.save()
        return Response({"description":request_description}, status=status.HTTP_200_OK)


    ''' Notifications '''

    # This action should be preformed by admins and farmers only.
    # expects { message: string } in the request body for post
    # expects { creation_date: string } in the request body for delete
    @action(detail=False, methods=['get', 'post','delete'], permission_classes=[IsAuthenticated])
    def farm_notification(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
        # Get the farm user object (don't use the 'created' variable)
            farm_user, _created = FarmonUsersModel.objects.get_or_create(user=user)
        except:
            return Response({"error": "User does not have a farm."}, status=status.HTTP_400_BAD_REQUEST)
        
        
        # Deserialize the notifications and validate
        try:
            farm_user_notifications = json.loads(farm_user.notifications)
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"Farm products JSON is invalid."})
        if not isinstance(farm_user_notifications, list):
            raise ValidationError({'error':"Farm notifications are not a list."})

        # Todo: test this
        # Iterate through each notification and delete if the creation date is more than 30 days old
        # for notification in farm_user_notifications:
        #     creation_date = timezone(notification['creation_date'], "%Y-%m-%d %H:%M:%S")
        #     if (timezone.now() - creation_date).days > 30:
        #         farm_user_notifications.remove(notification)

        if self.request.method == 'GET':
            try:
                return Response({"notifications":farm_user_notifications}, status=status.HTTP_200_OK)
            except Exception as e:
                raise ValidationError({"error":"Could not get the farm's notifications."})

        if self.request.method == 'POST':
            try:
                # Gather the neccessary variables
                request_message = self.request.data.get('message', None)

                # Validate the request variables
                if request_message is None:
                    return Response({"error": "Message is required."}, status=status.HTTP_400_BAD_REQUEST)
                if not isinstance(request_message, str):
                    return Response({"error": "Message must be a string."}, status=status.HTTP_400_BAD_REQUEST)

                # Create the notification object
                response_notification = {}
                response_notification['farm_id'] = farm_user.id
                response_notification['message'] = request_message
                response_notification['creation_date'] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
                
                farm_user_notifications.append(response_notification)
                farm_user.notifications = json.dumps(farm_user_notifications)
                farm_user.save()
                return Response({"notifications":farm_user_notifications}, status=status.HTTP_201_CREATED)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not add the notification.'})

        elif self.request.method == 'DELETE':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)
                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Creation date is required."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the notifications and remove the one with the matching creation date
                farm_user_notifications = list(filter(lambda x: x['creation_date'] != request_creation_date, farm_user_notifications))
                    
                farm_user.notifications = json.dumps(farm_user_notifications)
                farm_user.save()
                return Response({"notifications":farm_user_notifications}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the notification.'})

        else:
            raise ValidationError({"error":'Method not allowed.'})


    ''' Messages '''
    # POST request type: { "user_id": number, "message": string }
    # DELETE request type: { "creation_date": string }
    # message type: { "to_id": number, "from_id": number, "message": string: is_read: bolean, "creation_date": string }
    # messages can only be sent from users to farms, farms to users
    @action(detail=False, methods=['get', 'post', 'delete'], serializer_class=FarmonMessagesSerializer)
    def farm_messages(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get the farm from the user
        try:
            farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
                
        # Deserialize the farm messages
        try:
            farm_messages = json.loads(farm.messages)
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"User Farms JSON is invalid."})
        
        # Make sure farm messages are of type list
        if not isinstance(farm_messages, list):
            raise ValidationError({'error':"Farm messages is not a list."})

        if self.request.method == 'GET':
            try:
                # serializer = FarmonUsersSerializer(farm_user)
                return Response({"messages":farm_messages}, status=status.HTTP_200_OK)
            except Exception as e:
                raise ValidationError({"error":"Could not get the farm's messages."})
        

        if self.request.method == 'POST':
            try:
                # Gather the neccessary variables
                request_user_id = self.request.data.get('user_id', None)
                request_message = self.request.data.get('message', None)

                # Validate the request variables
                if request_user_id is None or request_message is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                try:
                # Get the recipient
                    farm_user = CustomUser.objects.get(id=request_user_id)
                except:
                    return Response({"error": "Recipient not found."}, status=status.HTTP_400_BAD_REQUEST)
                
                try:
                # Get the user's profile object
                    farm_user_profile, _created = FarmonUsersModel.objects.get_or_create(user=farm_user)
                except:
                    return Response({"error": "Recipient profile not found."}, status=status.HTTP_400_BAD_REQUEST)

                # Deserialize the messages
                try:
                    farm_user_profile_messages = json.loads(farm_user_profile.messages)
                except json.JSONDecodeError:
                    # Handle the case where the JSON is invalid
                    raise ValidationError({'error':"Recipient message JSON is invalid."})
        
                # Make sure recipient messages are of type list
                if not isinstance(farm_user_profile_messages, list):
                    raise ValidationError({'error':"Recipient messages is not a list."})

                # # Filter through the notifications to see if the notification already exists
                # for notification in notifications:
                #     if notification['sender_id'] == request_sender_id and notification['message'] == request_message:
                #         return Response({"error": "Notification already exists."}, status=status.HTTP_400_BAD_REQUEST)

                # Create the notification object
                message_to_send = {}
                message_to_send['to_id'] = request_user_id
                message_to_send['from_id'] = farm.id
                message_to_send['message'] = request_message
                message_to_send['is_read'] = False
                message_to_send['creation_date'] = timezone.now().strftime("%Y-%m-%d %H:%M:%S")

                # Add the messages to the recipient and the farm
                try:
                    farm_user_profile_messages.append(message_to_send)
                    farm_user_profile.messages = json.dumps(farm_user_profile_messages)
                    farm_user_profile.save()
                except Exception as e:
                    print("error",e)
                    raise ValidationError({'error':"Could not add the message to the recipient's profile."})
                try:
                    farm_messages.append(message_to_send)
                    farm.messages = json.dumps(farm_messages)
                    farm.save()
                except Exception as e:
                    print("error",e)
                    raise ValidationError({'error':"Could not add the message to the farm."})
                
                return Response({"messages":farm_messages}, status=status.HTTP_201_CREATED)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not send a message.'})

        if self.request.method == 'DELETE':
            try:
                # Gather the neccessary variables
                request_creation_date = self.request.data.get('creation_date', None)
                # Validate the request variables
                if request_creation_date is None:
                    return Response({"error": "Missing required fields in request."}, status=status.HTTP_400_BAD_REQUEST)

                # Filter through the messages and remove the one with the matching creation date
                farm_messages = list(filter(lambda x: x['creation_date'] != request_creation_date, farm_messages))
                farm.messages = json.dumps(farm_messages)
                farm.save()
                return Response({"messages":farm_messages}, status=status.HTTP_200_OK)
            except FarmonUsersModel.DoesNotExist:
                raise ValidationError({"error":'Could not delete the message.'})

        else:
            raise ValidationError({"error":'Method not allowed.'})
    
    
    @action(detail=False, methods=['post'], serializer_class=FarmonMessagesSerializer)
    def farm_clear_messages(self, request):
        user= self.request.user

        if not user:
            return Response({"error": "User not found."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get the farm from the user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
                        
        # Save the farm messages to an empty array
        try:
            user_farm.messages = json.dumps([])
            user_farm.save()
            return Response({"messages":"[]"},status=status.HTTP_200_OK)

        except Exception as e:
            raise ValidationError({'error':"Could not emptry the messages to the farm."})


    ''' Reviews '''
    @action(detail=False, methods=['get', 'post', 'delete'], serializer_class=FarmonMessagesSerializer)
    def farm_reviews(self, request):
        pass # Todo: feature not implemented


    ''' Discount '''
    # POST request type: { discount_code: string; discount_percentage: number; expiration: string; discount_message?: string; }
    # DELETE request type: { discount_code: string; }
    @action(detail=False, methods=['get', 'post', 'delete'], permission_classes=[IsAuthenticated])
    def farm_discount(self, request):

        # Get the farm from the user
        user = self.request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
            

        if self.request.method == 'GET':
            try:
                user_farm_discounts = json.loads(user_farm.discounts)
                return Response({"discounts":user_farm_discounts}, status=status.HTTP_200_OK)
            except Exception as e:
                raise ValidationError({"error":"Could not get the farm's discounts."})


        elif self.request.method == 'POST':
            # Gather the request data
            request_discount_code = self.request.data.get('discount_code', None)
            request_discount_percentage = self.request.data.get('discount_percentage', None)
            request_discount_expiration = self.request.data.get('expiration', None)
            request_discount_message = self.request.data.get('discount_message', None)

            ''' Validate the request data '''
            ## validate the discount_code
            if request_discount_code is None:
                raise ValidationError({"error":'Discount code is required.'})
            if not isinstance(request_discount_code, str):
                raise ValidationError({"error":'Discount code must be a string.'})
            if len(request_discount_code) > 20:
                raise ValidationError({"error":'Discount code must be less than 20 characters.'})
            ## check the discount code against only contains alpha-numeric characters
            if not request_discount_code.isalnum():
                raise ValidationError({"error":'Discount code must only contain alpha-numeric characters.'})
            # validate the discount_percentage
            if request_discount_percentage is None:
                raise ValidationError({"error":'Discount percentage is required.'})
            if not isinstance(request_discount_percentage, float):
                raise ValidationError({"error":f'Discount percentage {request_discount_percentage} must be a float.'})
            if request_discount_percentage < 0 or request_discount_percentage > 100:
                raise ValidationError({"error":'Discount percentage must be between 0 and 100.'})
            # validate the expiration
            if request_discount_expiration is None:
                raise ValidationError({"error":'Discount expiration is required.'})
            if not isinstance(request_discount_expiration, str):
                raise ValidationError({"error":'Discount expiration must be a string.'})
            if len(request_discount_expiration) > 20:
                raise ValidationError({"error":'Discount expiration must be less than 20 characters.'})
            # validate the discount_message
            if request_discount_message is None:
                request_discount_message = ''
            if not isinstance(request_discount_message, str):
                raise ValidationError({"error":'Discount message must be a string.'})
            if len(request_discount_message) > 100:
                raise ValidationError({"error":'Discount message must be less than 100 characters.'})


            ## Parse the discounts from the user's farm
            try: 
                user_farm_discounts = json.loads(user_farm.discounts)
            except json.JSONDecodeError:
                # Handle the case where the JSON is invalid
                raise ValidationError({'error':"Farm discounts JSON is invalid."})
            
            for user_farm_discount in user_farm_discounts:
                if ('discount_code' not in user_farm_discount or \
                    'discount_percentage' not in user_farm_discount or \
                    'expiration' not in user_farm_discount or \
                    'discount_message' not in user_farm_discount):
                    # Handle the case where the keys dont' match
                    return Response({'error':"Farm discount keys are invalid."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            ## Find the farm discount that matches the request discount code
            try:
                matching_farm_discount = list(filter(lambda x: x['discount_code'] == request_discount_code, user_farm_discounts))
                if len(matching_farm_discount) > 0:
                    raise ValidationError({"error":f"Discount '{request_discount_code}' already exists in farm's discounts."})
            except Exception as e:
                raise ValidationError({"error":f"{e}"}) 
                        
            ## Create the discount object
            discount = {}
            discount['discount_code'] = request_discount_code
            discount['discount_percentage'] = request_discount_percentage
            discount['expiration'] = request_discount_expiration
            discount['discount_message'] = request_discount_message

            # Add the discount to the farm
            user_farm_discounts.append(discount)
            # Save the updated discounts back to the farm
            user_farm.discounts = json.dumps(user_farm_discounts)
            user_farm.save()
            return Response({"discounts":user_farm_discounts,"message":"Discount " + request_discount_code + " created successfully."}, status=status.HTTP_201_CREATED)

        elif self.request.method == 'DELETE':
            # Gather the request data
            request_discount_code = self.request.data.get('discount_code', None)

            # Get the farm from the user
            user = self.request.user
            try:
                user_farm = FarmonFarmsModel.objects.get(user=user)
            except FarmonFarmsModel.DoesNotExist:
                return Response({"message":"User does not own a farm."}, status=status.HTTP_400_BAD_REQUEST)
            
            ''' Validate the request data '''
            ## validate the discount_code
            if request_discount_code is None:
                raise ValidationError({"error":'Discount code is required.'})
            if not isinstance(request_discount_code, str):
                raise ValidationError({"error":'Discount code must be a string.'})
            if len(request_discount_code) > 20:
                raise ValidationError({"error":'Discount code must be less than 20 characters.'})

            ## Parse the discounts from the user's farm
            try: 
                user_farm_discounts = json.loads(user_farm.discounts)
            except json.JSONDecodeError:
                # Handle the case where the JSON is invalid
                raise ValidationError({'error':"Farm discounts JSON is invalid."})
            

            ## Find the farm discount that matches the request discount code
            try:
                matching_farm_discount = next(filter(lambda x: x['discount_code'] == request_discount_code, user_farm_discounts))
                if not matching_farm_discount:
                    raise ValidationError({"error":f"Discount '{request_discount_code}' not found in the farm's discounts."})
            except Exception as e:
                raise ValidationError({"error":f"Discount '{request_discount_code}' not found in the farm's discounts."}) 
            
            # Remove the discount from the farm
            updated_discount =list(filter(lambda x: x['discount_code'] != request_discount_code, user_farm_discounts))
            # Save the updated discounts back to the farm
            user_farm.discounts = json.dumps(updated_discount)
            user_farm.save()
            return Response({"discounts":user_farm_discounts,"message":"Discount with code " + request_discount_code + " deleted successfully.", }, status=status.HTTP_200_OK)

        else:
            raise ValidationError({"error":'Method not allowed.'})

        
    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def get_unlisted_farms(self, request):
        try:
            # Import the farm_data json file from the current directory
            # Get the path to the current directory
            current_directory = os.path.dirname(os.path.abspath(__file__))
            # Get the path to the farm_data.json file
            farm_data_path = os.path.join(current_directory, 'farm_data.json')
            # Check if the file exists
            if not os.path.exists(farm_data_path):
                return Response({"error":"farm_data.json file not found."}, status=status.HTTP_404_NOT_FOUND)
            # Opening JSON file
            f = open(farm_data_path)
            farm_data = json.load(f)

            return Response({"farms":farm_data}, status=status.HTTP_200_OK)
    
        except:
            return Response({"error":"Could not get the unlisted farms."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def test(self, request):
        return Response(status=status.HTTP_200_OK)
