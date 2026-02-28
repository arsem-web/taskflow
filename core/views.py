
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from .models import Workspace, Project, Task, Comment, Attachment, TeamMember
from .forms import (
    RegisterForm, WorkspaceForm, ProjectForm, 
    TaskForm, CommentForm, TeamMemberForm
)

# Authentication Views
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'core/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'core/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('login')

# Dashboard
@login_required
def dashboard(request):
    # Get user's projects
    memberships = TeamMember.objects.filter(user=request.user)
    projects = [m.project for m in memberships]
    
    # Get tasks
    assigned_tasks = Task.objects.filter(assigned_to=request.user)
    created_tasks = Task.objects.filter(created_by=request.user)
    
    # Statistics
    stats = {
        'total_projects': len(projects),
        'assigned_tasks': assigned_tasks.count(),
        'todo': assigned_tasks.filter(status='todo').count(),
        'in_progress': assigned_tasks.filter(status='in_progress').count(),
        'done': assigned_tasks.filter(status='done').count(),
    }
    
    context = {
        'projects': projects[:5],
        'recent_tasks': assigned_tasks.order_by('-created_at')[:5],
        'stats': stats,
    }
    return render(request, 'core/dashboard.html', context)

# Workspace Views
@login_required
def workspace_list(request):
    workspaces = Workspace.objects.filter(created_by=request.user)
    return render(request, 'core/workspace_list.html', {'workspaces': workspaces})

@login_required
def workspace_create(request):
    if request.method == 'POST':
        form = WorkspaceForm(request.POST)
        if form.is_valid():
            workspace = form.save(commit=False)
            workspace.created_by = request.user
            workspace.save()
            messages.success(request, 'Workspace created!')
            return redirect('workspace_detail', workspace.id)
    else:
        form = WorkspaceForm()
    return render(request, 'core/workspace_form.html', {'form': form, 'title': 'Create Workspace'})

@login_required
def workspace_detail(request, workspace_id):
    workspace = get_object_or_404(Workspace, id=workspace_id, created_by=request.user)
    projects = workspace.projects.all()
    return render(request, 'core/workspace_detail.html', {'workspace': workspace, 'projects': projects})

@login_required
def workspace_edit(request, workspace_id):
    workspace = get_object_or_404(Workspace, id=workspace_id, created_by=request.user)
    if request.method == 'POST':
        form = WorkspaceForm(request.POST, instance=workspace)
        if form.is_valid():
            form.save()
            messages.success(request, 'Workspace updated!')
            return redirect('workspace_detail', workspace.id)
    else:
        form = WorkspaceForm(instance=workspace)
    return render(request, 'core/workspace_form.html', {'form': form, 'title': 'Edit Workspace'})

@login_required
def workspace_delete(request, workspace_id):
    workspace = get_object_or_404(Workspace, id=workspace_id, created_by=request.user)
    if request.method == 'POST':
        workspace.delete()
        messages.success(request, 'Workspace deleted!')
        return redirect('workspace_list')
    return render(request, 'core/workspace_confirm_delete.html', {'object': workspace})

# Project Views
@login_required
def project_create(request, workspace_id):
    workspace = get_object_or_404(Workspace, id=workspace_id, created_by=request.user)
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.workspace = workspace
            project.created_by = request.user
            project.save()
            # Add creator as admin
            TeamMember.objects.create(user=request.user, project=project, role='admin')
            messages.success(request, 'Project created!')
            return redirect('project_detail', project.id)
    else:
        form = ProjectForm()
    return render(request, 'core/project_form.html', {'form': form, 'workspace': workspace, 'title': 'Create Project'})

