from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, JsonResponse
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import feedbackForm, CommentForm, CourseForm, NewsForm, ModuleForm, ModuleMaterialForm
from .models import Course, Comment, Busket, UsersCourses, Profile, News, Module, ModuleMaterial, Question, Answer, UserTestResult, UserCertificate, UserModuleProgress
from django.core.paginator import Paginator
from django.contrib.auth.models import User
import json

# --- Вспомогательные функции для проверки прав ---

def is_author_or_superuser(user):
    """Проверяет, является ли пользователь автором или суперпользователем."""
    if user.is_authenticated:
        profile, created = Profile.objects.get_or_create(user=user)
        return user.is_superuser or profile.is_author
    return False

def is_superuser_check(user):
    """Проверяет, является ли пользователь суперпользователем."""
    return user.is_superuser

# --- Статические страницы ---

def index(request):
    """Отображает главную страницу."""
    return render(request, "course/index.html")

def partners(request):
    """Отображает страницу партнеров."""
    return render(request, "course/partners.html")

# --- Обратная связь ---

def feedback(request):
    """Обрабатывает форму обратной связи."""
    data = None
    if request.method == 'POST':
        form = feedbackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            # Данные теперь обрабатываются в шаблоне, нет необходимости их здесь преобразовывать
            form = None # Очищаем форму после успешной отправки
    else:
        form = feedbackForm()
    return render(request, 'course/feedback.html', {'form': form, 'data': data})

# --- Регистрация и аутентификация ---

def registration(request):
    """Обрабатывает регистрацию нового пользователя."""
    if request.method == "POST":
        regform = UserCreationForm(request.POST)
        if regform.is_valid():
            regform.save()
            return redirect('index')
    else:
        regform = UserCreationForm()
    return render(request, 'course/registration.html', {
        'regform': regform,
        'year': datetime.now().year,
    })

# --- Курсы ---

from django.db.models import Q

def courses(request):
    """Отображает список всех курсов с пагинацией и поиском."""
    query = request.GET.get('q')
    if query:
        course_list = Course.objects.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )
    else:
        course_list = Course.objects.all()
    
    # Получаем ID курсов, которые пользователь уже купил или добавил в корзину
    purchased_courses_ids = []
    cart_courses_ids = []
    if request.user.is_authenticated:
        purchased_courses_ids = UsersCourses.objects.filter(user=request.user).values_list('course_id', flat=True)
        cart_courses_ids = Busket.objects.filter(user=request.user).values_list('course_id', flat=True)

    paginator = Paginator(course_list, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'course/courses.html', {
        'title': 'Курсы',
        'page_obj': page_obj,
        'year': datetime.now().year,
        'purchased_courses': purchased_courses_ids,
        'cart_courses': cart_courses_ids,
        'query': query,
    })

def course(request, id):
    """Отображает детальную информацию о курсе и комментарии."""
    course = get_object_or_404(Course, pk=id)
    comments = Comment.objects.filter(course=id)

    if request.method == 'POST' and request.user.is_authenticated:
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.course = course
            comment.save()
            return redirect('course', id=course.id)
    else:
        form = CommentForm()

    can_edit = False
    is_purchased = False
    if request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
        can_edit = request.user.is_superuser or (profile.is_author and course.teacher == request.user)
        is_purchased = UsersCourses.objects.filter(user=request.user, course=course).exists()

    return render(request, 'course/course.html', {
        'course': course,
        'comments': comments,
        'form': form,
        'year': datetime.now().year,
        'can_edit_course': can_edit,
        'can_delete_course': request.user.is_superuser,
        'is_purchased': is_purchased,
    })

def course_modules(request, course_id):
    """Отображает список модулей для курса."""
    course = get_object_or_404(Course, pk=course_id)
    modules = course.modules.all()
    can_edit = False
    passed_modules_ids = []
    if request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
        can_edit = request.user.is_superuser or (profile.is_author and course.teacher == request.user)
        passed_modules_ids = UserModuleProgress.objects.filter(user=request.user, module__in=modules, is_passed=True).values_list('module_id', flat=True)

    return render(request, 'course/course_modules.html', {
        'course': course,
        'modules': modules,
        'can_edit_course': can_edit,
        'passed_modules_ids': passed_modules_ids,
        'year': datetime.now().year,
    })

