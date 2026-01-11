from django.contrib import admin
from .models import Course, Comment, UsersCourses, Busket, Profile, News

admin.site.register(Course)
admin.site.register(Comment)
admin.site.register(UsersCourses)
admin.site.register(Busket)
admin.site.register(Profile)
admin.site.register(News)
