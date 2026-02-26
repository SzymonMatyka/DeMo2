from django.db import models
from django.core.validators import RegexValidator
from PIL import Image
import os

phone_validator = RegexValidator(
    regex=r'^\+?1?\d{9,15}$',
    message="Numer telefonu musi być w formacie: '+999999999'. Dozwolone do 15 cyfr."
)


class User(models.Model):
    """
    Model reprezentujący kontakt użytkownika (bez konta w systemie).
    Używany do grupowania wiadomości - jeśli ktoś wyśle kolejną wiadomość
    z tym samym emailem lub numerem telefonu, wiadomości będą zgrupowane.
    """
    first_name = models.CharField(max_length=100, verbose_name="Imię")
    last_name = models.CharField(max_length=100, verbose_name="Nazwisko")
    phone_number = models.CharField(
        max_length=17,
        validators=[phone_validator],
        blank=True,
        null=True,
        verbose_name="Numer telefonu",
        db_index=True,
        help_text="Używany do grupowania wiadomości od tej samej osoby"
    )
    email = models.EmailField(
        max_length=254,
        blank=True,
        null=True,
        verbose_name="Email",
        db_index=True,
        help_text="Używany do grupowania wiadomości od tej samej osoby"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data utworzenia")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Data aktualizacji")

    class Meta:
        verbose_name = "Kontakt"
        verbose_name_plural = "Kontakty"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['phone_number']),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Message(models.Model):
    """Model reprezentujący wiadomość od użytkownika."""
    content = models.TextField(max_length=1000, verbose_name="Treść wiadomości")
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name="Użytkownik"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data utworzenia")
    is_read = models.BooleanField(default=False, verbose_name="Przeczytane")

    class Meta:
        verbose_name = "Wiadomość"
        verbose_name_plural = "Wiadomości"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} - {self.content[:50]}..." if len(self.content) > 50 else f"{self.user} - {self.content}"


class GalleryImage(models.Model):
    """Model reprezentujący zdjęcie w galerii."""
    image = models.ImageField(
        upload_to='gallery/',
        verbose_name="Zdjęcie",
        help_text="Prześlij zdjęcie do galerii. Oryginalna rozdzielczość zostanie zachowana."
    )
    title = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Tytuł",
        help_text="Opcjonalny tytuł zdjęcia"
    )
    aspect_ratio = models.CharField(
        max_length=20,
        default='1/1',
        verbose_name="Proporcje",
        help_text="Format: szerokość/wysokość (np. 1/1, 1.5/1, 1/1.5). Automatycznie wykrywane z obrazu.",
        editable=False
    )
    order = models.IntegerField(
        default=0,
        verbose_name="Kolejność",
        help_text="Niższa liczba = wyżej w galerii"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data dodania")
    is_active = models.BooleanField(
        default=True,
        verbose_name="Aktywne",
        help_text="Odznacz, aby ukryć zdjęcie w galerii"
    )

    class Meta:
        verbose_name = "Zdjęcie galerii"
        verbose_name_plural = "Zdjęcia galerii"
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.title if self.title else f"Zdjęcie #{self.id}"

    def calculate_aspect_ratio(self):
        """Oblicza aspect ratio na podstawie wymiarów obrazu."""
        if not self.image:
            return '1/1'
        
        try:
            img = None
            if hasattr(self.image, 'path') and os.path.exists(self.image.path):
                img = Image.open(self.image.path)
            elif hasattr(self.image, 'file'):
                self.image.file.seek(0)
                img = Image.open(self.image.file)
            elif hasattr(self.image, 'open'):
                with self.image.open() as f:
                    img = Image.open(f)
            
            if not img:
                return '1/1'
            
            width, height = img.size
            
            if height == 0:
                return '1/1'
            
            aspect_value = width / height
            
            if aspect_value >= 1:
                if aspect_value == 1.0:
                    return '1/1'
                elif aspect_value == int(aspect_value):
                    return f'{int(aspect_value)}/1'
                else:
                    rounded = round(aspect_value, 1)
                    return f'{rounded}/1'
            else:
                inverse = 1 / aspect_value
                if inverse == int(inverse):
                    return f'1/{int(inverse)}'
                else:
                    rounded = round(inverse, 1)
                    return f'1/{rounded}'
        except (IOError, OSError, AttributeError, Exception) as e:
            return '1/1'

    def save(self, *args, **kwargs):
        """Override save to automatically calculate aspect ratio from image."""
        image_changed = False
        if self.pk:
            try:
                old_instance = GalleryImage.objects.get(pk=self.pk)
                if self.image and old_instance.image:
                    image_changed = self.image.name != old_instance.image.name
                elif self.image and not old_instance.image:
                    image_changed = True
            except GalleryImage.DoesNotExist:
                image_changed = True
        else:
            image_changed = bool(self.image)
        
        if self.image and image_changed:
            self.aspect_ratio = self.calculate_aspect_ratio()
        elif not self.aspect_ratio:
            self.aspect_ratio = '1/1'
        
        super().save(*args, **kwargs)

    def get_aspect_ratio_style(self):
        """Zwraca styl CSS dla proporcji obrazu."""
        return f"aspect-ratio: {self.aspect_ratio};"
    
    def get_grid_column_span(self):
        """
        Oblicza grid-column-span na podstawie aspect ratio.
        Szerokie zdjęcia będą szersze (więcej kolumn), wysokie zdjęcia będą węższe (mniej kolumn).
        Maksymalny span to 4 kolumny, aby zapewnić zawijanie do nowych wierszy.
        """
        try:
            parts = self.aspect_ratio.split('/')
            if len(parts) == 2:
                width_ratio = float(parts[0].strip())
                height_ratio = float(parts[1].strip())
                base_span = 2
                aspect_value = width_ratio / height_ratio
                
                if aspect_value >= 1.5:
                    column_span = min(4, max(2, int(base_span * aspect_value * 0.5)))
                elif aspect_value >= 1:
                    column_span = min(3, max(2, int(base_span * aspect_value * 0.6)))
                elif aspect_value >= 0.67:
                    column_span = max(1, min(2, int(base_span * aspect_value * 0.8)))
                else:
                    column_span = 1
                
                return column_span
        except (ValueError, ZeroDivisionError):
            return 2
    
    def get_grid_style(self):
        """Zwraca styl CSS dla grid span i aspect ratio."""
        column_span = self.get_grid_column_span()
        return f"grid-column: span {column_span};aspect-ratio: {self.aspect_ratio};"
