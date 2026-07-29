from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import Profile, BatchSchedule, Course, Trainer, Student, Batch


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            try:
                role = user.profile.role
            except Profile.DoesNotExist:
                return redirect('executive_dashboard')

            if role == 'trainer':
                return redirect('trainer_dashboard')
            elif role == 'student':
                return redirect('student_dashboard')
            elif role == 'executive':
                return redirect('executive_dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'lms/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def trainer_dashboard(request):
    trainer = request.user.profile.trainer_info
    batches = trainer.batches.all()

    return render(request, 'lms/trainer_dashboard.html', {
        'trainer': trainer,
        'batches': batches,
    })

@login_required
def update_schedule(request, schedule_id):
    schedule = get_object_or_404(BatchSchedule, id=schedule_id)
    
    # Only allow updating active schedules
    if not schedule.is_active:
        messages.error(request, 'This schedule entry has already been rescheduled.')
        return redirect('trainer_dashboard')

    if request.method == 'POST':
        old_status = schedule.status
        new_status = request.POST.get('status')
        reason = request.POST.get('reason', '')

        # Validate reason for cancelled or partially_completed
        if new_status in ['cancelled', 'partially_completed'] and not reason:
            messages.error(request, f'Please provide a reason for marking as {new_status}.')
            return render(request, 'lms/update_schedule.html', {'schedule': schedule})

        # Update the current entry's status
        schedule.status = new_status
        schedule.reason = reason
        schedule.save()

        # For cancelled or partially_completed - reschedule
        if new_status in ['cancelled', 'partially_completed']:
            # Call reschedule_topic which will handle everything
            schedule.batch.reschedule_topic(schedule)
            messages.success(
                request, 
                f'Session marked as {new_status}. All subsequent sessions have been shifted forward by 1 day.'
            )
        
        # For completed - just mark as completed
        elif new_status == 'completed':
            messages.success(request, 'Session marked as completed.')
        
        # For pending or other statuses
        else:
            messages.success(request, f'Session status updated to {new_status}.')

        return redirect('trainer_dashboard')

    return render(request, 'lms/update_schedule.html', {'schedule': schedule})


@login_required
def student_dashboard(request):
    student = request.user.profile.student_info
    batch = student.batch
   
    progress = batch.get_progress() if batch else None
    predicted_end = batch.predict_completion_date() if batch else None
    return render(request, 'lms/student_dashboard.html', {
        'student': student,
        'batch': batch,
        'progress': progress,
        'predicted_end': predicted_end,
    })

def is_executive(user):
    try:
        return user.profile.role == 'executive'
    except Profile.DoesNotExist:
        return user.is_superuser


@login_required
@user_passes_test(is_executive)
def executive_dashboard(request):
    total_courses = Course.objects.count()
    total_trainers = Trainer.objects.count()
    total_students = Student.objects.count()
    total_batches = Batch.objects.count()

    batches = Batch.objects.all()
   
    batch_data = [{'batch': b, 'progress': b.get_progress(), 'predicted_end': b.predict_completion_date()} for b in batches]

    delayed_batches = [item for item in batch_data if 'Behind' in item['progress']['status']]

    trainers = Trainer.objects.all()
    trainer_data = []
    for trainer in trainers:
        trainer_data.append({
            'trainer': trainer,
            'assigned_batches': trainer.batches.count(),
            'completed': BatchSchedule.objects.filter(batch__trainer=trainer, status='completed').count(),
            'cancelled': BatchSchedule.objects.filter(batch__trainer=trainer, status='cancelled').count(),
            'partial': BatchSchedule.objects.filter(batch__trainer=trainer, status='partially_completed').count(),
        })

    return render(request, 'lms/executive_dashboard.html', {
        'total_courses': total_courses,
        'total_trainers': total_trainers,
        'total_students': total_students,
        'total_batches': total_batches,
        'batch_data': batch_data,
        'delayed_batches': delayed_batches,
        'trainer_data': trainer_data,
    })
from django.http import JsonResponse

def get_batches_by_course(request):
    course_id = request.GET.get('course_id')
    batches = Batch.objects.filter(course_id=course_id).values('id', 'name')
    return JsonResponse(list(batches), safe=False)