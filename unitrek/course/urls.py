from datetime import datetime
from django.urls import path
from . import views
from django.contrib.auth.views import LoginView, LogoutView

from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.conf import settings

urlpatterns = [
    path('', views.index, name='index'),
    path('partners', views.partners, name='partners'),
    path('feedback', views.feedback, name='feedback'),
    path('registration', views.registration, name='registration'),
    path('logout/', LogoutView.as_view(next_page='index'), name='logout'),
    path('login/',LoginView.as_view(
             template_name='course/login.html',
             extra_context={
             'year':datetime.now().year,
             }),
            name='login'),
    path('courses', views.courses, name='courses'),
    path('course/<int:id>/', views.course, name='course'),
    path('course/<int:course_id>/modules/', views.course_modules, name='course_modules'),
    path('course/<int:id>/edit/', views.editCourse, name='edit_course'),
    path('course/<int:id>/delete/', views.deleteCourse, name='delete_course'),
    path('createCourse/', views.createCourse, name='createCourse'),
    path('course/<int:course_id>/add_module/', views.add_module, name='add_module'),
    path('module/<int:module_id>/', views.module_detail, name='module_detail'),
    path('module/<int:module_id>/test/', views.module_test, name='module_test'),
    path('module/<int:module_id>/edit/', views.edit_module, name='edit_module'),
    path('news/', views.news, name='news'),
    path('news/<int:id>/', views.news_detail, name='news_detail'),
    path('news/create/', views.createNews, name='create_news'),
    path('news/<int:id>/edit/', views.editNews, name='edit_news'),
    path('news/<int:id>/delete/', views.deleteNews, name='delete_news'),
    path('videos/', views.videos, name='videos'),
    path('add_to_cart/<int:course_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart, name='cart'),
    path('process_payment/', views.process_payment, name='process_payment'),
    path('profile/', views.profile, name='profile'),
    path('profile/my_certificates/', views.my_certificates, name='my_certificates'),
    path('update_course_status/<int:user_course_id>/', views.update_course_status, name='update_course_status'),
    path('cabinet/', views.cabinet, name='cabinet'),
    path('user/<int:user_id>/edit/', views.edit_user, name='edit_user'),
    path('user/<int:user_id>/delete/', views.delete_user, name='delete_user'),
]
urlpatterns+= static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns+= staticfiles_urlpatterns()