@login_required
@user_passes_test(is_author_or_superuser, login_url='/login/')
def createCourse(request):
    """Обрабатывает создание нового курса (для авторов и суперпользователей)."""
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = request.user
            course.save()
            return redirect('courses')
    else:
        form = CourseForm()

    return render(request, 'course/createCourse.html', {
        'courseform': form,
        'title': 'Добавить курс',
        'year': datetime.now().year,
    })

@login_required
def editCourse(request, id):
    """Обрабатывает редактирование курса."""
    course = get_object_or_404(Course, pk=id)
    profile, _ = Profile.objects.get_or_create(user=request.user)
    
    if not (request.user.is_superuser or (profile.is_author and course.teacher == request.user)):
        messages.error(request, 'У вас нет разрешения на редактирование этого курса.')
        return redirect('course', id=course.id)

    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, 'Курс успешно обновлен.')
            return redirect('course', id=course.id)
    else:
        form = CourseForm(instance=course)

    return render(request, 'course/createcourse.html', {
        'courseform': form,
        'title': 'Редактировать курс',
        'year': datetime.now().year,
    })

@login_required
@user_passes_test(is_superuser_check, login_url='/login/')
def deleteCourse(request, id):
    """Удаляет курс (только для суперпользователей)."""
    course = get_object_or_404(Course, pk=id)
    if request.method == 'POST':
        course.delete()
        messages.success(request, f'Курс "{course.title}" успешно удален.')
        return redirect('courses')
    
    messages.error(request, 'Неверный запрос для удаления курса.')
    return redirect('course', id=course.id)

# --- Модули курса ---

from .forms import feedbackForm, CommentForm, CourseForm, NewsForm, ModuleForm, ModuleMaterialForm, QuestionFormSet, AnswerFormSet

@login_required
def add_module(request, course_id):
    """Добавляет новый модуль к курсу с вопросами и ответами."""
    course = get_object_or_404(Course, pk=course_id)
    if not (request.user.is_superuser or course.teacher == request.user):
        messages.error(request, 'У вас нет разрешения на добавление модулей к этому курсу.')
        return redirect('course', id=course.id)

    if request.method == 'POST':
        module_form = ModuleForm(request.POST)
        material_form = ModuleMaterialForm(request.POST)
        question_formset = QuestionFormSet(request.POST, prefix='questions')

        if module_form.is_valid() and material_form.is_valid() and question_formset.is_valid():
            module = module_form.save(commit=False)
            module.course = course
            module.save()

            material = material_form.save(commit=False)
            material.module = module
            material.save()

            for form in question_formset.forms:
                if form.is_valid() and form.cleaned_data:
                    question = form.save(commit=False)
                    question.module = module
                    question.save()
                    
                    answer_formset = AnswerFormSet(request.POST, instance=question, prefix=f'answers-questions-{question_formset.forms.index(form)}')
                    if answer_formset.is_valid():
                        answer_formset.save()

            messages.success(request, f'Модуль "{module.title}" успешно добавлен.')
            return redirect('course_modules', course_id=course.id)
    else:
        module_form = ModuleForm()
        material_form = ModuleMaterialForm()
        question_formset = QuestionFormSet(prefix='questions', queryset=Question.objects.none())
        
        # Prepare nested AnswerFormSet for each form in the formset
        # and for the empty_form (used for dynamic additions)
        for form in question_formset.forms:
            form.nested = AnswerFormSet(instance=form.instance, prefix=f'answers-{form.prefix}')
        
        # Also prepare for the empty form for dynamically added questions
        question_formset.empty_form.nested = AnswerFormSet(instance=None, prefix='answers-questions-__prefix__')

    return render(request, 'course/add_module.html', {
        'module_form': module_form,
        'material_form': material_form,
        'question_formset': question_formset,
        'course': course,
        'title': 'Добавить модуль',
        'year': datetime.now().year,
    })

