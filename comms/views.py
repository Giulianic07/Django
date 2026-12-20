
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .models import Post
from .forms import PostForm, CommentForm


# Your original Ivy Connect professional profiles
PROFESSIONALS = [
    {
        'id': 1,
        'name': 'Sarah Mitchell',
        'role': 'Senior UX Designer',
        'company': 'Salesforce',
        'field': 'Technology',
        'location': 'Indianapolis, IN',
        'bio': 'Turning complex problems into thoughtful experiences. Happy to help the next generation find their path in design.',
        'tags': ['UX / UI Design', 'Career advice'],
        'photo': '47'
    },
    {
        'id': 2,
        'name': 'James Robinson',
        'role': 'Software Engineer',
        'company': 'Eli Lilly and Company',
        'field': 'Technology',
        'location': 'Indianapolis, IN',
        'bio': 'Building meaningful things with code. Let’s talk software engineering, first jobs, and everything in between.',
        'tags': ['Software Development', 'Interview prep'],
        'photo': '12'
    },
    {
        'id': 3,
        'name': 'Dr. Emily Chen',
        'role': 'Registered Nurse · Clinical Educator',
        'company': 'IU Health',
        'field': 'Healthcare',
        'location': 'Bloomington, IN',
        'bio': 'Passionate about compassionate care and helping future healthcare professionals take their next step.',
        'tags': ['Nursing', 'Job shadowing'],
        'photo': '44'
    },
    {
        'id': 4,
        'name': 'Marcus Williams',
        'role': 'Founder & Business Strategist',
        'company': 'Forward Collective',
        'field': 'Business',
        'location': 'Fort Wayne, IN',
        'bio': 'Entrepreneur, community builder, and Ivy Tech alum. Here to make the world of business a little more accessible.',
        'tags': ['Entrepreneurship', 'Leadership'],
        'photo': '13'
    },
    {
        'id': 5,
        'name': 'Olivia Parker',
        'role': 'Marketing & Brand Manager',
        'company': 'High Alpha',
        'field': 'Creative Arts',
        'location': 'Indianapolis, IN',
        'bio': 'A storyteller at heart. Connecting creativity with strategy and helping new voices find their confidence.',
        'tags': ['Marketing', 'Portfolio reviews'],
        'photo': '49'
    },
    {
        'id': 6,
        'name': 'David Thompson',
        'role': 'Mechanical Engineer',
        'company': 'Cummins Inc.',
        'field': 'Engineering',
        'location': 'Columbus, IN',
        'bio': 'Engineering a more sustainable future. Always up for a conversation about how things work.',
        'tags': ['Engineering', 'Career advice'],
        'photo': '11'
    },
]

FIELDS = [
    'Technology',
    'Healthcare',
    'Business',
    'Engineering',
    'Creative Arts'
]


@login_required(login_url='login')
def post_list(request):
    posts = Post.objects.filter(
        published_date__lte=timezone.now()
    ).order_by('-published_date')

    query = request.GET.get('q', '').strip()
    field = request.GET.get('field', 'All fields')

    people = PROFESSIONALS

    if query:
        people = [
            p for p in people
            if query.lower() in ' '.join([
                p['name'],
                p['role'],
                p['company'],
                p['field'],
                p['bio'],
                ' '.join(p['tags'])
            ]).lower()
        ]

    if field != 'All fields':
        people = [
            p for p in people
            if p['field'] == field
        ]

    saved_ids = request.session.get('saved_profiles', [])

    return render(request, 'comms/post_list.html', {
        'posts': posts,
        'professionals': people,
        'fields': FIELDS,
        'selected_field': field,
        'query': query,
        'saved_ids': saved_ids
    })


@login_required(login_url='login')
def toggle_saved(request, profile_id):
    if request.method == 'POST' and any(
        p['id'] == profile_id for p in PROFESSIONALS
    ):
        saved = request.session.get('saved_profiles', [])

        if profile_id in saved:
            saved.remove(profile_id)
        else:
            saved.append(profile_id)

        request.session['saved_profiles'] = saved

    return redirect(request.POST.get('next', 'post_list'))


@login_required(login_url='login')
def saved_profiles(request):
    ids = request.session.get('saved_profiles', [])

    people = [
        p for p in PROFESSIONALS
        if p['id'] in ids
    ]

    return render(request, 'comms/saved_profiles.html', {
        'professionals': people
    })


@login_required(login_url='login')
def resources(request):
    return render(request, 'comms/resources.html')


@login_required(login_url='login')
def post_new(request):
    if request.method == 'POST':
        form = PostForm(request.POST)

        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.published_date = timezone.now()
            post.save()

            return redirect('post_detail', pk=post.pk)
    else:
        form = PostForm()

    return render(request, 'comms/post_edit.html', {
        'form': form
    })


@login_required(login_url='login')
def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)

    return render(request, 'comms/post_detail.html', {
        'post': post
    })


@login_required(login_url='login')
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if request.method == 'POST':
        form = PostForm(request.POST, instance=post)

        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.published_date = timezone.now()
            post.save()

            return redirect('post_detail', pk=post.pk)
    else:
        form = PostForm(instance=post)

    return render(request, 'comms/post_edit.html', {
        'form': form
    })


@login_required(login_url='login')
def post_draft_list(request):
    posts = Post.objects.filter(
        published_date__isnull=True
    ).order_by('created_data')

    return render(request, 'comms/post_draft_list.html', {
        'posts': posts
    })


@login_required(login_url='login')
def post_publish(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if request.method == 'POST':
        post.publish()

    return redirect('post_detail', pk=pk)


@login_required(login_url='login')
def post_remove(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if request.method == 'POST':
        post.delete()

    return redirect('post_list')


def logout_view(request):
    logout(request)
    return redirect('login')


class IvyLoginView(LoginView):
    template_name = 'registration/login.html'

    def form_valid(self, form):
        self.request.session['community_role'] = self.request.POST.get(
            'community_role', 'Student'
        )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('post_list')


class SignUpView(CreateView):
    form_class = UserCreationForm
    success_url = reverse_lazy('login')
    template_name = 'registration/signup.html'

    def form_valid(self, form):
        self.request.session['community_role'] = self.request.POST.get(
            'community_role', 'Student'
        )
        return super().form_valid(form)


@login_required(login_url='login')
def add_comment_to_post(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if request.method == 'POST':
        form = CommentForm(request.POST)

        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.save()

            return redirect('post_detail', pk=post.pk)
    else:
        form = CommentForm()

    return render(request, 'comms/add_comment_to_post.html', {
        'form': form
    })
