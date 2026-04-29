from django.utils import timezone
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.conf import settings
from django.db.models import Count
from .forms import RegistrationForm, ProfileEditForm

User = get_user_model()


def profile(request, username):
    author = get_object_or_404(User, username=username)
    if request.user == author:
        posts = author.posts.all().annotate(
            comment_count=Count('comments')).order_by('-pub_date')
    else:
        posts = author.posts.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True
        ).select_related('author', 'location', 'category').annotate(
            comment_count=Count('comments')).order_by('-pub_date')
    paginator = Paginator(posts, settings.POSTS_PER_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'users/profile.html',
                  {'author': author, 'page_obj': page_obj})


def registration(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = RegistrationForm()
    return render(request, 'registration/registration_form.html',
                  {'form': form})


@login_required
def profile_edit(request, username):
    if request.user.username != username:
        return redirect('profile', username=username)
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile', username=request.user.username)
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, 'users/profile_edit.html', {'form': form})