@login_required
def edit_module(request, module_id):
    """Редактирует существующий модуль с вопросами и ответами."""
    module = get_object_or_404(Module, pk=module_id)
    material = get_object_or_404(ModuleMaterial, module=module)
    course = module.course

    if not (request.user.is_superuser or course.teacher == request.user):
        messages.error(request, 'У вас нет разрешения на редактирование этого модуля.')
        return redirect('course', id=course.id)

    if request.method == 'POST':
        module_form = ModuleForm(request.POST, instance=module)
        material_form = ModuleMaterialForm(request.POST, instance=material)
        question_formset = QuestionFormSet(request.POST, instance=module, prefix='questions')

        if module_form.is_valid() and material_form.is_valid() and question_formset.is_valid():
            module_form.save()
            material_form.save()
            
            for form in question_formset.forms:
                if form.is_valid() and form.cleaned_data:
                    if form.cleaned_data.get('DELETE'):
                        if form.instance.pk:
                            form.instance.delete()
                    else:
                        question = form.save(commit=False)
                        question.module = module
                        question.save()
                        
                        answer_formset = AnswerFormSet(request.POST, instance=question, prefix=f'answers-questions-{form.prefix.split("-")[-1]}')
                        if answer_formset.is_valid():
                            answer_formset.save()

            messages.success(request, f'Модуль "{module.title}" успешно обновлен.')
            return redirect('course_modules', course_id=course.id)
    else:
        module_form = ModuleForm(instance=module)
        material_form = ModuleMaterialForm(instance=material)
        question_formset = QuestionFormSet(instance=module, prefix='questions')
        for form in question_formset.forms:
            form.nested = AnswerFormSet(instance=form.instance, prefix=f'answers-{form.prefix}')
        
        # Also prepare for the empty form for dynamically added questions
        question_formset.empty_form.nested = AnswerFormSet(instance=None, prefix='answers-questions-__prefix__')
    
    return render(request, 'course/edit_module.html', {
        'module_form': module_form,
        'material_form': material_form,
        'question_formset': question_formset,
        'course': course,
        'title': 'Редактировать модуль',
        'year': datetime.now().year,
    })

@login_required
def module_detail(request, module_id):
    """Отображает детальную информацию о модуле, если у пользователя есть доступ."""
    module = get_object_or_404(Module, pk=module_id)
    course = module.course
    material = get_object_or_404(ModuleMaterial, module=module)

    is_purchased = UsersCourses.objects.filter(user=request.user, course=course).exists()
    is_teacher = course.teacher == request.user

    if not (request.user.is_superuser or is_teacher or is_purchased):
        messages.error(request, "У вас нет доступа к этому модулю. Пожалуйста, приобретите курс.")
        return redirect('course_modules', course_id=course.id)

    return render(request, 'course/module_detail.html', {
        'module': module,
        'material': material,
        'year': datetime.now().year,
    })


