from django.urls import path
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    path('', RedirectView.as_view(url='login/', permanent=False)),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('trainer/dashboard/', views.trainer_dashboard, name='trainer_dashboard'),
    path('trainer/schedule/<int:schedule_id>/update/', views.update_schedule, name='update_schedule'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('executive/dashboard/', views.executive_dashboard, name='executive_dashboard'),
    path('api/batches-by-course/', views.get_batches_by_course, name='batches_by_course'),
]


# https://eduprogress-lms.onrender.com/
# username : admin
# password : adm12345


# internal database url:  postgresql://eduprogress_user:kLRbMNTtJMGxLnE67acbXmk4aQWSQzyE@dpg-dafs4k740ujc73cnj6k0-a/eduprogress