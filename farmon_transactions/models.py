from django.db import models
from farmon_farms.models import FarmonFarmsModel
from farmon_users.models import FarmonUsersModel
from django.contrib.auth import get_user_model

class FarmonTransactionsModel(models.Model):

    PAYMENT_TYPE_CHOICES = [
        ("CASH", "CASH"),
        ('VENMO', "VENMO"),
        ("ZELLE", "ZELLE"),
        ("OTHER", "OTHER"),
    ]    
    user_model = get_user_model()

    farmon_farm = models.ForeignKey(FarmonFarmsModel, on_delete=models.PROTECT) # django saves this as farmon_farm_id
    farmon_farm_name = models.CharField(max_length=100)
    farmon_client = models.ForeignKey(user_model, on_delete=models.PROTECT) # django saves this as farmon_client_id
    farmon_client_email = models.CharField(max_length=100)
    date = models.DateTimeField(auto_created=True, auto_now_add=True)
    payment_method = models.CharField(choices=PAYMENT_TYPE_CHOICES, max_length=20)
    products = models.TextField() # JSON of a list of { product_name, quantity_sold, price_per_unit, unit }
    discount = models.TextField(default="") # JSON object
    message = models.CharField(max_length=500,default="", blank=True)
    total = models.FloatField()
    