@login_required
def module_test(request, module_id):
    module = get_object_or_404(Module, pk=module_id)
    course = module.course
    is_purchased = UsersCourses.objects.filter(user=request.user, course=course).exists()

    if not is_purchased:
        messages.error(request, "У вас нет доступа к этому тесту. Пожалуйста, приобретите курс.")
        return redirect('course', id=course.id)

    questions = module.questions.all()
    
    if request.method == 'POST':
        correct_answers_count = 0
        user_answers = {}
        answered_questions = 0

        for question in questions:
            selected_answer_id = request.POST.get(f'question_{question.id}')
            if selected_answer_id:
                answered_questions += 1
                selected_answer = get_object_or_404(Answer, pk=selected_answer_id)
                is_correct = selected_answer.is_correct
                if is_correct:
                    correct_answers_count += 1
                
                user_answers[question.id] = {
                    'selected': selected_answer.id,
                    'is_correct': is_correct,
                    'correct_answer': question.answers.filter(is_correct=True).first().id
                }
                
                UserTestResult.objects.update_or_create(
                    user=request.user,
                    module=module,
                    question=question,
                    defaults={
                        'selected_answer': selected_answer,
                        'is_correct': is_correct
                    }
                )

        if answered_questions < questions.count():
            messages.error(request, 'Пожалуйста, ответьте на все вопросы.')
        elif correct_answers_count == questions.count():
            # Mark module as passed
            progress, created = UserModuleProgress.objects.update_or_create(
                user=request.user, 
                module=module,
                defaults={'is_passed': True}
            )

            # Check if all modules are passed
            all_modules = course.modules.all()
            passed_modules = UserModuleProgress.objects.filter(user=request.user, module__in=all_modules, is_passed=True)

            if all_modules.count() == passed_modules.count():
                user_course = UsersCourses.objects.filter(user=request.user, course=course).first()
                if user_course:
                    user_course.is_passed = True
                    user_course.status = 'Пройден'
                    user_course.save()
                UserCertificate.objects.get_or_create(user=request.user, course=course)
                messages.success(request, "Поздравляем! Вы успешно прошли курс и получили сертификат.")
            else:
                messages.success(request, "Поздравляем! Вы успешно прошли тест.")

        return render(request, 'course/module_test.html', {
            'module': module,
            'questions': questions,
            'results': user_answers,
            'year': datetime.now().year,
        })

    return render(request, 'course/module_test.html', {
        'module': module,
        'questions': questions,
        'year': datetime.now().year,
    })


# --- Новости ---

def news(request):
    """Отображает список всех новостей с пагинацией."""
    news_list = News.objects.all()
    paginator = Paginator(news_list, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'course/news_list.html', {
        'title': 'Новости',
        'page_obj': page_obj,
        'year': datetime.now().year,
    })

def news_detail(request, id):
    """Отображает детальную информацию о новости."""
    news_item = get_object_or_404(News, pk=id)
    can_edit = False
    if request.user.is_authenticated:
        can_edit = request.user.is_superuser or (news_item.author == request.user)

    return render(request, 'course/news_detail.html', {
        'news_item': news_item,
        'year': datetime.now().year,
        'can_edit_news': can_edit,
        'can_delete_news': request.user.is_superuser,
    })

@login_required
@user_passes_test(lambda u: u.is_staff or u.is_superuser, login_url='/login/')
def createNews(request):
    """Обрабатывает создание новой новости (для менеджеров и суперпользователей)."""
    if request.method == 'POST':
        form = NewsForm(request.POST, request.FILES)
        if form.is_valid():
            news_item = form.save(commit=False)
            news_item.author = request.user
            news_item.save()
            return redirect('news')
    else:
        form = NewsForm()

    return render(request, 'course/create_news.html', {
        'news_form': form,
        'title': 'Добавить новость',
        'year': datetime.now().year,
    })

