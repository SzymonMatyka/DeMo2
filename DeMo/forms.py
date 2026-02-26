from django import forms
from django.core.validators import RegexValidator
from .models import User, Message, GalleryImage


class MultipleFileInput(forms.FileInput):
    """Custom widget that supports multiple file uploads."""
    def __init__(self, attrs=None):
        if attrs is None:
            attrs = {}
        super().__init__(attrs)
        self.attrs['multiple'] = True

phone_validator = RegexValidator(
    regex=r'^\+?1?\d{9,15}$',
    message="Numer telefonu musi być w formacie: '+999999999'. Dozwolone do 15 cyfr."
)


class UserForm(forms.ModelForm):
    """Formularz danych użytkownika."""
    first_name = forms.CharField(
        label='IMIĘ',
        widget=forms.TextInput(attrs={'placeholder': 'Imię'}),
        required=True,
        max_length=100,
        error_messages={'required': 'Pole imię jest wymagane.'}
    )
    last_name = forms.CharField(
        label='NAZWISKO',
        widget=forms.TextInput(attrs={'placeholder': 'Nazwisko'}),
        required=True,
        max_length=100,
        error_messages={'required': 'Pole nazwisko jest wymagane.'}
    )
    phone_number = forms.CharField(
        label='TELEFON',
        widget=forms.TextInput(attrs={'placeholder': 'Telefon'}),
        required=False,
        validators=[phone_validator],
        error_messages={'invalid': 'Nieprawidłowy format numeru telefonu.'}
    )
    email = forms.EmailField(
        label='EMAIL',
        widget=forms.EmailInput(attrs={'placeholder': 'Email'}),
        required=False,
        error_messages={'invalid': 'Nieprawidłowy format adresu email.'}
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone_number', 'email']

    def clean(self):
        """Walidacja: przynajmniej email lub telefon musi być podany."""
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        phone_number = cleaned_data.get('phone_number')
        
        if not email and not phone_number:
            raise forms.ValidationError(
                "Musisz podać przynajmniej email lub numer telefonu."
            )
        return cleaned_data


class MessageForm(forms.ModelForm):
    """Formularz wiadomości."""
    content = forms.CharField(
        label='WIADOMOŚĆ',
        widget=forms.Textarea(attrs={
            'placeholder': 'Wiadomość',
            'rows': 5,
            'cols': 40
        }),
        required=True,
        min_length=10,
        max_length=1000,
        error_messages={
            'required': 'Pole wiadomość jest wymagane.',
            'min_length': 'Wiadomość musi zawierać co najmniej 10 znaków.',
            'max_length': 'Wiadomość nie może przekraczać 1000 znaków.'
        }
    )

    class Meta:
        model = Message
        fields = ['content']


class GalleryImageForm(forms.ModelForm):
    """Formularz dodawania zdjęć do galerii."""
    image = forms.ImageField(
        label='Zdjęcie',
        required=False,
        help_text='Wybierz pojedyncze zdjęcie do dodania. Oryginalna rozdzielczość zostanie zachowana.',
        widget=forms.FileInput(attrs={'accept': 'image/*'})
    )
    multiple_images = forms.FileField(
        label='Lub wybierz wiele zdjęć',
        required=False,
        help_text='Możesz wybrać wiele zdjęć naraz (Ctrl+Click lub Cmd+Click). Proporcje będą wykryte automatycznie.',
        widget=MultipleFileInput(attrs={'accept': 'image/*'}),
        validators=[]
    )
    
    def clean_multiple_images(self):
        """Skip validation for multiple images - handled in view."""
        return None
    title = forms.CharField(
        label='Tytuł (opcjonalny)',
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'Tytuł zdjęcia'})
    )
    order = forms.IntegerField(
        label='Kolejność',
        required=True,
        initial=0,
        help_text='Niższa liczba = wyżej w galerii',
        widget=forms.NumberInput(attrs={'min': '0'})
    )
    is_active = forms.BooleanField(
        label='Aktywne',
        required=False,
        initial=True,
        help_text='Odznacz, aby ukryć zdjęcie w galerii'
    )

    class Meta:
        model = GalleryImage
        fields = ['image', 'title', 'order', 'is_active']
    
    def clean(self):
        """Walidacja: przynajmniej jedno zdjęcie musi być wybrane."""
        cleaned_data = super().clean()
        image = cleaned_data.get('image')
        multiple_images = []
        if hasattr(self, 'files'):
            multiple_images = self.files.getlist('multiple_images')
        
        if not image and not multiple_images:
            raise forms.ValidationError(
                "Musisz wybrać przynajmniej jedno zdjęcie (pojedyncze lub wiele)."
            )
        
        if image and multiple_images:
            raise forms.ValidationError(
                "Wybierz albo pojedyncze zdjęcie, albo wiele zdjęć, nie oba jednocześnie."
            )
        
        return cleaned_data
