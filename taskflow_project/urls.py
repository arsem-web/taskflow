from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Auth
    path('', views.login_view, name='login'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Workspaces
    path('workspaces/', views.workspace_list, name='workspace_list'),
    path('workspaces/create/', views.workspace_create, name='workspace_create'),
    path('workspaces/<int:workspace_id>/', views.workspace_detail, name='workspace_detail'),
    path('workspaces/<int:workspace_id>/edit/', views.workspace_edit, name='workspace_edit'),
    path('workspaces/<int:workspace_id>/delete/', views.workspace_delete, name='workspace_delete'),
    
    # Projects
    path('workspaces/<int:workspace_id>/projects/create/', views.project_create, name='project_create'),
    path('projects/<int:project_id>/', views.project_detail, name='project_detail'),
    path('projects/<int:project_id>/edit/', views.project_edit, name='project_edit'),
    path('projects/<int:project_id>/delete/', views.project_delete, name='project_delete'),
    
    # Team Members
    path('projects/<int:project_id>/members/add/', views.add_team_member, name='add_team_member'),
    path('projects/<int:project_id>/members/<int:member_id>/remove/', views.remove_team_member, name='remove_team_member'),
    
    # Tasks
    path('projects/<int:project_id>/tasks/create/', views.task_create, name='task_create'),
    path('tasks/<int:task_id>/', views.task_detail, name='task_detail'),
    path('tasks/<int:task_id>/edit/', views.task_edit, name='task_edit'),
    path('tasks/<int:task_id>/delete/', views.task_delete, name='task_delete'),
    path('tasks/<int:task_id>/status/', views.update_task_status, name='update_task_status'),
    
    # Comments & Attachments
    path('tasks/<int:task_id>/comments/add/', views.add_comment, name='add_comment'),
    path('tasks/<int:task_id>/attachments/add/', views.add_attachment, name='add_attachment'),
    path('attachments/<int:attachment_id>/delete/', views.delete_attachment, name='delete_attachment'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)