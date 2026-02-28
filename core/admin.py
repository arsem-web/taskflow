from django.contrib import admin

from .models import Workspace, Project, TeamMember, Task, Comment, Attachment

admin.site.register(Workspace)
admin.site.register(Project)
admin.site.register(TeamMember)
admin.site.register(Task)
admin.site.register(Comment)
admin.site.register(Attachment)