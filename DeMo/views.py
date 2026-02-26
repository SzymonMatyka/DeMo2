from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponseRedirect
from .forms import UserForm, MessageForm, GalleryImageForm
from .models import User, Message, GalleryImage
from django.contrib.auth.decorators import login_required, user_passes_test
import os


def is_admin(user):
    """Sprawdza czy użytkownik jest administratorem."""
    return user.is_staff


def gallery_view(request):
    """Widok galerii zdjęć."""
    images = GalleryImage.objects.filter(is_active=True).order_by('order', '-created_at')
    return render(request, 'gallery.html', {'images': images})


def contact_form(request):
    """Widok formularza kontaktowego."""
    if request.method == 'POST':
        user_form = UserForm(request.POST)
        message_form = MessageForm(request.POST)

        if user_form.is_valid() and message_form.is_valid():
            try:
                email = user_form.cleaned_data.get('email')
                phone = user_form.cleaned_data.get('phone_number')
                user = None

                if email:
                    user = User.objects.filter(email=email).first()
                if not user and phone:
                    user = User.objects.filter(phone_number=phone).first()

                if not user:
                    user = user_form.save()
                else:
                    updated = False
                    if user_form.cleaned_data.get('first_name') != user.first_name:
                        user.first_name = user_form.cleaned_data.get('first_name')
                        updated = True
                    if user_form.cleaned_data.get('last_name') != user.last_name:
                        user.last_name = user_form.cleaned_data.get('last_name')
                        updated = True
                    if not user.email and email:
                        user.email = email
                        updated = True
                    if not user.phone_number and phone:
                        user.phone_number = phone
                        updated = True
                    if updated:
                        user.save()

                message = message_form.save(commit=False)
                message.user = user
                message.save()
                return HttpResponseRedirect(reverse('main') + '?success=1')
            except Exception as e:
                messages.error(request, f'Wystąpił błąd podczas zapisywania wiadomości: {str(e)}')
        else:
            messages.error(request, 'Proszę poprawić błędy w formularzu.')
    else:
        user_form = UserForm()
        message_form = MessageForm()

    gallery_images = GalleryImage.objects.filter(is_active=True).order_by('order', '-created_at')[:6]
    gallery_total_count = GalleryImage.objects.filter(is_active=True).count()
    gallery_remaining_count = max(0, gallery_total_count - 6)
    
    return render(request, 'index.html', {
        'user_form': user_form,
        'message_form': message_form,
        'gallery_images': gallery_images,
        'gallery_total_count': gallery_total_count,
        'gallery_remaining_count': gallery_remaining_count
    })


@login_required
@user_passes_test(is_admin)
def messagers_list(request):
    """Lista wszystkich użytkowników z wiadomościami (tylko dla adminów)."""
    users = User.objects.all().order_by('-id')
    return render(request, 'messagers_list.html', {'users': users})


@login_required
@user_passes_test(is_admin)
def message_list(request, user_id):
    """Lista wiadomości konkretnego użytkownika (tylko dla adminów)."""
    user = get_object_or_404(User, id=user_id)
    messages_list = Message.objects.filter(user=user).order_by('-created_at')
    return render(request, 'message_list.html', {'messages': messages_list, 'user': user})


@login_required
@user_passes_test(is_admin)
def gallery_manage(request):
    """Zarządzanie galerią zdjęć (tylko dla adminów)."""
    images = GalleryImage.objects.all().order_by('order', '-created_at')
    
    if request.method == 'POST':
        form = GalleryImageForm(request.POST, request.FILES)
        if form.is_valid():
            order = form.cleaned_data.get('order', 0)
            is_active = form.cleaned_data.get('is_active', True)
            title = form.cleaned_data.get('title', '')
            multiple_images = request.FILES.getlist('multiple_images')
            saved_count = 0
            
            if multiple_images:
                for idx, img_file in enumerate(multiple_images):
                    image_title = title
                    if not image_title:
                        filename = os.path.splitext(img_file.name)[0]
                        image_title = filename if filename else None
                    
                    gallery_image = GalleryImage(
                        image=img_file,
                        title=image_title,
                        order=order + idx,
                        is_active=is_active
                    )
                    gallery_image.save()
                    saved_count += 1
                
                if saved_count > 0:
                    messages.success(request, f'Dodano {saved_count} zdjęć do galerii.')
                    return redirect('gallery_manage')
            
            elif form.cleaned_data.get('image'):
                form.save()
                messages.success(request, 'Zdjęcie zostało dodane do galerii.')
                return redirect('gallery_manage')
            else:
                messages.error(request, 'Nie wybrano żadnego zdjęcia.')
        else:
            messages.error(request, 'Proszę poprawić błędy w formularzu.')
    else:
        form = GalleryImageForm()
    
    return render(request, 'gallery_manage.html', {
        'form': form,
        'images': images
    })


@login_required
@user_passes_test(is_admin)
def gallery_image_delete(request, image_id):
    """Usuwanie zdjęcia z galerii (tylko dla adminów)."""
    image = get_object_or_404(GalleryImage, id=image_id)
    if request.method == 'POST':
        image.delete()
        messages.success(request, 'Zdjęcie zostało usunięte.')
        return redirect('gallery_manage')
    return render(request, 'gallery_image_delete.html', {'image': image})
