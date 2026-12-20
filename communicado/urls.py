
from django.contrib import admin
from django.urls import path, include
from comms.views import IvyLoginView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Original Ivy Connect professional directory
    path('', include('comms.urls')),

    # Login page
    path('accounts/login/', IvyLoginView.as_view(), name='login'),

    # Messaging pages
    path('messages/', include('messaging.urls')),
]
