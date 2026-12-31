"""Shop artwork and academic choices for the integration."""
from io import BytesIO
from pathlib import Path
import os
import tempfile

from PIL import Image, ImageOps
from django.conf import settings
from django.core.cache import cache
from django.core.files.storage import default_storage
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from accounts.views import student_academic
from sellers.forms import SellerProfileForm
from sellers.models import SellerProfile
from sellers.views import check_seller_eligibility

COURSES = {
    'CS': {'UG':['BCA','CS','AI'], 'PG':['MCA','MSc CS']},
    'Commerce': {'UG':['BBA','BCOM-FINANCE','BCOM-CA','BCOM'], 'PG':['MBA','MCom']},
    'Physics': {'UG':['BSc Physics'], 'PG':['MSc Physics']},
    'JMC': {'UG':['BA JMC'], 'PG':['MA JMC']},
    'Chemistry': {'UG':['BSc Chemistry'], 'PG':['MSc Chemistry']},
    'Arabic': {'UG':['BSc Arabic'], 'PG':['MA Arabic']},
    'English': {'UG':['BSc English'], 'PG':['MA English']},
    'Mathematics': {'UG':['BSc Mathematics'], 'PG':['MSc Mathematics']},
    'Psychology': {'UG':['BSc Psychology'], 'PG':['Clinical Psychology','MSc Psychology']},
}
CHOICES = {
    'department': ('Department', list(COURSES)),
    'level': ('Study level', ['UG','PG']),
    'course': ('Course', [c for levels in COURSES.values() for group in levels.values() for c in group]),
    'semester': ('Semester', ['1st sem','2nd sem','3rd sem','4th sem','5th sem','6th sem']),
}


def courses_for(data):
    return COURSES.get(data.get('department'),{}).get(data.get('level'),[])


def academic_fields(values):
    return [dict(key=k,label=label,options=courses_for(values) if k=='course' else options,
                 value=values.get(k,''),catalog=COURSES if k=='course' else None)
            for k,(label,options) in CHOICES.items()]


def academics(user):
    student = getattr(user,'student_details',None)
    if not student:
        return {}
    values = {'department':student.department}
    parts = student.class_name.split(' · ')
    if len(parts)==3 and parts[0] in CHOICES['level'][1]:
        values.update(level=parts[0],course=parts[1],semester=parts[2])
    elif student.class_name in CHOICES['course'][1]:
        values['course'] = student.class_name
    else:
        values['legacy'] = student.class_name
    return values


def course_record(data):
    # Keep the existing StudentDetails schema and the original sign-up transaction.
    if data.get('course') in courses_for(data) and data.get('semester') in CHOICES['semester'][1]:
        return ' · '.join(data[key] for key in ('level','course','semester'))
    return ''


def academic_step(request):
    if request.method == 'POST':
        request.POST = request.POST.copy()
        request.POST['class_name'] = course_record(request.POST)
    return student_academic(request)


def shop_prefix(shop):
    return f'shops/{shop.pk}-{shop.user_id}/'


def artwork(shop):
    if settings.SHARED_MEDIA:
        from botocore.exceptions import BotoCoreError, ClientError
        prefix = shop_prefix(shop)
        cached = cache.get(prefix)
        if cached is not None:
            return cached
        try:
            result = default_storage.connection.meta.client.list_objects_v2(
                Bucket=settings.AWS_STORAGE_BUCKET_NAME, Prefix=prefix)
        except (BotoCoreError, ClientError):
            return {}
        urls = {}
        for item in result.get('Contents', []):
            name = item['Key']
            if name in (prefix+'avatar.jpg', prefix+'cover.jpg'):
                version = item['ETag'].strip('"')
                urls[Path(name).stem] = default_storage.url(name) + '?v=' + version
        cache.set(prefix, urls, 30)
        return urls
    urls = {}
    for key in ('avatar','cover'):
        name = f'shops/{shop.pk}-{shop.user_id}/{key}.jpg'
        file = Path(settings.MEDIA_ROOT) / name
        if file.is_file():
            urls[key] = f'{settings.MEDIA_URL}{name}?v={file.stat().st_mtime_ns}'
    return urls