@login_required
def editNews(request, id):
    """Обрабатывает редактирование новости."""
    news_item = get_object_or_404(News, pk=id)
    if not (request.user.is_superuser or (news_item.author == request.user)):
        messages.error(request, 'У вас нет разрешения на редактирование этой новости.')
        return redirect('news_detail', id=news_item.id)

    if request.method == 'POST':
        form = NewsForm(request.POST, request.FILES, instance=news_item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Новость успешно обновлена.')
            return redirect('news_detail', id=news_item.id)
    else:
        form = NewsForm(instance=news_item)

    return render(request, 'course/create_news.html', {
        'news_form': form,
        'title': 'Редактировать новость',
        'year': datetime.now().year,
    })

@login_required
@user_passes_test(is_superuser_check, login_url='/login/')
def deleteNews(request, id):
    """Удаляет новость (только для суперпользователей)."""
    news_item = get_object_or_404(News, pk=id)
    if request.method == 'POST':
        news_item.delete()
        messages.success(request, f'Новость "{news_item.title}" успешно удалена.')
        return redirect('news')
    
    messages.error(request, 'Неверный запрос для удаления новости.')
    return redirect('news_detail', id=news_item.id)


@login_required
def my_certificates(request):
    certificates = UserCertificate.objects.filter(user=request.user)
    return render(request, 'course/my_certificates.html', {
        'certificates': certificates,
        'title': 'Мои сертификаты',
        'year': datetime.now().year,
    })


# --- Другие страницы ---

def videos(request):
    """Отображает страницу с видео."""
    return render(request, 'course/videos.html')

# --- Корзина и оплата ---

@login_required
def add_to_cart(request, course_id):
    """Добавляет курс в корзину."""
    course = get_object_or_404(Course, id=course_id)
    user = request.user
    
    # Проверяем, не куплен ли уже курс и нет ли его в корзине
    is_purchased = UsersCourses.objects.filter(user=user, course=course).exists()
    is_in_cart = Busket.objects.filter(user=user, course=course).exists()

    if not is_purchased and not is_in_cart:
        Busket.objects.create(user=user, course=course)
        messages.success(request, f'Курс "{course.title}" добавлен в корзину.')
    else:
        messages.info(request, f'Курс "{course.title}" уже в корзине или приобретен.')
        
    return redirect('courses')

@login_required
def cart(request):
    """Отображает содержимое корзины пользователя."""
    cart_items = Busket.objects.filter(user=request.user)
    return render(request, 'course/cart.html', {'cart_items': cart_items})

@login_required
def process_payment(request):
    """Обрабатывает "оплату" курсов из корзины."""
    if request.method == 'POST':
        data = json.loads(request.body)
        course_ids = data.get('course_ids', [])

        for course_id in course_ids:
            course = get_object_or_404(Course, id=course_id)
            # Создаем запись о покупке
            UsersCourses.objects.create(user=request.user, course=course)
            # Удаляем из корзины
            Busket.objects.filter(user=request.user, course=course).delete()

        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

# --- Профиль пользователя ---

@login_required
def profile(request):
    """Отображает профиль пользователя, его курсы и статистику."""
    filter_type = request.GET.get('filter_type', 'purchased')
    status_filter = request.GET.get('status', 'В процессе')
    
    profile, _ = Profile.objects.get_or_create(user=request.user)
    user_is_author = profile.is_author

    authors_courses = []
    user_courses = []

    if filter_type == 'authorship' and user_is_author:
        authors_courses = Course.objects.filter(teacher=request.user).order_by('-posted')
    else:
        user_courses = UsersCourses.objects.filter(user=request.user, status=status_filter)
    
    # Статистика пройденных курсов
    completed_courses = UsersCourses.objects.filter(user=request.user, status='Пройден')
    completed_courses_count = completed_courses.count()
    completed_courses_by_difficulty = {
        'Сложно': completed_courses.filter(course__difficult_level='Сложно').count(),
        'Средне': completed_courses.filter(course__difficult_level='Средне').count(),
        'Легко': completed_courses.filter(course__difficult_level='Легко').count(),
    }

    context = {
        'user_courses': user_courses,
        'authors_courses': authors_courses,
        'status_filter': status_filter,
        'filter_type': filter_type,
        'completed_courses_count': completed_courses_count,
        'completed_courses_by_difficulty': completed_courses_by_difficulty,
        'user_is_author': user_is_author,
    }
    return render(request, 'course/profile.html', context)

@login_required
def update_course_status(request, user_course_id):
    """Обновляет статус прохождения курса пользователем."""
    user_course = get_object_or_404(UsersCourses, id=user_course_id, user=request.user)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in [choice[0] for choice in UsersCourses.STATUS_CHOICES]:
            user_course.status = new_status
            user_course.save()
            messages.success(request, f'Статус курса "{user_course.course.title}" обновлен.')
        else:
            messages.error(request, 'Неверный статус.')
    return redirect('profile')

# --- Панель администратора ---

@user_passes_test(is_superuser_check)
def cabinet(request):
    """Отображает панель администратора со списком пользователей и статистикой."""
    query = request.GET.get('q')
    if query:
        user_list = User.objects.filter(username__icontains=query).select_related('profile').order_by('-date_joined')
    else:
        user_list = User.objects.all().select_related('profile').order_by('-date_joined')

    paginator = Paginator(user_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Общая статистика
    total_users = User.objects.count()
    total_courses = Course.objects.count()

    context = {
        'users': page_obj,
        'total_users': total_users,
        'total_courses': total_courses,
    }
    return render(request, 'course/cabinet.html', context)

@user_passes_test(is_superuser_check)
def edit_user(request, user_id):
    """Редактирует профиль пользователя, его права и курсы (для суперпользователей)."""
    user_to_edit = get_object_or_404(User, id=user_id)
    profile_to_edit, _ = Profile.objects.get_or_create(user=user_to_edit)

    if request.method == 'POST':
        # Обновление ролей
        if 'update_roles' in request.POST:
            profile_to_edit.is_author = request.POST.get('is_author') == 'on'
            profile_to_edit.save()

            if request.user != user_to_edit:
                user_to_edit.is_staff = request.POST.get('is_staff') == 'on'
                user_to_edit.is_superuser = request.POST.get('is_superuser') == 'on'
                user_to_edit.save()
            
            messages.success(request, f'Права пользователя {user_to_edit.username} обновлены.')
            return redirect('edit_user', user_id=user_to_edit.id)

        # Обновление статуса курса
        if 'update_course_status' in request.POST:
            user_course_id = request.POST.get('user_course_id')
            new_status = request.POST.get('status')
            user_course = get_object_or_404(UsersCourses, id=user_course_id, user=user_to_edit)
            if new_status in [choice[0] for choice in UsersCourses.STATUS_CHOICES]:
                user_course.status = new_status
                user_course.save()
                messages.success(request, f'Статус курса "{user_course.course.title}" обновлен.')
            else:
                messages.error(request, 'Неверный статус.')
            return redirect('edit_user', user_id=user_to_edit.id)

        # Удаление курса у пользователя
        if 'remove_course' in request.POST:
            course_type = request.POST.get('course_type')
            instance_id = request.POST.get('instance_id')
            
            if course_type == 'busket':
                item = get_object_or_404(Busket, id=instance_id, user=user_to_edit)
                messages.success(request, f'Курс "{item.course.title}" удален из корзины.')
                item.delete()
            elif course_type == 'users_courses':
                item = get_object_or_404(UsersCourses, id=instance_id, user=user_to_edit)
                messages.success(request, f'Курс "{item.course.title}" удален из списка курсов пользователя.')
                item.delete()
            else:
                messages.error(request, 'Неверный тип курса для удаления.')
            return redirect('edit_user', user_id=user_to_edit.id)

    # Получение всех курсов пользователя (из корзины и купленных)
    busket_items = Busket.objects.filter(user=user_to_edit).select_related('course')
    users_courses_items = UsersCourses.objects.filter(user=user_to_edit).select_related('course')

    all_user_courses = []
    all_user_courses.extend([{'type': 'busket', 'item': item, 'status': 'В корзине'} for item in busket_items])
    all_user_courses.extend([{'type': 'users_courses', 'item': item, 'status': item.status} for item in users_courses_items])
    all_user_courses.sort(key=lambda x: x['item'].course.title)

    # Поиск по курсам пользователя
    course_query = request.GET.get('course_q')
    if course_query:
        all_user_courses = [c for c in all_user_courses if course_query.lower() in c['item'].course.title.lower()]

    paginator = Paginator(all_user_courses, 5)
    page_number = request.GET.get('page')
    courses_page_obj = paginator.get_page(page_number)

    context = {
        'user_to_edit': user_to_edit,
        'profile_to_edit': profile_to_edit,
        'courses_page_obj': courses_page_obj,
        'STATUS_CHOICES': UsersCourses.STATUS_CHOICES,
        'course_query': course_query,
    }
    return render(request, 'course/edit_user.html', context)

@user_passes_test(is_superuser_check)
def delete_user(request, user_id):
    """Удаляет пользователя (только для суперпользователей)."""
    if request.method == 'POST':
        user_to_delete = get_object_or_404(User, id=user_id)
        if not user_to_delete.is_superuser:
            user_to_delete.delete()
            messages.success(request, f'Пользователь {user_to_delete.username} был удален.')
        else:
            messages.error(request, 'Нельзя удалить суперпользователя.')
    return redirect('cabinet')
