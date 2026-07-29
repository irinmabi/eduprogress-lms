from django import forms
from django.contrib import admin
from django.contrib.auth.models import User

from .models import Profile, Course, CourseDayPlan, Trainer, Batch, BatchSchedule, Student


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone_number')
    list_filter = ('role',)


class CourseDayPlanInline(admin.TabularInline):
    model = CourseDayPlan
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'duration_days')
    inlines = [CourseDayPlanInline]


class TrainerCreationForm(forms.ModelForm):
    name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=15, required=False)

    class Meta:
        model = Trainer
        fields = ['course']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['name'].initial = self.instance.profile.user.get_full_name()
            self.fields['email'].initial = self.instance.profile.user.email
            self.fields['phone_number'].initial = self.instance.profile.phone_number

    def save(self, commit=True):
        name = self.cleaned_data['name']
        email = self.cleaned_data['email']
        phone_number = self.cleaned_data['phone_number']

        if self.instance and self.instance.pk:
            # Editing an existing trainer — update the existing User/Profile
            profile = self.instance.profile
            user = profile.user
            user.first_name = name
            user.email = email
            user.save()
            profile.phone_number = phone_number
            profile.save()
        else:
            # Creating a new trainer — create User + Profile
            username = email.split('@')[0]
            user = User.objects.create_user(
                username=username,
                email=email,
                password='changeme123',  # default password, trainer should change it
                first_name=name,
            )
            profile = Profile.objects.create(user=user, role='trainer', phone_number=phone_number)

        trainer = super().save(commit=False)
        trainer.profile = profile
        if commit:
            trainer.save()
        return trainer


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    form = TrainerCreationForm
    list_display = ('name', 'email', 'phone_number', 'course')


class StudentCreationForm(forms.ModelForm):
    name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=15, required=False)

    class Meta:
        model = Student
        fields = ['course', 'batch']
    class Media:
        js = ('lms/student_admin.js',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['name'].initial = self.instance.profile.user.get_full_name()
            self.fields['email'].initial = self.instance.profile.user.email
            self.fields['phone_number'].initial = self.instance.profile.phone_number

    def save(self, commit=True):
        name = self.cleaned_data['name']
        email = self.cleaned_data['email']
        phone_number = self.cleaned_data['phone_number']

        if self.instance and self.instance.pk:
            # Editing an existing student — update the existing User/Profile
            profile = self.instance.profile
            user = profile.user
            user.first_name = name
            user.email = email
            user.save()
            profile.phone_number = phone_number
            profile.save()
        else:
            # Creating a new student — create User + Profile
            username = email.split('@')[0]
            user = User.objects.create_user(
                username=username,
                email=email,
                password='changeme123',
                first_name=name,
            )
            profile = Profile.objects.create(user=user, role='student', phone_number=phone_number)

        student = super().save(commit=False)
        student.profile = profile
        if commit:
            student.save()
        return student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    form = StudentCreationForm
    list_display = ('name', 'email', 'phone_number', 'course', 'batch')


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ('name', 'course', 'trainer', 'start_date', 'end_date')
    actions = ['regenerate_schedule']

    def save_model(self, request, obj, form, change):
        is_new = obj.pk is None
        super().save_model(request, obj, form, change)
        if is_new:
            obj.generate_schedule()

    def regenerate_schedule(self, request, queryset):
        for batch in queryset:
            batch.schedules.all().delete()  # clear old schedule first
            batch.generate_schedule()
        self.message_user(request, f"Regenerated schedule for {queryset.count()} batch(es).")
    regenerate_schedule.short_description = "Regenerate teaching schedule (clears existing status updates)"

@admin.register(BatchSchedule)
class BatchScheduleAdmin(admin.ModelAdmin):
    list_display = (
        'batch',
        'course_day_plan',
        'scheduled_date',
        'status',
        'reason',
    )

    list_filter = (
        'status',
        'batch',
    )

    search_fields = (
        'batch__name',
        'course_day_plan__topic',
        'reason',
    )

from .models import Profile, Course, CourseDayPlan, Trainer, Batch, BatchSchedule, Student, Holiday

@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('name', 'date')