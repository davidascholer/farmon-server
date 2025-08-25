from django.db import models
from farmon_users import models as farmon_user_models
from django.contrib.postgres.fields import ArrayField
from django.contrib.auth import get_user_model

class FarmonFarmsModel(models.Model):

    user_model = get_user_model()
    user = models.OneToOneField(user_model, on_delete=models.PROTECT, editable=False)
    name = models.CharField(max_length=100)
    farm_type = models.IntegerField() # -1 = NONE, 0 = UNLISTED, 1 = STORE, 2 = STAND
    payment_methods = ArrayField(models.CharField(max_length=20), blank=True) # List of payment methods (e.g. CASH, VENMO, ZELLE, OTHER)
    products = models.TextField(default="[]") # JSON of a list of objects
    location = models.TextField(default="") #JSON object
    hours = models.TextField(default="") #JSON object
    payment_code = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    description = models.TextField(default="", blank=True)
    notifications = models.TextField(default="[]") # JSON of a list of objects: { "farm_id": "", "message": "": is_read: bolean, creation_date: "string" }
    messages = models.TextField(default="[]") # JSON of a list of objects: { "to_id": number, "from_id": number, "message": string: is_read: bolean, "creation_date": string }
    reviews = models.TextField(default="[]") # JSON of a list of objects
    discounts = models.TextField(max_length=20, default="[]") # JSON of a list of objects
    is_active = models.BooleanField(default=False)
    
