from django.db import models
from django.contrib.auth.models import User
from datetime import timedelta

class Profile(models.Model):
    ROLE_CHOICES = [
        ('executive', 'Executive'),
        ('trainer', 'Trainer'),
        ('student', 'Student'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone_number = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"
class Course(models.Model):
    name = models.CharField(max_length=100)
    duration_days = models.PositiveIntegerField(help_text="Total number of teaching days")

    def __str__(self):
        return self.name


class CourseDayPlan(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='day_plans')
    day_number = models.PositiveIntegerField()
    topic = models.CharField(max_length=200)

    class Meta:
        ordering = ['day_number']
        unique_together = ('course', 'day_number')

    def __str__(self):
        return f"{self.course.name} - Day {self.day_number}: {self.topic}"

class Trainer(models.Model):
    profile = models.OneToOneField(Profile, on_delete=models.CASCADE, related_name='trainer_info')
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='trainers')

    def __str__(self):
        return self.profile.user.get_full_name() or self.profile.user.username

    @property
    def name(self):
        return self.profile.user.get_full_name() or self.profile.user.username

    @property
    def email(self):
        return self.profile.user.email

    @property
    def phone_number(self):
        return self.profile.phone_number
    
class Batch(models.Model):
    name = models.CharField(max_length=100)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='batches')
    trainer = models.ForeignKey('Trainer', on_delete=models.SET_NULL, null=True, blank=True, related_name='batches')
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    def __str__(self):
        return self.name

    def generate_schedule(self):
        day_plans = self.course.day_plans.all().order_by('day_number')
        current_date = self.start_date

        holiday_dates = set(Holiday.objects.values_list('date', flat=True))

        for day_plan in day_plans:
            while current_date.weekday() in (5, 6) or current_date in holiday_dates:
                current_date += timedelta(days=1)

            BatchSchedule.objects.create(
                batch=self,
                course_day_plan=day_plan,
                scheduled_date=current_date,
            )
            current_date += timedelta(days=1)

        last_schedule = self.schedules.order_by('-scheduled_date').first()
        if last_schedule:
            self.end_date = last_schedule.scheduled_date
            self.save(update_fields=['end_date'])

    def get_progress(self):
        from datetime import date

        today = date.today()

        total_days = self.schedules.count()

        if total_days == 0:
            return {
                'expected_completed': 0,
                'actual_completed': 0,
                'status': 'No schedule',
                'percent_complete': 0,
            }

        completed_count = self.schedules.filter(
            status='completed'
        ).count()

        partial_count = self.schedules.filter(
            status='partially_completed'
        ).count()

        cancelled_count = self.schedules.filter(
            status='cancelled'
        ).count()


        actual_completed = completed_count + (partial_count * 0.5)


        expected_completed = self.schedules.filter(
            scheduled_date__lte=today
        ).count()


        # Calculate delay from cancelled + partial classes
        delay_days = cancelled_count + int(partial_count * 0.5)


        if delay_days > 0:
            status = f"{delay_days} Day(s) Behind Schedule"

        elif actual_completed > expected_completed:
            ahead = actual_completed - expected_completed
            status = f"{ahead} Day(s) Ahead of Schedule"

        else:
            status = "On Schedule"


        percent_complete = round(
            (actual_completed / total_days) * 100,
            1
        )


        return {
            'expected_completed': expected_completed,
            'actual_completed': actual_completed,
            'completed_count': completed_count,
            'partial_count': partial_count,
            'cancelled_count': cancelled_count,
            'status': status,
            'percent_complete': percent_complete,
        }

    
    def predict_completion_date(self):
        cancelled_count = self.schedules.filter(status='cancelled').count()
        partial_count = self.schedules.filter(status='partially_completed').count()

        import math
        extra_days_needed = cancelled_count + math.ceil(partial_count * 0.5)

        if extra_days_needed == 0:
            return self.end_date

        last_scheduled = self.schedules.order_by('-scheduled_date').first()
        if not last_scheduled:
            return self.end_date

        holiday_dates = set(Holiday.objects.values_list('date', flat=True))
        predicted_date = last_scheduled.scheduled_date

        days_added = 0
        while days_added < extra_days_needed:
            predicted_date += timedelta(days=1)
            if predicted_date.weekday() not in (5, 6) and predicted_date not in holiday_dates:
                days_added += 1

        return predicted_date
    def shift_schedule(self, from_schedule, direction='forward', days=1, include_self=True):
        """
        Shifts from_schedule (optional) and every later schedule by `days` working days.
        direction='forward' delays dates, 'backward' advances them (skips weekends/holidays).
        """
        holiday_dates = set(Holiday.objects.values_list('date', flat=True))
        step = 1 if direction == 'forward' else -1

        if include_self:
            affected = self.schedules.filter(
                course_day_plan__day_number__gte=from_schedule.course_day_plan.day_number
            )
        else:
            affected = self.schedules.filter(
                course_day_plan__day_number__gt=from_schedule.course_day_plan.day_number
            )

        affected = affected.order_by('course_day_plan__day_number')

        affected = list(affected.order_by('scheduled_date'))

        for schedule in affected:
            new_date = schedule.scheduled_date
            days_moved = 0
            while days_moved < days:
                new_date += timedelta(days=step)
                if new_date.weekday() not in (5, 6) and new_date not in holiday_dates:
                    days_moved += 1
            schedule.scheduled_date = new_date
            schedule.save(update_fields=['scheduled_date'])

        last_schedule = self.schedules.order_by('-scheduled_date').first()
        if last_schedule:
            self.end_date = last_schedule.scheduled_date
            self.save(update_fields=['end_date'])
    def auto_cancel_overdue(self):
        """
        Any schedule whose date has passed but is still 'pending' gets
        marked as cancelled, and the schedule shifts forward to compensate.
        """
        from datetime import date
        today = date.today()

        overdue = self.schedules.filter(status='pending', scheduled_date__lt=today).order_by('scheduled_date')

        for schedule in overdue:
            schedule.status = 'cancelled'
            schedule.reason = 'Auto-cancelled: date passed without update'
            schedule.save(update_fields=['status', 'reason'])
            self.shift_schedule(schedule, direction='forward', days=1, include_self=True)
    
class BatchSchedule(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('partially_completed', 'Partially Completed'),
        ('cancelled', 'Cancelled'),
    ]

    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='schedules')
    course_day_plan = models.ForeignKey(CourseDayPlan, on_delete=models.CASCADE)
    scheduled_date = models.DateField()
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='pending')
    reason = models.CharField(max_length=255, blank=True, help_text="Required if partially completed or cancelled")

    class Meta:
        ordering = ['scheduled_date']

    def __str__(self):
        return f"{self.batch.name} - {self.course_day_plan.topic} ({self.scheduled_date})"
    
class Student(models.Model):
    profile = models.OneToOneField(Profile, on_delete=models.CASCADE, related_name='student_info')
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')

    def __str__(self):
        return self.profile.user.get_full_name() or self.profile.user.username

    @property
    def name(self):
        return self.profile.user.get_full_name() or self.profile.user.username

    @property
    def email(self):
        return self.profile.user.email

    @property
    def phone_number(self):
        return self.profile.phone_number

class Holiday(models.Model):
    name = models.CharField(max_length=100)
    date = models.DateField(unique=True)

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.name} ({self.date})"