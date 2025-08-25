from rest_framework import status
from rest_framework.routers import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.serializers import ValidationError

from django.forms.models import model_to_dict

import json

from .serializers import FarmonTransactionsSerializer, FarmonTransactionsCreateSerializer, FarmonTransactionsTestSerializer
from .models import FarmonTransactionsModel
from farmon_farms.models import FarmonFarmsModel

def find_key_by_value(list_of_objects, target_value):
    """
    Finds the key associated with a specific value in a list of dictionaries.

    Args:
        list_of_objects: A list of dictionaries.
        target_value: The value to search for.

    Returns:
        The key associated with the target value, or None if not found.
    """
    for obj in list_of_objects:
        for key, value in obj.items():
            if value == target_value:
                return key
    return None

class FarmonTransactionsViewSet(ModelViewSet):

    serializer_class = FarmonTransactionsSerializer
    http_method_names = ['get','post']
    permission_classes = [IsAuthenticated]
    queryset = FarmonTransactionsModel.objects.all()

    def get_serializer_context(self):
        return {'request': self.request}
    
            
    # Get all user transactions
    @action(detail=False, methods=['get'], serializer_class=FarmonTransactionsSerializer)
    def get_user_transactions(self, request):
        user= request.user
        try:
            user_transactions = list(FarmonTransactionsModel.objects.filter(farmon_client_id=user.id).values())
            # Iterate through the transactions and add the fields of the serializer to the transaction independently
            response_list = []
            for transaction in user_transactions:
                response_item = { 
                    "id" : transaction['id'],
                    "farmon_farm_id" : transaction['farmon_farm_id'],
                    "farmon_farm_name" : transaction['farmon_farm_name'],
                    "farmon_client_id" : transaction['farmon_client_id'],
                    "farmon_client_email" : transaction['farmon_client_email'],
                    "products" : json.loads(transaction['products']),
                    "discount" : json.loads(transaction['discount']),
                    "message" : transaction['message'],
                    "payment_method" : transaction['payment_method'],
                    "date" : transaction['date'],
                    "total" : transaction['total']
                }
                # Add the response item to the list
                response_list.append(response_item)
            return Response({"transactions":response_list}, status=status.HTTP_200_OK)
        except FarmonFarmsModel.DoesNotExist:
            raise ValidationError({'error':"Farm not found for the current user."})


    # Get farm transactions where the farm matches the authenticated user
    @action(detail=False, methods=['get'], serializer_class=FarmonTransactionsSerializer)
    def get_farm_transactions(self, request):
        user= request.user
        try:
            user_farm = FarmonFarmsModel.objects.get(user=user)
        except FarmonFarmsModel.DoesNotExist:
            raise ValidationError({'error':"Farm not found for the current user."})
        farm_transactions = list(FarmonTransactionsModel.objects.filter(farmon_farm_id=user_farm.id).values())
        # Iterate through the transactions and add the fields of the serializer to the transaction independently
        response_list = []
        for transaction in farm_transactions:
            response_item = { 
                # "id" : transaction['id'],
                # "farmon_farm_id" : transaction['farmon_farm_id'],
                "farmon_farm_name" : transaction['farmon_farm_name'],
                # "farmon_client_id" : transaction['farmon_client_id'],
                "farmon_client_email" : transaction['farmon_client_email'],
                "products" : json.loads(transaction['products']),
                "discount" : json.loads(transaction['discount']),
                "message" : transaction['message'],
                "payment_method" : transaction['payment_method'],
                # "date" : transaction['date'],
                "total" : transaction['total']
            }
            # Add the response item to the list
            response_list.append(response_item)

        return Response({"transactions":response_list}, status=status.HTTP_200_OK)


    # Return a serialized transaction. User must be authenticated.
    '''
    Transform the data from the client to be validated by the FarmonTransactionsSerializer
    request object should match: ['farm_id', 'payment_method', 'discount_code', 'message', 'products', 'payment_code']
    '''
    @action(detail=False, methods=['post'],  serializer_class=FarmonTransactionsSerializer)
    def create_transaction(self, request):

        # Gather the neccessary variables
        request_user = self.request.user
        request_farm_id = self.request.data.get('farm_id', None)
        request_payment_method = self.request.data.get('payment_method', None)
        request_discount_code = self.request.data.get('discount_code', None)
        request_user_message = self.request.data.get('message', '')
        request_products = self.request.data.get('products', None)
        request_payment_code = self.request.data.get('payment_code', None)

        '''
        Validate all the required fields before mutating to the model object to be serialized.
        '''
        # validate farm_name
        try:
            farm = FarmonFarmsModel.objects.get(id=request_farm_id)
            farm_name = farm.name
        except FarmonFarmsModel.DoesNotExist:
            raise ValidationError({'error':"Farm name not found for the specified farm id."})
        
        # validate message
        if not isinstance(request_user_message, str):
            request_user_message = '' # Default to empty string if not provided, ensure it's a string type

        # validate payment_method
        if not isinstance(request_payment_method, str):
            raise ValidationError({'error':"Payment method must be a string."})
                
        # validate products
        '''START validate products'''
        ## incoming products object from client should match a list of { name: string; quantity: number }
        ## products from farms should match a list of { name: string; price_per_unit: number; unit: string; quantity_in_stock: number; }
        ## products to transactions should match a list of { name: string; price_per_unit: number; unit: string; quantity_sold: number; }
        ## i.e. diff = farm.products[x]: -{ quantity_in_stock: number }, -{image.Url}; transaction.products[x]: +{ quantity_sold: number };

        ## Validate the products in the farm
        try:
            farm_products = json.loads(farm.products) # Load the farm's products JSON
        except json.JSONDecodeError:
            # Handle the case where the JSON is invalid
            raise ValidationError({'error':"Farm products JSON is invalid."})
                
        # 1. Check to make sure the product is a list
        if not isinstance(request_products, list):
            # Handle the case where the products format is invalid
            raise ValidationError({'error':"Products format is invalid. Expected a list."})
        # 2. Check to make sure the product is a list of objects
        if not all(isinstance(x, dict) for x in request_products):
            # Handle the case where the products format is invalid
            raise ValidationError({'error':"Products format is invalid. Expected a list of objects."})
        # 3. Check to make sure the product is a list of objects with the required keys
        for farm_product in farm_products:
            if not ('name' not in farm_product or \
                'price_per_unit' not in farm_product or \
                'quantity_in_stock' not in farm_product or \
                'unit' not in farm_product):
                # Handle the case where the keys dont' match
                return Response({'error':"Farm products keys are invalid."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        ## Keep track of the total price and transaction products.
        total_price = 0
        response_products = []
        # 4.  Iterate through the products and check to make sure the properties are valid
        for request_product in request_products:
            
            ## Iterate through the current product and assign a variable to the matching product from the array of farm products
            try:
                matching_farm_product = next(filter(lambda x: x['product_name'] == request_product['product_name'], farm_products))
                if not matching_farm_product:
                    raise ValidationError({"error":f"Product '{request_product}' not found in the farm's products."})
            except:
                raise ValidationError({"error":f"Product '{request_product}' not found in the farm's products."})
            
            ## Validate the farm has enough quantity in stock
            quantity_sold = int(request_product['quantity'])
            quantity_in_stock = int(matching_farm_product['quantity_in_stock'])
            if quantity_in_stock < quantity_sold:
                # Handle the case where the quantity sold exceeds the quantity in stock
                raise ValidationError({"error":f"Quantity sold for '{request_product}' is greater than what is in stock."})                

            ## Calculate the total price for this product
            price_per_unit = float(matching_farm_product.get('price_per_unit'))
            total_price += price_per_unit * quantity_sold

            ## Create the product object
            response_product = {}
            response_product['product_name'] = matching_farm_product.get('product_name')
            response_product['price_per_unit'] = matching_farm_product.get('price_per_unit')
            response_product['quantity_sold'] = quantity_sold
            response_product['unit'] = matching_farm_product.get('unit')
            # response_product['image_url'] = None

            response_products.append(response_product)

        
        '''END validate products'''

        # validate discount
        '''START validate discount'''
        response_discount = {}
        if request_discount_code and len(request_discount_code) > 0:
            ## discount should match { discount_code: string; discount_percentage: number; expiration: string; discount_message?: string; discount_total: number; total_after_discount: number  }
            ## this is the same as stored in the farm model except it adds: { discount_total: number; total_after_discount: number; }
        
            ## Todo: validate matching_farm_discount.discount_expiration

            ## Parse the discounts from the farm
            try: 
                farm_discounts = json.loads(farm.discounts)
            except json.JSONDecodeError:
                # Handle the case where the JSON is invalid
                raise ValidationError({'error':"Farm discounts JSON is invalid."})

            ## Find the farm discount that matches the request discount code
            try:
                matching_farm_discount = next(filter(lambda x: x['discount_code'] == request_discount_code, farm_discounts))
                if not matching_farm_discount:
                    raise ValidationError({"error":f"Discount '{request_discount_code}' not found in the farm's discounts."})
            except Exception as e:
                # Handle the case where the JSON is invalid
                raise ValidationError({'error':f"Discount '{request_discount_code}' not found in the farm's discounts."})
        

            ## Validate the farm discount properties
            if not isinstance(matching_farm_discount, dict) or \
                'discount_percentage' not in matching_farm_discount or \
                'expiration' not in matching_farm_discount or \
                'discount_message' not in matching_farm_discount:
                # Handle the case where the discount format is invalid
                raise ValidationError({'error':"Farm discount format is invalid."})

            ## Create the discount object
            response_discount['discount_code'] = None
            response_discount['discount_percentage'] = None
            response_discount['expiration'] = None
            response_discount['discount_message'] = None
            response_discount['discount_total'] = None
            response_discount['total_after_discount'] = None


            ## discount.discount_code
            response_discount['discount_code'] = matching_farm_discount.get('discount_code') 
            ## discount.discount_percentage
            response_discount['discount_percentage'] = matching_farm_discount.get('discount_percentage') # Default to 0 if not found, should be a number
            ## discount.expiration
            response_discount['expiration'] = matching_farm_discount.get('expiration') # Expiration date of the discount, should be in YYYY-MM-DD format or a valid date string
            ## discount.discount_message
            response_discount['discount_message'] = matching_farm_discount.get('discount_message', '') # Optional message for the discount, default to empty string if not found
                    
            ## validate matching_farm_discount.discount_total
            try:
                ### Calculate the discount total based on the total products and price of each price.
                response_discount['discount_total'] = total_price - (total_price * (1 - matching_farm_discount['discount_percentage']))
                # Round to the nearest 2 decimal places to avoid floating point issues, then convert to integer
                response_discount['discount_total'] = round(response_discount['discount_total'], 2) 
            except (TypeError, ValueError):
                # Handle the case where the total amount is not a valid integer
                raise ValidationError({'error':"Total amount is invalid. Cannot calculate discount total."})

            ## discount.total_after_discount
            response_discount['total_after_discount'] = 0
            ### Subtract the discount total from the total price to get the final amount after applying the discount
            try:
                if total_price > response_discount['discount_total']:
                    response_discount['total_after_discount'] = round(total_price - response_discount['discount_total'], 2)
                else:
                    # If the discount total is greater than the total price, set it to 0
                    response_discount['total_after_discount'] = 0.00
            except (TypeError, ValueError):
                ### Handle the case where the total price or discount total is not a valid integer
                raise ValidationError({'error':"Cannot calculate total after discount. Please check the values."})

        '''END validate discount'''

        # Create the object to send to the client (FarmonTransactionsSerializer)
        transaction_data = { 
            'farmon_farm': request_farm_id,
            'farmon_farm_name': farm_name,
            'farmon_client': request_user.id,
            'farmon_client_email': request_user.email,
            'discount': json.dumps(response_discount), # Discount code or description
            'message': request_user_message, # Message from the user
            'products': json.dumps(response_products),
            'payment_method': request_payment_method,
            'total': round(total_price, 2) 
        }

        serializer = FarmonTransactionsCreateSerializer(data=transaction_data, context={'request': request})
        if not serializer.is_valid():
            raise ValidationError({'error':"Transaction data is invalid."})

        # update products in farm
        try:
            '''START create transaction products object'''
            transaction_products = []
            for farm_product in farm_products:
                transaction_product = {}
                for request_product in request_products:
                    if farm_product['product_name'] == request_product['product_name']:
                        transaction_product['product_name'] = farm_product['product_name']
                        transaction_product['price_per_unit'] = farm_product['price_per_unit']
                        transaction_product['unit'] = farm_product['unit']
                        transaction_product['quantity_sold'] = int(request_product['quantity'])
                        # Add the product to the transaction products list
                        transaction_products.append(transaction_product)
                        break
            '''END create transaction products object'''
        except Exception as e:
            # Handle the case where the farm products format is invalid
            raise ValidationError({'error':"Could not create a transaction with the products in the order."})


        response_data = { 
            # Could use 'farmon_farm': serializer.validated_data['farmon_farm'].id,
            # Using request_farm_id and user.id instead to avoid the need to query the database again
            'farmon_farm': request_farm_id,
            'farmon_farm_name': serializer.validated_data['farmon_farm_name'],
            'farmon_client': request.user.id,
            'farmon_client_email': serializer.validated_data['farmon_client_email'],
            'discount': json.loads(serializer.validated_data['discount']), # Discount code or description
            'message': serializer.validated_data['message'], # Message from the user
            'products': transaction_products,
            'payment_method': serializer.validated_data['payment_method'],
            'total': serializer.validated_data['total']
        }

        if isinstance(request_payment_code, str):
            # Check to make sure the payment code matches the farm payment code
            if farm.payment_code != request_payment_code:
                # Handle the case where the payment code does not match the farm's payment code
                raise ValidationError({'error':"Invalid payment code."})
            
            # update products in farm
            try:
                '''START update farm products'''
                for farm_product in farm_products:
                    for request_product in request_products:
                        if farm_product['product_name'] == request_product['product_name']:
                            # Update the quantity in stock for the farm product
                            farm_product['quantity_in_stock'] = int(farm_product['quantity_in_stock']) - int(request_product['quantity'])
                            # Update the product in the farm products list
                            farm_products[farm_products.index(farm_product)] = farm_product
                            # Update the farm products in the farm model
                            farm.products = json.dumps(farm_products)
                            farm.save()
                            break
                '''END update farm products'''
            except Exception as e:
                # Handle the case where the farm products format is invalid
                raise ValidationError({'error':"Could not update the products in the farm."})

            new_transaction_obj = serializer.save()
            response_data = response_data | {
                'id': new_transaction_obj.id,
                'date': new_transaction_obj.date,
            }
            return Response({"transaction":response_data}, status=status.HTTP_201_CREATED)
        else:
            # If the request method is not POST, just return the response data
            return Response({"transaction":response_data}, status=status.HTTP_200_OK)


    # Get all transactions. Admins only.
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def get_all_transactions_admin(self):
        farmon_transactions_object = FarmonTransactionsModel.objects.all()
        farmon_farms_serializer = FarmonTransactionsSerializer(farmon_transactions_object).order_by('-date') # Order by date descending to get the most recent transactions first
        if not farmon_farms_serializer:
            return Response({'detail': 'No transactions found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(farmon_farms_serializer.data, status=status.HTTP_200_OK)
    

    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def test(self, request):
        return Response(status=status.HTTP_200_OK)

