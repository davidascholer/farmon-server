from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.crypto import get_random_string
from django.contrib.postgres.fields import ArrayField

def generate_key():
    return get_random_string(30).lower()

def generate_code():
    return get_random_string(6).upper()

class CustomUser(AbstractUser):

    is_active = models.BooleanField(default=False)

    # Extra fields:
    domain = models.CharField(max_length=30)
    last_visit = models.DateTimeField(null=True, blank=True)
    first_name = models.CharField(max_length=30, null=True, blank=True)
    last_name = models.CharField(max_length=30, null=True, blank=True)
    phone = models.CharField(max_length=30, null=True, blank=True)
    address = models.CharField(max_length=100, null=True, blank=True)
    birth_date = models.DateField(max_length=30, null=True, blank=True)
    profile_picture_url = models.URLField(max_length=200, null=True, blank=True) 
    settings = models.TextField(default="{}") #JSON object: { "theme": "LIGHT" | "DARK" }
    notifications = models.TextField(default="[]") # JSON of a list of notification objects: [{ isRead: false, creation_date: 1/1/21, message: string }, ... ]
    saved_items = ArrayField(models.CharField(max_length=50), default=list) # List of generic saved strings

    REQUIRED_FIELDS = ['email','domain','password']

    def __str__(self):
        return self.email
    
class UserMFAKey(models.Model):
    key = models.CharField(max_length=30, default=generate_key, editable=False, unique=True)
    code = models.CharField(max_length=6, default=generate_code, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    username = models.CharField(max_length=100, null=False, blank=False, unique=True)

