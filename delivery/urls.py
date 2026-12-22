from django.urls import path
from . import views
from . import api

urlpatterns = [
    path('api/csrf/', api.csrf_token, name='api_csrf'),
    path('api/session/', api.current_session, name='api_session'),
    path('api/auth/signup/', api.signup, name='api_signup'),
    path('api/auth/login/', api.signin, name='api_signin'),
    path('api/auth/logout/', api.signout, name='api_signout'),
    path('api/jobs/', api.jobs, name='api_jobs'),
    path('api/jobs/<int:job_id>/', api.job_detail, name='api_job_detail'),
    path('api/jobs/<int:job_id>/save/', api.save_job, name='api_save_job'),
    path('api/jobs/<int:job_id>/apply/', api.apply_job, name='api_apply_job'),
    path('api/saved-jobs/', api.saved_jobs, name='api_saved_jobs'),
    path(
        'api/saved-jobs/<int:saved_id>/remove/',
        api.remove_saved_job,
        name='api_remove_saved_job',
    ),
    path(
        'api/applications/',
        api.applications,
        name='api_applications',
    ),
    path(
        'api/applications/<int:application_id>/resume/',
        api.application_resume,
        name='api_application_resume',
    ),
    path('api/admin-dashboard/', api.admin_dashboard, name='api_admin_dashboard'),
    path('api/admin/candidates/', api.admin_candidates, name='api_admin_candidates'),
    path('api/admin/jobs/', api.admin_jobs, name='api_admin_jobs'),
    path('api/admin/jobs/<int:job_id>/', api.admin_jobs, name='api_admin_job'),
    path('api/admin/jobs/create/', api.create_job, name='api_create_job'),
    path('api/admin/jobs/<int:job_id>/update/', api.update_job, name='api_update_job'),
    path('api/admin/jobs/<int:job_id>/delete/', api.delete_job, name='api_delete_job'),
    path('api/jobs/<int:job_id>/add-opening/', api.add_opening, name='api_add_opening'),
    path('', views.index, name='index'),
    path('open_signup', views.open_signup, name="open_signup"),
    path('signup', views.signup, name="signup"),
    path('open_signin', views.open_signin, name="open_signin"),
    path('signin', views.signin, name="signin"),
    path('signout', views.signout, name="signout"),

    #admin urls
    path('admin_home', views.admin_home, name="admin_home"),
    path('open_add_job', views.open_add_job, name="open_add_job"),
    path('add_job', views.add_job, name="add_job"),
    path('show_job', views.show_job, name="show_job"),
    path('candidate_profiles/', views.admin_candidates, name='admin_candidates'),
    path('candidate_profiles/<int:job_id>/', views.admin_candidates, name='job_candidates'),
    path('open_update_job/<int:job_id>', views.open_update_job, name="open_update_job"),
    path('update_job/<int:job_id>', views.update_job, name="update_job"),
    path('delete_job/<int:job_id>', views.delete_job, name="delete_job"),

    #user urls
    path('job_seeker_home/<str:username>', views.job_seeker_home, name="job_seeker_home"),
    path('job_details/<int:job_id>/<str:username>/', views.job_details, name="job_details"),
    path('save_job/<int:job_id>/<str:username>/', views.save_job, name="save_job"),
    path('saved_jobs/<str:username>/', views.saved_jobs, name='saved_jobs'),
    path('remove_saved_job/<int:saved_id>/<str:username>/', views.remove_saved_job, name='remove_saved_job'),
    path('apply_job/<int:job_id>/<str:username>/', views.apply_job, name="apply_job"),
    path('application_history/<str:username>/', views.application_history, name='application_history'),
]