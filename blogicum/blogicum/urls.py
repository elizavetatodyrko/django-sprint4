from django.contrib import admin
from django.urls import path, include
from users import views as users_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('django.contrib.auth.urls')),
    path('auth/registration/', users_views.registration, name='registration'),
    path('profile/<str:username>/', users_views.profile, name='profile'),          # обязательно
    path('profile/<str:username>/edit/', users_views.profile_edit, name='profile_edit'),
    path('', include('blog.urls', namespace='blog')),
    path('pages/', include('pages.urls', namespace='pages')),
]

handler404 = 'pages.views.page_not_found'
handler500 = 'pages.views.server_error'
