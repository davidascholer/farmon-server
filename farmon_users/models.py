from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import ArrayField

class FarmonUsersModel(models.Model):

    user_model = get_user_model()
    user = models.OneToOneField(user_model, on_delete=models.PROTECT, editable=False)
    saved_farms = ArrayField(models.IntegerField(), default=list) # List of saved farm ids
    messages = models.TextField(default="[]") # JSON of a list of objects: { "to_id": number, "from_id": number, "message": string: is_read: bolean, "creation_date": string }
    notifications = models.TextField(default="[]") # JSON of a list of objects: { "farm_id": "", "message": "": is_read: bolean, creation_date: "string" }
    is_farmer = models.BooleanField(default=False)
    reviews = models.TextField(default="[]") # JSON of a list of objects { "farm_id": "", "review": "": stars: 1 | 2 | 3 | 4 | 5 }
    
