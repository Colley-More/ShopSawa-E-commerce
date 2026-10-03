from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect
from django.urls import reverse


def register_view(request):
    next_url = request.POST.get('next') or request.GET.get('next') or reverse('products:list')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect(next_url)
    else:
        form = UserCreationForm()

    return render(request, 'registration/register.html', {'form': form, 'next': next_url})
