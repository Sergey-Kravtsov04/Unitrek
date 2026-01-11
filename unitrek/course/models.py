from django.db import models
from django.contrib import admin
from datetime import datetime
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver

# Модель для курсов
class Course(models.Model):
    DIFFICULTY_CHOICES = [
        ('Сложно', 'Сложно'),
        ('Средне', 'Средне'),
        ('Легко', 'Легко'),
    ]

    title = models.CharField(max_length=100, unique_for_date="posted", verbose_name="Название курса")
    description = models.TextField(verbose_name="Краткое содержание")
    content = models.TextField(verbose_name="Содержание", null=True, blank=True)
    difficult_level = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='Средне', verbose_name="Уровень сложности")
    image = models.ImageField(upload_to="course/static/course/content/coursesImages", verbose_name="Иконка курса", null=True, blank=True)
    cost = models.IntegerField(default=0, verbose_name="Стоимость")
    posted = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="Дата добавления курса")
    teacher = models.ForeignKey(User, null=True, blank=True, on_delete=models.RESTRICT, verbose_name="Автор")
    certificate_image = models.ImageField(upload_to="course/static/course/content/certificates", verbose_name="Диплом/сертификат", null=True, blank=True)

    def get_absolute_url(self):
        return reverse("course", args=[str(self.id)])

    def __str__(self):
        return self.title

    class Meta:
        db_table = "Courses"
        ordering = ["-posted"]
        verbose_name = "Курс"
        verbose_name_plural = "Курсы"

# Модель для комментариев
class Comment(models.Model):
    text = models.TextField(verbose_name="Текст комментария")
    date = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="Дата комментария")
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор комментария")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name="Курс")

    def __str__(self):
        return f'Комментарий от {self.author} к {self.course}'

    class Meta:
        db_table = "Comments"
        ordering = ["-date"]
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"

# Модель для связи пользователей и курсов
class UsersCourses(models.Model):
    STATUS_CHOICES = [
        ('В процессе', 'В процессе'),
        ('Пройден', 'Пройден'),
        ('В архиве', 'В архиве'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name="Курс")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='В процессе', verbose_name="Статус прохождения")
    is_passed = models.BooleanField(default=False, verbose_name="Курс пройден")

    def __str__(self):
        return f'{self.user} - {self.course}'

    class Meta:
        db_table = "UsersCourses"
        verbose_name = "Подписка на курс"
        verbose_name_plural = "Подписки на курсы"

# Модель для корзины
class Busket(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name="Курс")

    def __str__(self):
        return f'Корзина пользователя {self.user}'

    class Meta:
        db_table = "Busket"
        verbose_name = "Корзина"
        verbose_name_plural = "Корзины"

# Модель для новостей
class News(models.Model):
    title = models.CharField(max_length=100, unique_for_date="posted", verbose_name="Название новости")
    description = models.TextField(verbose_name="Краткое содержание")
    content = models.TextField(verbose_name="Содержание")
    image = models.ImageField(upload_to="course/static/course/content/newsImages", verbose_name="Иконка новости", null=True, blank=True)
    posted = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="Дата добавления новости")
    author = models.ForeignKey(User, null=True, blank=True, on_delete=models.RESTRICT, verbose_name="Автор")

    def get_absolute_url(self):
        return reverse("news_detail", args=[str(self.id)])

    def __str__(self):
        return self.title

    class Meta:
        db_table = "News"
        ordering = ["-posted"]
        verbose_name = "Новость"
        verbose_name_plural = "Новости"

# Модель профиля пользователя
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_author = models.BooleanField(default=False, verbose_name="Автор")

    def __str__(self):
        return self.user.username

# Модель для модулей курса
class Module(models.Model):
    title = models.CharField(max_length=100, verbose_name="Название модуля")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules', verbose_name="Курс")

    def __str__(self):
        return self.title

    class Meta:
        db_table = "Modules"
        verbose_name = "Модуль"
        verbose_name_plural = "Модули"

# Модель для материалов модуля
class ModuleMaterial(models.Model):
    content = models.TextField(verbose_name="Содержание")
    module = models.OneToOneField(Module, on_delete=models.CASCADE, related_name='material', verbose_name="Модуль")

    def __str__(self):
        return f"Материал для {self.module.title}"

    class Meta:
        db_table = "ModuleMaterials"
        verbose_name = "Материал модуля"
        verbose_name_plural = "Материалы модулей"

# Модель для вопросов теста
class Question(models.Model):
    text = models.TextField(verbose_name="Текст вопроса")
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='questions', verbose_name="Модуль")

    def __str__(self):
        return self.text

    class Meta:
        db_table = "Questions"
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"

# Модель для ответов на вопросы
class Answer(models.Model):
    text = models.CharField(max_length=255, verbose_name="Текст ответа")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers', verbose_name="Вопрос")
    is_correct = models.BooleanField(default=False, verbose_name="Правильный ответ")

    def __str__(self):
        return self.text

    class Meta:
        db_table = "Answers"
        verbose_name = "Ответ"
        verbose_name_plural = "Ответы"

# Модель для результатов тестов пользователей
class UserTestResult(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    module = models.ForeignKey(Module, on_delete=models.CASCADE, verbose_name="Модуль")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name="Вопрос")
    selected_answer = models.ForeignKey(Answer, on_delete=models.CASCADE, verbose_name="Выбранный ответ")
    is_correct = models.BooleanField(verbose_name="Результат")
    date_taken = models.DateTimeField(auto_now_add=True, verbose_name="Дата прохождения")

    def __str__(self):
        return f"{self.user.username} - {self.module.title} - {self.question.text}"

    class Meta:
        db_table = "UserTestResults"
        verbose_name = "Результат теста пользователя"
        verbose_name_plural = "Результаты тестов пользователей"
        unique_together = ('user', 'module', 'question')

# Сигнал для создания профиля пользователя при создании нового пользователя
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

# Сигнал для сохранения профиля пользователя при сохранении пользователя
@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()


class UserCertificate(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name="Курс")
    date_earned = models.DateTimeField(auto_now_add=True, verbose_name="Дата получения")

    def __str__(self):
        return f"{self.user.username} - {self.course.title}"

    class Meta:
        db_table = "UserCertificates"
        verbose_name = "Сертификат пользователя"
        verbose_name_plural = "Сертификаты пользователей"


class UserModuleProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    module = models.ForeignKey(Module, on_delete=models.CASCADE, verbose_name="Модуль")
    is_passed = models.BooleanField(default=False, verbose_name="Модуль пройден")

    def __str__(self):
        return f"{self.user.username} - {self.module.title}"

    class Meta:
        db_table = "UserModuleProgress"
        verbose_name = "Прогресс модуля пользователя"
        verbose_name_plural = "Прогресс модулей пользователей"
        unique_together = ('user', 'module')

