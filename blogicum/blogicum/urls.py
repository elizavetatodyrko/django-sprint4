from django.contrib import admin
from django.urls import path, include

from blog.views import (
    IndexView, profile, profile_edit, registration,
    PostCreateView, PostUpdateView, PostDeleteView,
    CategoryPostsView, PostDetailView, add_comment,
    CommentUpdateView, CommentDeleteView
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('django.contrib.auth.urls')),
    path('auth/registration/', registration, name='registration'),
    path('profile/<str:username>/', profile, name='profile'),
    path('profile/<str:username>/edit/', profile_edit, name='profile_edit'),

    path('', IndexView.as_view(), name='index'),
    path('create/', PostCreateView.as_view(), name='create_post'),
    path('posts/create/', PostCreateView.as_view(), name='post_create'),
    path('posts/<int:post_id>/', PostDetailView.as_view(), name='post_detail'),
    path('category/<slug:category_slug>/', CategoryPostsView.as_view(),
         name='category_posts'),
    path('posts/<int:post_id>/edit/', PostUpdateView.as_view(),
         name='edit_post'),
    path('posts/<int:post_id>/delete/', PostDeleteView.as_view(),
         name='delete_post'),
    path('posts/<int:post_id>/comment/', add_comment, name='add_comment'),
]

blog_urlpatterns = ([
    path('edit_comment/<int:comment_id>/', CommentUpdateView.as_view(),
         name='edit_comment'),
    path('delete_comment/<int:comment_id>/', CommentDeleteView.as_view(),
         name='delete_comment'),
], 'blog')

urlpatterns += [
    path('posts/<int:post_id>/', include(blog_urlpatterns)),
    path('pages/', include('pages.urls', namespace='pages')),
]

handler404 = 'pages.views.page_not_found'
handler500 = 'pages.views.server_error'
