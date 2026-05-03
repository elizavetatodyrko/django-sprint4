from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import (ListView, DetailView,
                                  CreateView, UpdateView, DeleteView)
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.conf import settings
from django.db.models import Count
from django.http import Http404
from django.utils.functional import cached_property
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model

from .models import Post, Category, Comment
from .forms import PostForm, CommentForm, RegistrationForm, ProfileEditForm

User = get_user_model()


def get_posts_queryset(filter_published=False, annotate_count=False):
    """
    Возвращает базовый QuerySet для постов с оптимизацией select_related.
    Если filter_published=True — применяет фильтры: is_published=True,
    pub_date__lte=timezone.now(), category__is_published=True.
    Если annotate_count=True — добавляет аннотацию comment_count и сортировку.
    """
    qs = Post.objects.select_related('author', 'location', 'category')
    if filter_published:
        qs = qs.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True
        )
    if annotate_count:
        qs = qs.annotate(comment_count=Count('comments')).order_by('-pub_date')
    return qs


class IndexView(ListView):
    """Главная страница: список опубликованных постов."""

    template_name = 'blog/index.html'
    paginate_by = settings.POSTS_PER_PAGE
    context_object_name = 'posts'

    def get_queryset(self):
        return get_posts_queryset(filter_published=True, annotate_count=True)


class CategoryPostsView(ListView):
    """Страница категории: посты выбранной категории (опубликованные)."""

    template_name = 'blog/category.html'
    paginate_by = settings.POSTS_PER_PAGE
    context_object_name = 'posts'

    @cached_property
    def category(self):
        return get_object_or_404(Category, slug=self.kwargs['category_slug'],
                                 is_published=True)

    def get_queryset(self):
        return get_posts_queryset(filter_published=True,
                                  annotate_count=True).filter(
                                      category=self.category)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


class PostDetailView(DetailView):
    """Страница отдельного поста. Доступ к постам только у автора."""

    model = Post
    template_name = 'blog/detail.html'
    pk_url_kwarg = 'post_id'
    context_object_name = 'post'

    def get_object(self, queryset=None):
        post = get_object_or_404(Post, pk=self.kwargs['post_id'])
        if (self.request.user != post.author
            and (not post.is_published
                 or not post.category.is_published
                 or post.pub_date > timezone.now())):
            raise Http404
        return post

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = CommentForm()
        context['comments'] = self.object.comments.select_related(
            'author').all()
        return context


@login_required
def add_comment(request, post_id):
    """Добавление комментария к посту."""
    post = get_object_or_404(Post, pk=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
    return redirect('post_detail', post_id=post.id)


class CommentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование комментария (только автор)."""

    model = Comment
    form_class = CommentForm
    template_name = 'blog/comment_edit.html'
    pk_url_kwarg = 'comment_id'
    context_object_name = 'comment'

    def get_object(self, queryset=None):
        return get_object_or_404(Comment, pk=self.kwargs['comment_id'],
                                 post_id=self.kwargs['post_id'])

    def test_func(self):
        return self.request.user == self.get_object().author

    def handle_no_permission(self):
        return redirect('post_detail', post_id=self.kwargs['post_id'])

    def get_success_url(self):
        return reverse('post_detail', args=[self.kwargs['post_id']])


class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление комментария (только автор)."""

    model = Comment
    template_name = 'blog/comment_confirm_delete.html'
    pk_url_kwarg = 'comment_id'
    context_object_name = 'comment'

    def get_object(self, queryset=None):
        return get_object_or_404(Comment, pk=self.kwargs['comment_id'],
                                 post_id=self.kwargs['post_id'])

    def test_func(self):
        return self.request.user == self.get_object().author

    def handle_no_permission(self):
        return redirect('post_detail', post_id=self.kwargs['post_id'])

    def get_success_url(self):
        return reverse('post_detail', args=[self.kwargs['post_id']])


class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание нового поста (только авторизованные)."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('profile', args=[self.request.user.username])


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование поста (только автор)."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def handle_no_permission(self):
        return redirect('post_detail', post_id=self.kwargs['post_id'])

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def get_success_url(self):
        return reverse('post_detail', args=[self.kwargs['post_id']])


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Удаление поста (только автор)."""

    model = Post
    pk_url_kwarg = 'post_id'
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('index')

    def handle_no_permission(self):
        return redirect('post_detail', post_id=self.kwargs['post_id'])

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author


def profile(request, username):
    """Страница профиля пользователя."""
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
    """Регистрация нового пользователя."""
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