def prepare_photo(upload, key):
    if upload.size > 5*1024*1024:
        raise ValidationError('Choose an image no larger than 5 MB.')
    try:
        with Image.open(upload,formats=['JPEG','PNG','WEBP']) as source:
            if source.width*source.height > 20000000:
                raise ValidationError('Choose an image under 20 megapixels.')
            image = ImageOps.exif_transpose(source)
            image.thumbnail((640,640) if key=='avatar' else (1920,1200),Image.Resampling.LANCZOS)
            output = BytesIO()
            image.convert('RGB').save(output,'JPEG',quality=90)
            return output.getvalue()
    except (Image.DecompressionBombError,OSError,ValueError,SyntaxError) as exc:
        raise ValidationError('Choose a valid JPG, PNG or WebP image.') from exc


def store_photo(shop,key,content):
    if settings.SHARED_MEDIA:
        prefix = shop_prefix(shop)
        default_storage.bucket.put_object(Key=prefix+key+'.jpg', Body=content,
                                          ContentType='image/jpeg', CacheControl='no-cache')
        cache.delete(prefix)
        return
    folder = Path(settings.MEDIA_ROOT) / 'shops' / f'{shop.pk}-{shop.user_id}'
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as tmp:
        tmp.write(content)
    try:
        os.replace(tmp.name,folder / (key+'.jpg'))
    finally:
        Path(tmp.name).unlink(missing_ok=True)


@login_required(login_url='login')
def edit_shop(request):
    if not check_seller_eligibility(request):
        return redirect('login')
    shop = get_object_or_404(SellerProfile,user=request.user,is_active=True)
    info = academics(request.user)
    form = SellerProfileForm(request.POST if request.method=='POST' else None,instance=shop)
    if request.method=='POST' and form.is_valid():
        photos = {}
        record = academic_update(form,info,request.POST)
        for key in ('avatar','cover'):
            if key in request.FILES:
                try:
                    photos[key] = prepare_photo(request.FILES[key],key)
                except ValidationError as error:
                    form.add_error(None,error)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                save_academics(request,record)
                for key,content in photos.items():
                    store_photo(shop,key,content)
            return redirect('sellers:seller_profile',pk=shop.pk)
    return render(request,'sellers/edit_seller_profile.html',dict(form=form,seller=shop,
        artwork=artwork(shop),academic_fields=academic_fields(request.POST or info) if info else [],show_details=form.errors))


def academic_update(form,info,data):
    if not info or not any(key in data for key in CHOICES):
        return None
    initial = {k:info.get(k) if info.get(k) in options else '' for k,(_,options) in CHOICES.items()}
    if all(data.get(k,'')==v for k,v in initial.items()):
        return None
    record = course_record(data)
    if not record:
        form.add_error(None,'Choose a course matching your department and study level, and select a semester.')
    return record


def save_academics(request, record):
    if record:
        student = request.user.student_details
        student.department = request.POST['department']
        student.class_name = record
        student.save(update_fields=['department','class_name'])


@login_required(login_url='login')
def edit_member(request):
    from accounts.forms import EditProfileForm
    from accounts.views import check_current_user_eligibility
    from django.contrib import messages
    if not check_current_user_eligibility(request):
        return redirect('login')
    info = academics(request.user)
    # ModelForm validation mutates the instance even when another field fails.
    saved_name = request.user.full_name
    form = EditProfileForm(request.POST if request.method=='POST' else None,instance=request.user)
    if request.method=='POST' and form.is_valid():
        record = academic_update(form,info,request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                save_academics(request,record)
            messages.success(request,'Your profile was updated successfully!',extra_tags='profile-saved')
            return redirect('profile')
    parts = saved_name.split()
    initials = ''.join(word[0] for word in (parts[:1] + parts[-1:] if len(parts)>1 else parts))
    shop = SellerProfile.objects.filter(user=request.user,is_active=True).first()
    return render(request,'accounts/edit_profile.html',dict(form=form,
        saved_name=saved_name, initials=initials.upper(), academic=info,
        avatar=artwork(shop).get('avatar') if shop else None,
        academic_fields=academic_fields(request.POST or info) if info else []))
