from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from . import views

urlpatterns = [
    path('', views.contact_form, name='main'),
    path('login/', LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('main/', views.contact_form, name='main'),
    path('messages_list/', views.messagers_list, name='messagers_list'),
    path('messages/<int:user_id>/', views.message_list, name='message_list'),
    path('gallery/', views.gallery_view, name='gallery_view'),
    path('gallery/manage/', views.gallery_manage, name='gallery_manage'),
    path('gallery/delete/<int:image_id>/', views.gallery_image_delete, name='gallery_image_delete'),
]

