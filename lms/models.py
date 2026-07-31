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
                is_active=True
            )
            current_date += timedelta(days=1)

        last_schedule = self.schedules.filter(is_active=True).order_by('-scheduled_date').first()
        if last_schedule:
            self.end_date = last_schedule.scheduled_date
            self.save(update_fields=['end_date'])

    def get_progress(self):
        from datetime import date

        today = date.today()
        total_days = self.course.day_plans.count()

        if total_days == 0:
            return {
                'expected_completed': 0,
                'actual_completed': 0,
                'status': 'No schedule',
                'percent_complete': 0,
            }

        completed_count = self.schedules.filter(
            status='completed',
            is_active=True
        ).count()

        partial_count = self.schedules.filter(
            status='partially_completed',
            is_active=True
        ).count()

        cancelled_count = self.schedules.filter(
            status='cancelled'
        ).count()

        all_partial_count = self.schedules.filter(
            status='partially_completed'
        ).count()

        pending_count = self.schedules.filter(
            status='pending',
            is_active=True
        ).count()

        actual_completed = completed_count + (partial_count * 0.5)

        expected_completed = self.schedules.filter(
            scheduled_date__lte=today,
            is_active=True
        ).count()

        delay_days = cancelled_count + (all_partial_count * 0.5)

        if delay_days > 0:
            delay_int = int(delay_days) if delay_days == int(delay_days) else int(delay_days) + 1
            status_text = f"{delay_int} Day(s) Behind Schedule"
        elif actual_completed > expected_completed:
            ahead = actual_completed - expected_completed
            ahead_int = int(ahead) if ahead == int(ahead) else int(ahead) + 1
            status_text = f"{ahead_int} Day(s) Ahead of Schedule"
        else:
            status_text = "On Schedule"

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
            'pending_count': pending_count,
            'delay_days': delay_days,
            'status': status_text,
            'percent_complete': percent_complete,
        }

    def predict_completion_date(self):
        last_schedule = self.schedules.filter(is_active=True).order_by('-scheduled_date').first()
        return last_schedule.scheduled_date if last_schedule else self.end_date

    def reschedule_topic(self, schedule):
        """
        Reschedule a topic and create a new entry while preserving history
        """
        # Only skip if the schedule is not active (already historical)
        if not schedule.is_active:
            print(f"⚠️ Day {schedule.course_day_plan.day_number} is not active - skipping")
            return None
        
        # Don't skip based on is_rescheduled - allow re-rescheduling
        # if schedule.is_rescheduled:
        #     print(f"⚠️ Day {schedule.course_day_plan.day_number} is already rescheduled - skipping")
        #     return None
        
        holiday_dates = set(Holiday.objects.values_list('date', flat=True))
        
        # Get all active schedules ordered by day number
        all_active = self.schedules.filter(is_active=True).order_by('course_day_plan__day_number')
        all_active = list(all_active)
        
        # Find the index of the current schedule
        current_index = None
        for i, s in enumerate(all_active):
            if s.id == schedule.id:
                current_index = i
                break
        
        if current_index is None:
            print("❌ Schedule not found in active list")
            return None
        
        # Get schedules after this one (these will need to shift)
        later_schedules = all_active[current_index + 1:]
        
        # Find the next available working date
        new_date = schedule.scheduled_date
        day_counter = 1
        while True:
            new_date += timedelta(days=1)
            if new_date.weekday() not in (5, 6) and new_date not in holiday_dates:
                break
            day_counter += 1
            if day_counter > 365:
                break
        
        # Mark old entry as inactive
        old_date = schedule.scheduled_date
        schedule.is_active = False
        schedule.is_rescheduled = True
        schedule.save(update_fields=['is_active', 'is_rescheduled'])
        
        # Determine the original entry (keep track of the very first one)
        original_entry = schedule.original_entry if schedule.original_entry else schedule
        
        # Create new schedule entry with new date
        new_schedule = BatchSchedule.objects.create(
            batch=self,
            course_day_plan=schedule.course_day_plan,
            scheduled_date=new_date,
            status='pending',
            reason='',
            is_rescheduled=True,
            is_active=True,
            original_entry=original_entry,  # Always point to the original
        )
        
        print(f"✅ Rescheduled Day {schedule.course_day_plan.day_number} from {old_date} to {new_date}")
        
        # Shift all subsequent schedules forward
        # We need to ensure each day gets a unique date
        current_date = new_date
        for later_schedule in later_schedules:
            # Move to next working day
            current_date += timedelta(days=1)
            while current_date.weekday() in (5, 6) or current_date in holiday_dates:
                current_date += timedelta(days=1)
            
            # Deactivate old entry
            old_later_date = later_schedule.scheduled_date
            later_schedule.is_active = False
            later_schedule.is_rescheduled = True
            later_schedule.save(update_fields=['is_active', 'is_rescheduled'])
            
            # Determine original entry (keep track of the very first one)
            later_original = later_schedule.original_entry if later_schedule.original_entry else later_schedule
            
            # Create new entry with shifted date
            BatchSchedule.objects.create(
                batch=self,
                course_day_plan=later_schedule.course_day_plan,
                scheduled_date=current_date,
                status=later_schedule.status,
                reason=later_schedule.reason,
                is_rescheduled=True,
                is_active=True,
                original_entry=later_original
            )
            
            print(f"  Day {later_schedule.course_day_plan.day_number}: {old_later_date} -> {current_date}")
        
        # Update the batch end date
        self.update_end_date()
        
        return new_schedule
    
    def shift_schedule_forward(self, from_day, days_to_shift=1, holiday_dates=None):
        """
        Shift all active schedules after a specific day forward
        """
        if holiday_dates is None:
            holiday_dates = set(Holiday.objects.values_list('date', flat=True))
        
        # Get all active schedules after the given day
        affected_schedules = self.schedules.filter(
            course_day_plan__day_number__gt=from_day,
            is_active=True
        ).order_by('course_day_plan__day_number')
        
        affected_schedules = list(affected_schedules)
        
        print(f"🔄 Shifting {len(affected_schedules)} schedules after day {from_day}")
        
        for schedule in affected_schedules:
            old_date = schedule.scheduled_date
            schedule.is_active = False
            schedule.is_rescheduled = True
            schedule.save(update_fields=['is_active', 'is_rescheduled'])
            
            new_date = old_date
            days_moved = 0
            
            while days_moved < days_to_shift:
                new_date += timedelta(days=1)
                if new_date.weekday() not in (5, 6) and new_date not in holiday_dates:
                    days_moved += 1
            
            original_entry = schedule.original_entry if schedule.original_entry else schedule
            
            BatchSchedule.objects.create(
                batch=self,
                course_day_plan=schedule.course_day_plan,
                scheduled_date=new_date,
                status=schedule.status,
                reason=schedule.reason,
                is_rescheduled=True,
                is_active=True,
                original_entry=original_entry
            )
            
            print(f"  Day {schedule.course_day_plan.day_number}: {old_date} -> {new_date}")
        
        self.update_end_date()

    def update_end_date(self):
        """Update the batch end date based on the last active schedule"""
        last_schedule = self.schedules.filter(is_active=True).order_by('-scheduled_date').first()
        if last_schedule:
            self.end_date = last_schedule.scheduled_date
            self.save(update_fields=['end_date'])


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
    is_rescheduled = models.BooleanField(default=False)
    
    # NEW FIELDS
    is_active = models.BooleanField(default=True)  # To track current/latest schedule
    original_entry = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='rescheduled_entries')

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