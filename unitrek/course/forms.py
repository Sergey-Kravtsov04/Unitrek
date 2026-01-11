from django import forms
from django.db import models
from .models import Comment,Course, News, Module, ModuleMaterial, Question, Answer
from django.forms import inlineformset_factory

# Форма обратной связи
class feedbackForm(forms.Form):
    name = forms.CharField(label='Ваше имя', min_length=2, max_length=100, widget=forms.TextInput(attrs={'class': 'w-100'}))
    email = forms.EmailField(label='Ваш e-mail', min_length=5, widget=forms.TextInput(attrs={'class': 'w-100'}))
    gender = forms.ChoiceField(label='Ваш пол', choices=[
        ('1', 'Мужской'),
        ('2', 'Женский')
    ],
        widget= forms.RadioSelect, initial=1)
    job = forms.ChoiceField(label='Тип занятости', choices=[
        ('1','Обучаюсь'),
        ('2','Обучаюсь и работаю'),
        ('3','Работаю на полставки'),
        ('4','Работаю полный день'),
    ],
        initial=1)
    notice = forms.BooleanField(label='Получать новости о разработке сайта', required=False)
    message = forms.CharField(label='Чтобы вы улучшили в работе сайта',
                              widget=forms.Textarea(attrs={
                                  'rows':5,
                                  'cols':50,
                                  'class': 'w-100',
                              }))

# Форма для комментариев
class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)
        labels = {'text':''}

# Форма для курсов
class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ('title', 'description', 'content', 'difficult_level', 'image', 'cost', 'certificate_image',)
        labels = {'title':'Заголовок', 'description':'Краткое содержание', 'content':'Полное содержание', 'difficult_level':'Уровень сложности', 'image':'Иконка курса', 'cost':'Стоимость', 'certificate_image': 'Изображение сертификата'}

# Форма для новостей
class NewsForm(forms.ModelForm):
    class Meta:
        model = News
        fields = ('title', 'description', 'content', 'image',)
        labels = {'title':'Заголовок', 'description':'Краткое содержание', 'content':'Полное содержание', 'image':'Иконка новости'}

# Форма для модулей
class ModuleForm(forms.ModelForm):
    class Meta:
        model = Module
        fields = ['title']
        labels = {'title': 'Название модуля'}

# Форма для материалов модуля
class ModuleMaterialForm(forms.ModelForm):
    class Meta:
        model = ModuleMaterial
        fields = ['content']
        labels = {'content': 'Содержание'}

# Форма для вопросов
class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['text']
        labels = {'text': 'Текст вопроса'}

# Форма для ответов
class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ('text', 'is_correct')
        labels = {'text': 'Текст ответа', 'is_correct': 'Правильный ответ'}

QuestionFormSet = inlineformset_factory(
    Module, 
    Question, 
    form=QuestionForm, 
    extra=0, 
    can_delete=True,
    fk_name='module'
)

AnswerFormSet = inlineformset_factory(
    Question,
    Answer,
    form=AnswerForm,
    extra=1,
    can_delete=True,
    fk_name='question'
)
