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
from .forms import PostForm, CommentForm, RegistrationForm
from .forms import UserForm

User = get_user_model()


def get_posts_queryset(filter_published=False, annotate_count=False):
    """Возвращает QuerySet публикаций с фильтрацией и аннотацией."""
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
    """Представление главной страницы со списком публикаций."""

    template_name = 'blog/index.html'
    paginate_by = settings.POSTS_PER_PAGE

    def get_queryset(self):
        return get_posts_queryset(filter_published=True, annotate_count=True)


class CategoryPostsView(ListView):
    """Представление страницы категории со списком публикаций."""

    template_name = 'blog/category.html'
    paginate_by = settings.POSTS_PER_PAGE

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
    """Представление детальной страницы публикации."""

    model = Post
    template_name = 'blog/detail.html'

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
    """Обрабатывает POST-запрос для создания нового комментария."""
    post = get_object_or_404(Post, pk=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
    return redirect('blog:post_detail', post_id=post.id)


class CommentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Представление для редактирования комментария."""

    model = Comment
    form_class = CommentForm
    template_name = 'blog/comment_edit.html'

    def get_object(self, queryset=None):
        return get_object_or_404(Comment, pk=self.kwargs['comment_id'],
                                 post_id=self.kwargs['post_id'])

    def test_func(self):
        return self.request.user == self.get_object().author

    def handle_no_permission(self):
        return redirect('blog:post_detail', post_id=self.kwargs['post_id'])

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Представление для удаления комментария."""

    model = Comment
    template_name = 'blog/comment_confirm_delete.html'

    def get_object(self, queryset=None):
        return get_object_or_404(Comment, pk=self.kwargs['comment_id'],
                                 post_id=self.kwargs['post_id'])

    def test_func(self):
        return self.request.user == self.get_object().author

    def handle_no_permission(self):
        return redirect('blog:post_detail', post_id=self.kwargs['post_id'])

    def get_success_url(self):
        # FIX: Добавлен префикс 'blog:'
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class PostCreateView(LoginRequiredMixin, CreateView):
    """Представление для создания новой публикации."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        # FIX: Добавлен префикс 'blog:'
        return reverse('blog:profile', args=[self.request.user.username])


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Представление для редактирования существующей публикации."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def handle_no_permission(self):
        return redirect('blog:post_detail', post_id=self.kwargs['post_id'])

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Представление для удаления публикации."""

    model = Post
    pk_url_kwarg = 'post_id'
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('blog:index')

    def handle_no_permission(self):
        return redirect('blog:post_detail', post_id=self.kwargs['post_id'])

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author


def profile(request, username):
    """Отображает страницу профиля пользователя с его публикациями."""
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
    """Обрабатывает форму регистрации нового пользователя."""
    form = RegistrationForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('login')
    return render(request, 'registration/registration_form.html',
                  {'form': form})


@login_required
def profile_edit(request):
    """Обрабатывает форму редактирования профиля авторизованного польз."""
    if request.method == 'POST':
        form = UserForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('blog:profile', username=request.user.username)
    else:
        form = UserForm(instance=request.user)
    return render(request, 'users/profile_edit.html', {'form': form})
