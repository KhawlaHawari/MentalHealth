from django.contrib import admin

from .models import ModelMetadata, Prediction, User

admin.site.register(User)
admin.site.register(Prediction)
admin.site.register(ModelMetadata)
