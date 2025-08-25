import string

from django.template.loader import render_to_string
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail

from rest_framework import status
from rest_framework.routers import Response
from rest_framework.serializers import ValidationError

from .models import UserMFAKey
from utils import get_username
from .serializers import MFACreateSerializer

def send_email(email_address, domain_name, host_with_protocol, subject, header, url, url_text):
    
    domain_name_filtered = domain_name
    if domain_name_filtered.endswith('.com'):
        domain_name_filtered = domain_name_filtered[:-4]
    
    domain_name_filtered = string.capwords(domain_name_filtered)

    html_message = render_to_string("emails/base.html", {"subject":subject,"header":header, "url":url, "url_text":url_text, "site_name":domain_name_filtered, "path":host_with_protocol})
    plain_message = render_to_string("emails/base.txt", {"subject":subject,"header":header, "url":url, "url_text":url_text, "site_name":domain_name_filtered, "path":host_with_protocol})

    message = EmailMultiAlternatives(
        domain_name_filtered + " Authorization",
        plain_message,
        "no-reply@"+settings.SITE_NAME+".com",
        [email_address],
    )

    try:
        message.attach_alternative(html_message, "text/html")
        message.send()
        # Just in case 
        # send_mail(
        # domain_name_filtered + " Authorization",
        # plain_message,
        # "no-reply@"+domain_name,
        # [email_address],
        #     fail_silently=False
        # )

    except Exception as e: 
        print(f"Failed to send email: {e}")
        raise ValidationError({"error":"Could not send email"})

def create_mfa(self, username):

    # Make sure a user with the email exists
    user_model = get_user_model()
    try:
        user_model.objects.get(username=username)
    except user_model.DoesNotExist:
        raise ValidationError('User does not exist.')

    # Delete any existing MFA keys for the username
    mfa_model = UserMFAKey
    user = mfa_model.objects.filter(username=username)
    if user.exists():
        user.delete()

    # Save the new MFA key (normal CreatModelMixin behavior)
    serializer = MFACreateSerializer(data={"username":username})
    # serializer.is_valid(raise_exception=True)
    if not serializer.is_valid():
        raise ValidationError(serializer.errors)
    self.perform_create(serializer)
    headers = self.get_success_headers(serializer.data)

    return {"data": serializer.data, "headers": headers}
