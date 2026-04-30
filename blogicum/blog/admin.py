from django.contrib import admin

from .models import Location, Category, Post, Comment


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_published', 'created_at')
    list_filter = ('is_published',)
    search_fields = ('name',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'is_published', 'created_at')
    list_filter = ('is_published',)
    search_fields = ('title', 'description')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'pub_date', 'author',
                    'category', 'location', 'is_published')
    list_filter = ('is_published', 'category', 'location', 'pub_date')
    search_fields = ('title', 'text')
    raw_id_fields = ('author', 'location', 'category')
    date_hierarchy = 'pub_date'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'text_preview', 'created_at')
    list_filter = ('created_at', 'author')
    search_fields = ('author__username', 'post__title', 'text')
    raw_id_fields = ('author', 'post')
    date_hierarchy = 'created_at'

    def text_preview(self, obj):
        return obj.text[:50] + '…' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Текст комментария'