@login_required
def project_detail(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    # Check access
    if not TeamMember.objects.filter(user=request.user, project=project).exists():
        messages.error(request, 'Access denied!')
        return redirect('dashboard')
    
    membership = TeamMember.objects.get(user=request.user, project=project)
    tasks = project.tasks.all()
    members = project.members.all()
    
    context = {
        'project': project,
        'tasks': tasks,
        'members': members,
        'is_admin': membership.role == 'admin',
        'can_edit': membership.role in ['admin', 'editor'],
    }
    return render(request, 'core/project_detail.html', context)

@login_required
def project_edit(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    # Check admin
    if not TeamMember.objects.filter(user=request.user, project=project, role='admin').exists():
        messages.error(request, 'Permission denied!')
        return redirect('project_detail', project.id)
    
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, 'Project updated!')
            return redirect('project_detail', project.id)
    else:
        form = ProjectForm(instance=project)
    return render(request, 'core/project_form.html', {'form': form, 'project': project, 'title': 'Edit Project'})

@login_required
def project_delete(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if not TeamMember.objects.filter(user=request.user, project=project, role='admin').exists():
        messages.error(request, 'Permission denied!')
        return redirect('project_detail', project.id)
    
    if request.method == 'POST':
        workspace_id = project.workspace.id
        project.delete()
        messages.success(request, 'Project deleted!')
        return redirect('workspace_detail', workspace_id)
    return render(request, 'core/project_confirm_delete.html', {'object': project})

# Team Member Views
@login_required
def add_team_member(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if not TeamMember.objects.filter(user=request.user, project=project, role='admin').exists():
        messages.error(request, 'Permission denied!')
        return redirect('project_detail', project.id)
    
    if request.method == 'POST':
        form = TeamMemberForm(request.POST)
        if form.is_valid():
            member = form.save(commit=False)
            member.project = project
            if not TeamMember.objects.filter(user=member.user, project=project).exists():
                member.save()
                messages.success(request, f'{member.user.username} added!')
            else:
                messages.error(request, 'User already a member!')
            return redirect('project_detail', project.id)
    else:
        form = TeamMemberForm()
    return render(request, 'core/add_member.html', {'form': form, 'project': project})

@login_required
def remove_team_member(request, project_id, member_id):
    project = get_object_or_404(Project, id=project_id)
    member = get_object_or_404(TeamMember, id=member_id, project=project)
    
    if not TeamMember.objects.filter(user=request.user, project=project, role='admin').exists():
        messages.error(request, 'Permission denied!')
        return redirect('project_detail', project.id)
    
    if member.user == request.user:
        messages.error(request, 'Cannot remove yourself!')
        return redirect('project_detail', project.id)
    
    if request.method == 'POST':
        member.delete()
        messages.success(request, f'{member.user.username} removed!')
        return redirect('project_detail', project.id)
    return render(request, 'core/remove_member.html', {'project': project, 'member': member})

# Task Views
@login_required
def task_create(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    membership = TeamMember.objects.filter(user=request.user, project=project).first()
    
    if not membership or membership.role == 'viewer':
        messages.error(request, 'Permission denied!')
        return redirect('project_detail', project.id)
    
    if request.method == 'POST':
        form = TaskForm(request.POST, project=project)
        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.created_by = request.user
            task.save()
            messages.success(request, 'Task created!')
            return redirect('task_detail', task.id)
    else:
        form = TaskForm(project=project)
    return render(request, 'core/task_form.html', {'form': form, 'project': project, 'title': 'Create Task'})

@login_required
def task_detail(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if not TeamMember.objects.filter(user=request.user, project=task.project).exists():
        messages.error(request, 'Access denied!')
        return redirect('dashboard')
    
    membership = TeamMember.objects.get(user=request.user, project=task.project)
    comments = task.comments.all()
    attachments = task.attachments.all()
    
    context = {
        'task': task,
        'comments': comments,
        'attachments': attachments,
        'comment_form': CommentForm(),
        'can_edit': membership.role in ['admin', 'editor'],
    }
    return render(request, 'core/task_detail.html', context)

@login_required
def task_edit(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    membership = TeamMember.objects.filter(user=request.user, project=task.project).first()
    
    if not membership or membership.role == 'viewer':
        messages.error(request, 'Permission denied!')
        return redirect('task_detail', task.id)
    
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, project=task.project)
        if form.is_valid():
            form.save()
            messages.success(request, 'Task updated!')
            return redirect('task_detail', task.id)
    else:
        form = TaskForm(instance=task, project=task.project)
    return render(request, 'core/task_form.html', {'form': form, 'task': task, 'title': 'Edit Task'})

@login_required
def task_delete(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    membership = TeamMember.objects.filter(user=request.user, project=task.project).first()
    
    if not membership or membership.role == 'viewer':
        messages.error(request, 'Permission denied!')
        return redirect('task_detail', task.id)
    
    if request.method == 'POST':
        project_id = task.project.id
        task.delete()
        messages.success(request, 'Task deleted!')
        return redirect('project_detail', project_id)
    return render(request, 'core/task_confirm_delete.html', {'object': task})

@login_required
def update_task_status(request, task_id):
    if request.method == 'POST':
        task = get_object_or_404(Task, id=task_id)
        membership = TeamMember.objects.filter(user=request.user, project=task.project).first()
        
        if not membership or membership.role == 'viewer':
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        new_status = request.POST.get('status')
        if new_status in dict(Task.STATUS_CHOICES):
            task.status = new_status
            task.save()
            return JsonResponse({'success': True})
    return JsonResponse({'error': 'Invalid request'}, status=400)

# Comment Views
@login_required
def add_comment(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if not TeamMember.objects.filter(user=request.user, project=task.project).exists():
        messages.error(request, 'Access denied!')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            comment.author = request.user
            comment.save()
            messages.success(request, 'Comment added!')
    return redirect('task_detail', task.id)

# Attachment Views
@login_required
def add_attachment(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    membership = TeamMember.objects.filter(user=request.user, project=task.project).first()
    
    if not membership or membership.role == 'viewer':
        messages.error(request, 'Permission denied!')
        return redirect('task_detail', task.id)
    
    if request.method == 'POST' and request.FILES.get('file'):
        attachment = Attachment.objects.create(
            file=request.FILES['file'],
            task=task,
            uploaded_by=request.user
        )
        messages.success(request, 'File uploaded!')
    return redirect('task_detail', task.id)

@login_required
def delete_attachment(request, attachment_id):
    attachment = get_object_or_404(Attachment, id=attachment_id)
    task = attachment.task
    
    if not TeamMember.objects.filter(user=request.user, project=task.project, role='admin').exists():
        messages.error(request, 'Permission denied!')
        return redirect('task_detail', task.id)
    
    if request.method == 'POST':
        attachment.delete()
        messages.success(request, 'Attachment deleted!')
    return redirect('task_detail', task.id)