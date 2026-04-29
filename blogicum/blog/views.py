from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import (ListView, DetailView, CreateView,
                                  UpdateView, DeleteView)
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.conf import settings
from django.db.models import Count
from .models import Post, Category, Comment
from .forms import PostForm, CommentForm


def get_posts_queryset(for_user=None):
    """Базовый кверисет постов для публичной части
    (опубликованные, дата не в будущем)."""
    qs = Post.objects.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True
    ).select_related('author', 'location', 'category')
    if for_user:
        qs = qs.filter(author=for_user)
    return qs


class IndexView(ListView):
    model = Post
    template_name = 'blog/index.html'
    paginate_by = settings.POSTS_PER_PAGE
    context_object_name = 'posts'

    def get_queryset(self):
        return get_posts_queryset().annotate(
            comment_count=Count('comments')).order_by('-pub_date')


# Страница категории
class CategoryPostsView(ListView):
    model = Post
    template_name = 'blog/category.html'
    paginate_by = settings.POSTS_PER_PAGE
    context_object_name = 'posts'

    def get_queryset(self):
        self.category = get_object_or_404(Category,
                                          slug=self.kwargs['category_slug'],
                                          is_published=True)
        return get_posts_queryset().filter(category=self.category).annotate(
            comment_count=Count('comments')).order_by('-pub_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


# Страница отдельного поста
class PostDetailView(DetailView):
    model = Post
    template_name = 'blog/detail.html'
    pk_url_kwarg = 'id'
    context_object_name = 'post'

    def get_queryset(self):
        # Для неавторизованных и не автора – только опубликованные
        post = get_object_or_404(Post, id=self.kwargs['id'])
        if self.request.user != post.author:
            return get_posts_queryset()
        else:
            return Post.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = CommentForm()
        context['comments'] = self.object.comments.all()
        return context


# Добавление комментария
@login_required
def add_comment(request, id):
    post = get_object_or_404(Post, id=id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
    return redirect('blog:post_detail', id=post.id)


# Редактирование комментария
class CommentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Comment
    form_class = CommentForm
    template_name = 'blog/comment_edit.html'
    pk_url_kwarg = 'comment_id'
    context_object_name = 'comment'

    def dispatch(self, request, *args, **kwargs):
        self.comment = get_object_or_404(Comment, pk=kwargs['comment_id'])
        if not request.user.is_authenticated:
            return redirect('blog:post_detail', id=self.comment.post.id)
        if not self.test_func():
            return redirect('blog:post_detail', id=self.comment.post.id)
        return super().dispatch(request, *args, **kwargs)

    def test_func(self):
        return self.request.user == self.comment.author

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.object.post.id])


# Удаление комментария
class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Comment
    pk_url_kwarg = 'comment_id'
    template_name = 'blog/comment_confirm_delete.html'
    context_object_name = 'comment'

    def dispatch(self, request, *args, **kwargs):
        self.comment = get_object_or_404(Comment, pk=kwargs['comment_id'])
        if not request.user.is_authenticated:
            return redirect('blog:post_detail', id=self.comment.post.id)
        if not self.test_func():
            return redirect('blog:post_detail', id=self.comment.post.id)
        return super().dispatch(request, *args, **kwargs)

    def test_func(self):
        return self.request.user == self.comment.author

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.object.post.id])


# Создание поста
class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        # Используем глобальный profile вместо users:profile
        return reverse('profile', args=[self.request.user.username])


# Редактирование поста
class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def handle_no_permission(self):
        # Редирект на страницу поста для любого отсутствия прав
        post = get_object_or_404(Post, pk=self.kwargs['post_id'])
        return redirect('blog:post_detail', id=post.id)

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.object.id])

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author


# Удаление поста
class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    pk_url_kwarg = 'post_id'
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('blog:index')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author
