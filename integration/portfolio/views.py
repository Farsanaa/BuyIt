from uuid import uuid4
from django import forms
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.views import check_current_user_eligibility
from sellers.models import SellerProfile
from shop_profile import prepare_photo
from .stats import work_stats
from .models import Work, Photo, Interaction


class WorkForm(forms.ModelForm):
    class Meta:
        model = Work
        fields = ['name','description']
        labels = {'name':'Product name'}
        widgets = {'name':forms.TextInput(attrs={'placeholder':'Name your work'}),
                   'description':forms.Textarea(attrs={'rows':5,'placeholder':'Describe what you made'})}


def available():
    return Work.objects.filter(seller__is_active=True,seller__user__is_active=True)


def work_url(work):
    return reverse('view_work',args=[work.seller_id,work.pk])


@login_required(login_url='login')
def create(request):
    if not check_current_user_eligibility(request):
        return redirect('login')
    seller = SellerProfile.objects.filter(user=request.user,is_active=True).first()
    if not seller:
        return redirect(reverse('sellers:become_seller')+'?start=work')
    form = WorkForm(request.POST if request.method=='POST' else None)
    if request.method=='POST':
        files = request.FILES.getlist('photos')
        form.is_valid()
        if not 1 <= len(files) <= 5:
            form.add_error(None,'Choose one to five photos.')
        elif not form.errors:
            try:
                pictures = [prepare_photo(file,'work') for file in files]
            except forms.ValidationError as exc:
                form.add_error(None,exc)
        if not form.errors:
            stored = []
            try:
                with transaction.atomic():
                    work = form.save(commit=False)
                    work.seller = seller
                    work.save()
                    for data in pictures:
                        photo = Photo(work=work)
                        photo.image.save(uuid4().hex+'.jpg',ContentFile(data),save=False)
                        stored.append(photo.image)
                        photo.save()
            except Exception:
                for image in stored:
                    image.delete(save=False)
                raise
            return redirect(work_url(work))
    return render(request,'portfolio/create.html',{'form':form,'shop':seller})


@login_required(login_url='login')
def gallery(request, seller_id, pk=None):
    if not check_current_user_eligibility(request):
        return redirect('login')
    shop = get_object_or_404(SellerProfile,pk=seller_id,is_active=True,user__is_active=True)
    if pk is None:
        posts = work_stats(shop, totals=False)
        return render(request,'portfolio/gallery.html',{
            'shop':shop,
            'works':Paginator(posts.prefetch_related('photos'),12).get_page(request.GET.get('page')),
        })
    comments = Interaction.objects.filter(kind='comment',author__is_active=True).select_related('author').order_by('id')
    works = Work.objects.filter(seller=shop).annotate(
        likes=Count('interactions',filter=Q(interactions__kind='like')),
        liked=Exists(Interaction.objects.filter(work_id=OuterRef('pk'),kind='like',author=request.user))
    ).prefetch_related('photos', Prefetch('interactions',queryset=comments,to_attr='comments')).order_by('-pk')
    if pk is not None:
        works = [get_object_or_404(works,pk=pk)]
    return render(request,'portfolio/gallery.html',{'shop':shop,'single':pk is not None,
                  'works':Paginator(works,8).get_page(request.GET.get('page'))})


@login_required(login_url='login')
@require_POST
def react(request, pk):
    if not check_current_user_eligibility(request):
        return HttpResponseForbidden()
    work = get_object_or_404(available(),pk=pk)
    action = request.POST.get('action')
    mine = work.interactions.filter(author=request.user,kind='like')
    if action in ('like','unlike'):
        if action=='like':
            work.interactions.get_or_create(author=request.user,kind='like')
        else:
            mine.delete()
        result = {'liked':action=='like','likes':work.interactions.filter(kind='like').count()}
    elif action=='comment':
        body = request.POST.get('body','').strip()
        if not body or len(body)>1000 or '\x00' in body:
            return HttpResponseBadRequest('Enter a comment of up to 1,000 characters.')
        entry = work.interactions.create(author=request.user,kind='comment',body=body)
        result = {'author':request.user.full_name,'body':entry.body}
    else:
        return HttpResponseBadRequest()
    if request.headers.get('Accept')=='application/json':
        return JsonResponse(result)
    return redirect(work_url(work))


@login_required(login_url='login')
@require_POST
@transaction.atomic
def delete_work(request, pk):
    if not check_current_user_eligibility(request):
        return HttpResponseForbidden()
    work = get_object_or_404(available().select_for_update(), pk=pk, seller__user=request.user)
    seller_id = work.seller_id
    images = [photo.image for photo in work.photos.all() if photo.image]
    work.delete()
    for image in images:
        transaction.on_commit(lambda image=image: image.delete(save=False), robust=True)
    return redirect('seller_works', seller_id)


def alerts(uid):
    events = Interaction.objects.filter(work__seller__user_id=uid,work__seller__is_active=True,
        author__is_active=True).exclude(author_id=uid).select_related('author','work').order_by('-id')[:8]
    return [dict(id=e.pk, sender=e.author.full_name, item=e.work.name, kind=e.kind,
                 preview=e.body[:90],url=work_url(e.work)) for e in events]
