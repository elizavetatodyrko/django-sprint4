from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.conf import settings
from .forms import RegistrationForm, ProfileEditForm
from blog.views import get_posts_queryset

User = get_user_model()


def profile(request, username):
    """
    Страница профиля пользователя.

    Отображает публикации пользователя:
    - если просматривает владелец профиля – показывает все посты
    (включая отложенные и снятые с публикации);
    - для остальных – только опубликованные посты с корректной датой и
    опубликованной категорией.
    Добавляет пагинацию и количество комментариев к каждому посту.
    """
    author = get_object_or_404(User, username=username)
    if request.user == author:
        queryset = get_posts_queryset(filter_published=False,
                                      annotate_count=True)
    else:
        queryset = get_posts_queryset(filter_published=True,
                                      annotate_count=True)
    posts = queryset.filter(author=author)
    paginator = Paginator(posts, settings.POSTS_PER_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'users/profile.html',
                  {'author': author, 'page_obj': page_obj})


def registration(request):
    """
    Регистрация нового пользователя.

    При GET-запросе отображает пустую форму регистрации.
    При POST-запросе валидирует данные, создаёт пользователя и
    перенаправляет на страницу входа.
    """
    form = RegistrationForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('login')
    return render(request, 'registration/registration_form.html',
                  {'form': form})


@login_required
def profile_edit(request, username):
    """
    Редактирование профиля пользователя.
    Доступно только владельцу профиля.
    """
    if request.user.username != username:
        return redirect('profile', username=request.user.username)
    form = ProfileEditForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('profile', username=request.user.username)
    return render(request, 'users/profile_edit.html', {'form': form})
