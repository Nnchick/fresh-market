"""
Формы приложения store.
"""

import re
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from .models import Customer, Order, Product, ProductReview


class EmailLoginForm(forms.Form):
    """Вход по email и паролю — как в приложении."""
    email = forms.EmailField(
        required=True,
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com', 'autofocus': True})
    )
    password = forms.CharField(
        required=True,
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request

    def clean(self):
        data = super().clean()
        request = getattr(self, 'request', None)
        if not request:
            return data
        email = (data.get('email') or '').strip().lower()
        password = data.get('password')
        if not email or not password:
            return data
        user = authenticate(request, username=email, password=password)
        if user is None and email:
            # Защита от дублей email в старых данных:
            # не используем get(), чтобы не падать MultipleObjectsReturned.
            candidates = Customer.objects.filter(email=email).order_by('-id')
            for candidate in candidates:
                user = authenticate(request, username=candidate.username, password=password)
                if user is not None:
                    break
        if user is None:
            raise forms.ValidationError('Неверный email или пароль.')
        data['user'] = user
        return data


class CustomerRegistrationForm(UserCreationForm):
    """Регистрация: Имя, Email, Пароль — как в приложении. Один аккаунт для сайта и приложения."""
    first_name = forms.CharField(max_length=100, required=True, label='Имя', widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Илья'}))
    phone = forms.CharField(max_length=20, required=True, label='Телефон', widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 909 750 85 71'}))
    email = forms.EmailField(required=True, label='Email', widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'}))
    password1 = forms.CharField(label='Пароль', widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password2 = forms.CharField(label='Подтверждение пароля', widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Customer
        fields = ('username', 'first_name', 'phone', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].required = False
        self.fields['username'].widget = forms.HiddenInput()
        self.fields['username'].initial = ''

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if Customer.objects.filter(email=email).exists():
            raise forms.ValidationError('Этот email уже зарегистрирован.')
        return email

    def clean_username(self):
        return (self.cleaned_data.get('email') or self.data.get('email') or '').strip().lower()

    def clean_phone(self):
        phone = (self.cleaned_data.get('phone') or '').strip()
        digits = ''.join(ch for ch in phone if ch.isdigit())
        if len(digits) < 10:
            raise forms.ValidationError('Введите корректный номер телефона.')
        return phone

    def clean_password1(self):
        password = self.cleaned_data.get('password1') or ''
        if len(password) < 8:
            raise forms.ValidationError('Пароль должен быть не короче 8 символов.')
        if not any(ch.isdigit() for ch in password) or not any(ch.isalpha() for ch in password):
            raise forms.ValidationError('Пароль должен содержать буквы и цифры.')
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        email = (self.cleaned_data.get('email') or '').strip().lower()
        user.username = email
        user.email = email
        user.first_name = (self.cleaned_data.get('first_name') or '').strip() or email.split('@')[0]
        user.phone = (self.cleaned_data.get('phone') or '').strip()
        user.last_name = ''
        if commit:
            user.save()
        return user


class CheckoutForm(forms.ModelForm):
    """Форма оформления заказа."""
    first_name = forms.CharField(
        max_length=100,
        label='Имя',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Иван'})
    )
    last_name = forms.CharField(
        max_length=100,
        label='Фамилия',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Иванов'})
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'})
    )
    phone = forms.CharField(
        max_length=20,
        label='Телефон',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 (999) 123-45-67'})
    )
    address = forms.CharField(
        label='Адрес доставки',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Город, улица, дом, квартира'})
    )
    payment_method = forms.ChoiceField(
        choices=Order.PAYMENT_CHOICES,
        label='Способ оплаты',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    delivery_method = forms.CharField(
        required=False,
        initial='delivery',
        widget=forms.HiddenInput()
    )
    delivery_date = forms.DateField(
        required=False,
        widget=forms.HiddenInput()
    )
    delivery_time_slot = forms.ChoiceField(
        required=True,
        label='Время получения',
        choices=[
            ('asap', 'Как можно быстрее (примерно в течение часа)'),
            ('custom', 'Указать свое время'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    custom_delivery_time = forms.CharField(
        required=False,
        label='Свое время доставки',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Например, 14:30'})
    )
    comment = forms.CharField(
        required=False,
        label='Комментарий к заказу',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )
    promo_code = forms.CharField(
        required=False,
        label='Промокод',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите промокод'})
    )

    class Meta:
        model = Order
        fields = [
            'first_name', 'last_name', 'email', 'phone', 'address',
            'delivery_method', 'delivery_date', 'delivery_time_slot', 'payment_method', 'comment'
        ]

    def clean(self):
        data = super().clean()
        data['delivery_method'] = 'delivery'
        data['delivery_date'] = timezone.localdate()
        delivery_time_slot = data.get('delivery_time_slot')
        custom_time = (data.get('custom_delivery_time') or '').strip()
        if not delivery_time_slot:
            self.add_error('delivery_time_slot', 'Выберите время доставки.')
        if delivery_time_slot == 'custom':
            if not custom_time:
                self.add_error('custom_delivery_time', 'Введите удобное время в формате ЧЧ:ММ.')
            elif not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', custom_time):
                self.add_error('custom_delivery_time', 'Формат времени: ЧЧ:ММ (например, 14:30).')
        return data


class AddToCartForm(forms.Form):
    """Форма добавления товара в корзину."""
    quantity = forms.DecimalField(
        min_value=0.01,
        max_digits=10,
        decimal_places=2,
        initial=1,
        label='Количество'
    )
    product_id = forms.IntegerField(widget=forms.HiddenInput())


class ProfileEditForm(forms.ModelForm):
    """Форма редактирования профиля."""
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ProductReviewForm(forms.ModelForm):
    """Форма отзыва о товаре."""
    class Meta:
        model = ProductReview
        fields = ['author_name', 'rating', 'text']
        widgets = {
            'author_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя'}),
            'rating': forms.Select(attrs={'class': 'form-select'}, choices=[(i, f'{i} ★') for i in range(1, 6)]),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Ваш отзыв'}),
        }
