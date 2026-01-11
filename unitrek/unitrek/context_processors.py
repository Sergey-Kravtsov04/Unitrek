from course.models import Profile

def user_roles(request):
    can_create_course = False
    is_manager = False
    if request.user.is_authenticated:
        profile, created = Profile.objects.get_or_create(user=request.user)
        can_create_course = request.user.is_superuser or profile.is_author
        is_manager = request.user.is_staff or request.user.is_superuser
    
    return {
        'can_create_course': can_create_course,
        'is_manager': is_manager,
    }
