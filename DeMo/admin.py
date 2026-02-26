from django.contrib import admin
from django.utils.html import format_html
from .models import User, Message, GalleryImage


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Konfiguracja panelu administracyjnego dla modelu User (kontaktów)."""
    list_display = ['first_name', 'last_name', 'email', 'phone_number', 'message_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['first_name', 'last_name', 'email', 'phone_number']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    def message_count(self, obj):
        """Zwraca liczbę wiadomości od tego kontaktu."""
        return obj.messages.count()
    message_count.short_description = 'Liczba wiadomości'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Konfiguracja panelu administracyjnego dla modelu Message."""
    list_display = ['user', 'content_preview', 'created_at', 'is_read']
    list_filter = ['created_at', 'is_read']
    search_fields = ['content', 'user__first_name', 'user__last_name']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    
    def content_preview(self, obj):
        """Zwraca skróconą wersję treści wiadomości."""
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Treść'


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    """Konfiguracja panelu administracyjnego dla modelu GalleryImage."""
    list_display = ['thumbnail', 'title', 'order', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    list_editable = ['order', 'is_active']
    search_fields = ['title']
    readonly_fields = ['created_at', 'image_preview', 'aspect_ratio']
    fieldsets = (
        ('Zdjęcie', {
            'fields': ('image', 'image_preview')
        }),
        ('Informacje', {
            'fields': ('title', 'aspect_ratio', 'order', 'is_active')
        }),
        ('Data', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    date_hierarchy = 'created_at'
    
    def thumbnail(self, obj):
        """Wyświetla miniaturę zdjęcia w liście."""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 100px; max-height: 100px; object-fit: cover;" />',
                obj.image.url
            )
        return "Brak zdjęcia"
    thumbnail.short_description = 'Miniatura'
    
    def image_preview(self, obj):
        """Wyświetla podgląd zdjęcia w formularzu."""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 500px; max-height: 500px; object-fit: contain;" />',
                obj.image.url
            )
        return "Brak zdjęcia"
    image_preview.short_description = 'Podgląd'
